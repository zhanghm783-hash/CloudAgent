import hashlib
import json
import re
import statistics
from pathlib import Path
from runtime import ROOT

def read_rows(path):
    return [json.loads(line) for line in path.read_text(encoding='utf-8').splitlines() if line]

def normalized(text):
    return re.sub(r'\s+|\*|`','',text)

def main():
    runs=ROOT/'runs'
    routing=read_rows(runs/'routing_20261124_140754/raw.jsonl')
    cache=read_rows(runs/'cache_20261124_140834/raw.jsonl')
    latency=read_rows(runs/'latency_working_20261124_142333/raw.jsonl')
    retrieval_dir=runs/'retrieval_20261124_141957'
    retrieval=read_rows(retrieval_dir/'raw.jsonl')
    assert len(routing)==50 and len(cache)==32 and len(latency)==12 and len(retrieval)==16
    assert all(r['status']=='ok' for r in retrieval)
    audits=[]
    extra={
        'K011':['1 小时'],
        'K014':['写请求自动路由到主节点，读请求根据权重自动分发到各个只读实例'],
        'K015':['如果尝试绑定第 3 个，将报错','必须升级（Upgrade）实例规格至更高核数'],
    }
    for row in retrieval:
        audit={'id':row['id'],'query':row['query'],'gold_source':row['gold_source'],'checks':{}}
        for arm,context in row['contexts'].items():
            n=normalized(context)
            requirements=[row['gold_quote']]+extra.get(row['id'],[])
            matched=[normalized(q) in n for q in requirements]
            complete=all(matched)
            proof=[]
            for q,match in zip(requirements,matched):
                proof.append({'required_quote':q,'present':match})
            if row['id']=='K004' and arm=='hybrid' and not complete:
                # Inspect returned rows, not model narrative or an empty Cypher query.
                for call in row['graph_raw']:
                    for data in call['rows']:
                        node=data.get('i',{})
                        if node.get('id')=='ecs.c7.8xlarge' and node.get('network_bandwidth')=='40 Gbps' and node.get('pps')=='12000000':
                            # Raw evidence must actually be inside the evaluated context budget.
                            serialized=json.dumps(node,ensure_ascii=False)
                            if normalized(serialized) in n:
                                complete=True
                                proof.append({'actual_graph_node':node,'present_in_evaluated_context':True})
            audit['checks'][arm]={'complete':complete,'proof':proof,
                                  'model_preliminary':row['judgments'][arm]['complete'],
                                  'model_disagrees':complete!=row['judgments'][arm]['complete']}
        audits.append(audit)
    routing_correct=sum(r['actual_next_agent']==r['expected_next_agent'] and bool(r['actual_finops'])==bool(r['expected_finops']) for r in routing)
    hits=sum(bool(r['hit']) for r in cache)
    arms={}
    for arm in ['cache_off','cache_hit']:
        group=[r for r in latency if r['arm']==arm]
        assert len(group)==6 and all(r['status']=='ok' and r['done'] and r['content'] for r in group)
        values=[r['first_content_ms'] for r in group]
        arms[arm]={'n':6,'mean_ms':sum(values)/6,'median_ms':statistics.median(values),'min_ms':min(values),'max_ms':max(values)}
    manifest=json.loads((ROOT/'baseline_manifest.json').read_text(encoding='utf-8'))
    assert all(hashlib.sha256((ROOT.parent/'source_baseline'/x['path']).read_bytes()).hexdigest()==x['sha256'] for x in manifest['files'])
    summary={'M1':{'n':50,'correct':routing_correct,'rate':routing_correct/50,'version':'baseline'},
             'M2':{'n':32,'hits':hits,'rate':hits/32,'version':'baseline'},
             'M3':{'arms':arms,'version':'working with policy-routing and cosine fixes; exact-hit-only comparison; no memory; local HTTP, not Vue'},
             'M4':{'n':16,'counts':{arm:sum(a['checks'][arm]['complete'] for a in audits) for arm in ['vector','hybrid']},
                   'grading':'Predetermined source quotes checked against actual contexts for all cases; additional requested facts and K004 graph record inspected locally; no extra model requests',
                   'raw_run':str(retrieval_dir.relative_to(ROOT)),
                   'preliminary_judge_disagreements':sum(v['model_disagrees'] for a in audits for v in a['checks'].values())},
             'baseline_hashes_unchanged':len(manifest['files']),
             'execution_owner':'AI implementation and execution; not a user independent exercise or an external human audit'}
    summary['M4']['rates']={arm:n/16 for arm,n in summary['M4']['counts'].items()}
    (ROOT/'retrieval_evidence_audit.json').write_text(json.dumps(audits,ensure_ascii=False,indent=2),encoding='utf-8')
    (ROOT/'verified_summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(summary,ensure_ascii=False,indent=2))

if __name__=='__main__':main()
