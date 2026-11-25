import hashlib
import json
import math
import re
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parent


def rows(path):
    return [json.loads(x) for x in path.read_text(encoding='utf-8').splitlines() if x.strip()]


def norm(text):
    return re.sub(r'\s+|\*|`','',str(text)).lower()


def wilson(k,n):
    z=1.959963984540054
    p=k/n
    d=1+z*z/n
    center=(p+z*z/(2*n))/d
    half=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/d
    return [center-half,center+half]


def walk(obj):
    if isinstance(obj,dict):
        yield obj
        for value in obj.values():yield from walk(value)
    elif isinstance(obj,list):
        for value in obj:yield from walk(value)


def check_fact(fact,context,calls):
    vector_context=context.split('\n[GRAPH RAW DATA]\n',1)[0]
    if norm(fact['quote']) in norm(vector_context):
        return dict(present=True,kind='source_anchor',evidence=fact['quote'])
    for call in calls:
        for row in call.get('rows',[]):
            serialized=json.dumps(row,ensure_ascii=False,default=str)
            if norm(serialized) in norm(context) and norm(fact['quote']) in norm(serialized):
                return dict(present=True,kind='source_anchor_in_actual_graph_row',evidence=row)
    for equiv in fact['graph']:
        for call in calls:
            for row in call.get('rows',[]):
                # Fully returned row, including values, must be in the evaluated budget.
                if norm(json.dumps(row,ensure_ascii=False,default=str)) not in norm(context):continue
                for obj in walk(row):
                    entity_ok=norm(obj.get('id',''))==norm(equiv['entity'])
                    fields={k.split('.')[-1].lower():v for k,v in obj.items()} if entity_ok else {}
                    # Resolve Cypher AS aliases back to the predetermined properties.
                    # Values, not the generated query alone, must come from the row.
                    if len(call['rows'])==1 and obj is row:
                        escaped=re.escape(equiv['entity'])
                        variables=re.findall(r'\(\s*(\w+)\s*(?::\w+)?\s*\{\s*id\s*:\s*[\'\"]'+escaped+r'[\'\"]\s*\}',call['query'],re.I)
                        variables+=re.findall(r'\b(\w+)\.id\s*=\s*[\'\"]'+escaped+r'[\'\"]',call['query'],re.I)
                        for var in set(variables):
                            for prop,alias in re.findall(r'\b'+re.escape(var)+r'\.(\w+)(?:\s+AS\s+(\w+))?',call['query'],re.I):
                                key=alias or f'{var}.{prop}'
                                if key in row:fields[prop.lower()]=row[key]
                    if all(norm(fields.get(k,''))==norm(v) for k,v in equiv['props'].items()):
                        return dict(present=True,kind='actual_graph_row',evidence=row,entity=equiv['entity'],properties=equiv['props'])
    return dict(present=False,kind='missing_frozen_anchor_or_equivalence',required_source=fact['source'],required_quote=fact['quote'])


def paired(a,b,field):
    assert a.keys()==b.keys()
    gain=sum(not a[k][field] and b[k][field] for k in a)
    loss=sum(a[k][field] and not b[k][field] for k in a)
    d=gain+loss
    p=min(1,2*sum(math.comb(d,j) for j in range(min(gain,loss)+1))/(2**d)) if d else 1
    return dict(corrected=gain,regressed=loss,unchanged=len(a)-d,exact_mcnemar_p=p)


def main():
    source=ROOT.parent/'source_baseline'
    manifest=json.loads((ROOT/'baseline_manifest.json').read_text(encoding='utf-8'))
    assert all(hashlib.sha256((source/item['path']).read_bytes()).hexdigest()==item['sha256'] for item in manifest['files'])
    contract=json.loads((ROOT/'routing_contract_expanded_v1.json').read_text(encoding='utf-8'))
    assert hashlib.sha256((ROOT/'routing_cases_expanded_v1.json').read_bytes()).hexdigest()==contract['cases_sha256']
    route_gold={r['id']:r for r in json.loads((ROOT/'routing_cases_expanded_v1.json').read_text(encoding='utf-8'))}
    for variant,sha in contract['source_sha256'].items():
        assert hashlib.sha256((ROOT.parent/f'source_{variant}/agent/agents/orchestrator.py').read_bytes()).hexdigest()==sha
    routing={}
    route_rows={}
    for variant in ('baseline','working'):
        paths=sorted((ROOT/'runs').glob(f'routing_expanded_{variant}_main_*/raw.jsonl'))
        assert len(paths)==1,paths
        rs=rows(paths[0]);assert len(rs)==200
        assert {r['id'] for r in rs}==route_gold.keys()
        for r in rs:
            assert all(r[k]==v for k,v in route_gold[r['id']].items())
            assert r['status']=='ok'
            assert r['correct']==(r['actual_next_agent']==r['expected_next_agent'] and bool(r['actual_finops'])==r['expected_finops'])
        k=sum(r['correct'] for r in rs)
        route_rows[variant]={r['id']:r for r in rs}
        routing[variant]=dict(n=200,correct=k,rate=k/200,wilson_95=wilson(k,200),raw=str(paths[0].relative_to(ROOT)),by_class={},by_style={})
        for grouping,outkey in [('business_label','by_class'),('style','by_style')]:
            for label in sorted({r[grouping] for r in rs}):
                subset=[r for r in rs if r[grouping]==label]
                routing[variant][outkey][label]=dict(n=len(subset),correct=sum(r['correct'] for r in subset))
    routing['paired']=paired(route_rows['baseline'],route_rows['working'],'correct')
    routing['errors']={v:[{k:r[k] for k in ('id','query','memory_context','business_label','style','actual_next_agent','actual_finops')} for r in data.values() if not r['correct']] for v,data in route_rows.items()}
    rp=sorted((ROOT/'runs').glob('routing_expanded_working_repeat_*/raw.jsonl'))
    if rp:
        assert len(rp)==1
        rs=rows(rp[0]);assert len(rs)==40
        agreement=sum((r['actual_next_agent'],r['actual_finops'])==(route_rows['working'][r['id']]['actual_next_agent'],route_rows['working'][r['id']]['actual_finops']) for r in rs)
        routing['repeat']=dict(n=40,correct=sum(r['correct'] for r in rs),decision_agreement=agreement,raw=str(rp[0].relative_to(ROOT)))
    result=dict(routing=routing,baseline_hashes_unchanged=len(manifest['files']))
    ps=sorted((ROOT/'runs').glob('retrieval_expanded_uncapped_*/raw.jsonl'))
    if ps:
        assert len(ps)==1,ps
        rs=rows(ps[0])
        gold=json.loads((ROOT/'retrieval_cases_expanded_v1.json').read_text(encoding='utf-8'))
        rc=json.loads((ROOT/'retrieval_contract_expanded_v1.json').read_text(encoding='utf-8'))
        assert hashlib.sha256((ROOT/'retrieval_cases_expanded_v1.json').read_bytes()).hexdigest()==rc['cases_sha256']
        for rel,sha in rc['source_sha256'].items():
            assert hashlib.sha256((source/rel).read_bytes()).hexdigest()==sha
        retrieval_gold={r['id']:r for r in gold['answerable']+gold['unanswerable']}
        assert len({r['id'] for r in rs})==len(rs)
        assert all(all(r[k]==v for k,v in retrieval_gold[r['id']].items()) for r in rs)
        audits=[]
        for r in rs:
            if not r['answerable']:continue
            check=dict(id=r['id'],category=r['category'],query=r['query'],sources=r['sources'],checks={})
            for arm in ('vector','hybrid'):
                facts={key:check_fact(gold['facts'][key],r.get('contexts',{}).get(arm,''),r.get('graph_raw',[]) if arm=='hybrid' else []) for key in r['required_facts']}
                check['checks'][arm]=dict(complete=r['status']=='ok' and all(x['present'] for x in facts.values()),facts=facts)
            audits.append(check)
        retrieval=dict(executed=len(rs),scheduled=92,answerable_executed=len(audits),answerable_scheduled=80,diagnostics_executed=sum(not r['answerable'] for r in rs),by_arm={})
        for arm in ('vector','hybrid'):
            k=sum(a['checks'][arm]['complete'] for a in audits)
            retrieval['by_arm'][arm]=dict(complete=k,n=len(audits),rate=k/80 if len(audits)==80 else None,wilson_95=wilson(k,80) if len(audits)==80 else None,by_category={},by_document={})
            for category in sorted({a['category'] for a in audits}):
                group=[a for a in audits if a['category']==category]
                retrieval['by_arm'][arm]['by_category'][category]=dict(n=len(group),complete=sum(a['checks'][arm]['complete'] for a in group))
            for doc in sorted({d for a in audits for d in a['sources']}):
                group=[a for a in audits if doc in a['sources']]
                retrieval['by_arm'][arm]['by_document'][doc]=dict(n=len(group),complete=sum(a['checks'][arm]['complete'] for a in group))
        retrieval['paired']=paired({a['id']:a['checks']['vector'] for a in audits},{a['id']:a['checks']['hybrid'] for a in audits},'complete')
        retrieval['raw']=str(ps[0].relative_to(ROOT))
        retrieval['scope']='Strict predetermined evidence anchors plus predeclared graph property equivalence; no semantic LLM judge. Questions share facts; Wilson intervals are sample-description only, not production inference.'
        result['retrieval']=retrieval
        (ROOT/'expanded_retrieval_evidence_audit.json').write_text(json.dumps(audits,ensure_ascii=False,indent=2),encoding='utf-8')
    (ROOT/'expanded_verified_summary.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(result,ensure_ascii=False,indent=2))


if __name__=='__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    main()
