"""Recalculate the archived results using the Python standard library."""
import hashlib
import json
import statistics
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
EVAL=ROOT/'evaluation'


def read(path):return json.loads(path.read_text(encoding='utf-8'))
def rows(path):return [json.loads(s) for s in path.read_text(encoding='utf-8').splitlines() if s.strip()]


def main():
    sys.path.insert(0,str(EVAL))
    from audit_expanded import check_fact
    manifest=read(EVAL/'baseline_manifest.json')
    assert all(hashlib.sha256((ROOT/'source_baseline'/x['path']).read_bytes()).hexdigest()==x['sha256'] for x in manifest['files'])
    frozen=read(EVAL/'routing_contract_expanded_v1.json')
    assert hashlib.sha256((EVAL/'routing_cases_expanded_v1.json').read_bytes()).hexdigest()==frozen['cases_sha256']
    gold={r['id']:r for r in read(EVAL/'routing_cases_expanded_v1.json')}
    result={'routing':{}}
    for variant in ['baseline','working']:
        assert hashlib.sha256((ROOT/f'source_{variant}/agent/agents/orchestrator.py').read_bytes()).hexdigest()==frozen['source_sha256'][variant]
        found=list((EVAL/'runs').glob(f'routing_expanded_{variant}_main_*/raw.jsonl'));assert len(found)==1
        data=rows(found[0]);assert len(data)==200 and {r['id'] for r in data}==gold.keys()
        assert all(all(r[k]==v for k,v in gold[r['id']].items()) for r in data)
        count=sum(r['status']=='ok' and r['actual_next_agent']==r['expected_next_agent'] and bool(r['actual_finops'])==r['expected_finops'] for r in data)
        result['routing'][variant]={'correct':count,'n':200,'rate':count/200}
    cg=read(EVAL/'cache_cases_validation_v3.json')
    assert hashlib.sha256((EVAL/'cache_cases_validation_v3.json').read_bytes()).hexdigest()==read(EVAL/'cache_contract_validation_v3.json')['cases_sha256']
    cr=rows(EVAL/'runs/cache_validation_v3_20261124_150238/raw.jsonl');assert len(cr)==32
    assert all(all(r[k]==v for k,v in g.items()) for r,g in zip(cr,cg))
    seed={r['query']:i for i,r in enumerate(read(EVAL/'cache_seed_v1.json'))}
    result['cache']={}
    for variant in ['baseline','working']:
        eligible=[r for r in cr if r['expected_cache_index'] is not None];assert len(eligible)==16
        hits=sum(bool(r['variants'][variant]['hit']) and seed[r['variants'][variant]['hit']['matched_question']]==r['expected_cache_index'] for r in eligible)
        wrong=sum(bool(r['variants'][variant]['hit']) and (r['expected_cache_index'] is None or seed[r['variants'][variant]['hit']['matched_question']]!=r['expected_cache_index']) for r in cr)
        result['cache'][variant]={'correct_faq_hits':hits,'faq_n':16,'faq_rate':hits/16,'all_hits':sum(bool(r['variants'][variant]['hit']) for r in cr),'all_n':32,'false_hits':wrong}
    lr=rows(EVAL/'runs/latency_working_20261124_142333/raw.jsonl');assert len(lr)==12
    result['latency']={}
    for arm in ['cache_off','cache_hit']:
        group=[r for r in lr if r['arm']==arm];assert len(group)==6 and all(r['status']=='ok' and r['done'] and r['content'] for r in group)
        result['latency'][arm]={'n':6,'mean_first_content_ms':statistics.mean(r['first_content_ms'] for r in group)}
    rf=read(EVAL/'retrieval_contract_expanded_v1.json')
    assert hashlib.sha256((EVAL/'retrieval_cases_expanded_v1.json').read_bytes()).hexdigest()==rf['cases_sha256']
    for p,sha in rf['source_sha256'].items():assert hashlib.sha256((ROOT/'source_baseline'/p).read_bytes()).hexdigest()==sha
    dataset=read(EVAL/'retrieval_cases_expanded_v1.json');rg={r['id']:r for r in dataset['answerable']+dataset['unanswerable']}
    found=list((EVAL/'runs').glob('retrieval_expanded_uncapped_*/raw.jsonl'));assert len(found)==1
    rr=rows(found[0]);assert len(rr)==92 and {r['id'] for r in rr}==rg.keys()
    assert all(all(r[k]==v for k,v in rg[r['id']].items()) for r in rr)
    result['retrieval']={}
    for arm in ['vector','hybrid']:
        answers=[r for r in rr if r['answerable']];assert len(answers)==80
        count=sum(r['status']=='ok' and all(check_fact(dataset['facts'][k],r['contexts'][arm],r.get('graph_raw',[]) if arm=='hybrid' else [])['present'] for k in r['required_facts']) for r in answers)
        result['retrieval'][arm]={'complete':count,'n':80,'rate':count/80}
    assert result['routing']['baseline']['correct']==193 and result['routing']['working']['correct']==198
    assert result['cache']['baseline']['correct_faq_hits']==4 and result['cache']['working']['correct_faq_hits']==15
    assert result['retrieval']['vector']['complete']==71 and result['retrieval']['hybrid']['complete']==74
    assert abs(result['latency']['cache_off']['mean_first_content_ms']-14368.594733348194)<1e-5
    assert abs(result['latency']['cache_hit']['mean_first_content_ms']-9.769783326191828)<1e-5
    output=EVAL/'local_reports';output.mkdir(parents=True,exist_ok=True)
    (output/'verification.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(result,ensure_ascii=False,indent=2))


if __name__=='__main__':main()
