import hashlib
import json
import os
import random
import statistics
import sys
import time
from datetime import datetime
import httpx
from runtime import ROOT,VARIANT

def main():
    seed=json.loads((ROOT/'cache_seed_v1.json').read_text(encoding='utf-8'))
    questions=[seed[0]['query'],seed[3]['query']]
    schedule=[]
    rng=random.Random(20261124)
    for repetition in range(3):
        for query in questions:
            arms=['cache_off','cache_hit'];rng.shuffle(arms)
            for arm in arms:schedule.append({'query':query,'arm':arm,'repetition':repetition+1})
    payload=json.dumps(schedule,ensure_ascii=False,indent=2)
    p=ROOT/'latency_schedule_v1.json'
    if p.exists() and p.read_text(encoding='utf-8')!=payload:raise RuntimeError('Schedule differs')
    p.write_text(payload,encoding='utf-8')
    out=ROOT/'local_runs'/('latency_'+VARIANT+'_'+datetime.now().strftime('%Y%m%d_%H%M%S'));out.mkdir(parents=True)
    results=[]
    with httpx.Client(base_url='http://127.0.0.1:'+os.getenv('CLOUDAGENT_EVAL_PORT','15001'),timeout=120,trust_env=False) as client:
        assert client.get('/health').json()['ready']
        for i,item in enumerate(schedule):
            client.post('/evaluation/cache/'+('1' if item['arm']=='cache_hit' else '0')).raise_for_status()
            record={**item,'request_id':f'L{i+1:03}'}
            start=time.perf_counter();first=None;content='';done=False
            try:
                with client.stream('POST','/api/chat',json={'query':item['query'],'user_id':'eval_user','session_id':f'latency_{i}'}) as response:
                    record['status_code']=response.status_code
                    response.raise_for_status()
                    for line in response.iter_lines():
                        if not line.startswith('data: '):continue
                        event=json.loads(line[6:])
                        if event.get('content'):
                            if first is None:first=time.perf_counter()
                            content+=event['content']
                        if event.get('done'):done=True
                record.update(status='ok' if first is not None and done else 'incomplete',
                              first_content_ms=(first-start)*1000 if first is not None else None,
                              complete_ms=(time.perf_counter()-start)*1000,content=content,done=done)
            except Exception as exc:
                record.update(status='error',error_type=type(exc).__name__,elapsed_ms=(time.perf_counter()-start)*1000,content=content)
            results.append(record)
            with (out/'raw.jsonl').open('a',encoding='utf-8') as f:f.write(json.dumps(record,ensure_ascii=False)+'\n')
            print(json.dumps({k:v for k,v in record.items() if k!='content'},ensure_ascii=False),flush=True)
            if record['status']!='ok':break
    summary={'variant':VARIANT,'scheduled':len(schedule),'executed':len(results),'schedule_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'by_arm':{}}
    for arm in ['cache_off','cache_hit']:
        subset=[r for r in results if r['arm']==arm];ok=[r['first_content_ms'] for r in subset if r['status']=='ok']
        summary['by_arm'][arm]={'n':len(subset),'successes':len(ok),'errors':len(subset)-len(ok),
                               'mean_first_content_ms':statistics.mean(ok) if ok else None,
                               'median_first_content_ms':statistics.median(ok) if ok else None}
    (out/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({'run_dir':str(out),'summary':summary},ensure_ascii=False),flush=True)

if __name__=='__main__':
    sys.stdout.reconfigure(encoding='utf-8');main()
