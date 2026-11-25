import os
import asyncio
import importlib.util
import json
import sys
from datetime import datetime
from runtime import configure, ROOT, PROJECT, CACHE_COLLECTION

async def main():
    configure()
    from pymilvus import MilvusClient
    client=MilvusClient(uri=os.getenv('CLOUDAGENT_MILVUS_URI', 'http://127.0.0.1:19530'))
    caches={}
    for variant in ['baseline','working']:
        p=PROJECT/f'source_{variant}/app/infra/cache.py'
        spec=importlib.util.spec_from_file_location('replay_cache_'+variant,p)
        m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);m.COLLECTION_NAME=CACHE_COLLECTION
        obj=m.SemanticCache();obj._client=client;obj._available=True;caches[variant]=obj
    datasets={
      'development_v1':json.loads((ROOT/'cache_score_development_v1.json').read_text(encoding='utf-8'))['rows'],
      'exposed_v2':[json.loads(x) for x in (ROOT/'runs/cache_validation_v2_20261124_145902/raw.jsonl').read_text(encoding='utf-8').splitlines()]}
    seed=json.loads((ROOT/'cache_seed_v1.json').read_text(encoding='utf-8'));mapping={s['query']:i for i,s in enumerate(seed)}
    out=ROOT/'local_runs'/('cache_development_replay_'+datetime.now().strftime('%Y%m%d_%H%M%S'));out.mkdir(parents=True)
    summary={}
    for name,rows in datasets.items():
      results=[]
      for row in rows:
        normalized=' '.join(row['query'].strip().lower().split())
        class Replay:
          async def aembed_query(self,text):
            assert text==normalized
            return row['embedding']
        record={k:row[k] for k in ['id','query','expected_cache_index','kind']};record['variants']={}
        for variant,cache in caches.items():
          cache._embeddings=Replay()
          hit=await cache.get_cache(row['query'],'eval_user')
          actual=mapping[hit['matched_question']] if hit else None
          record['variants'][variant]={'hit':hit,'false_hit':bool(hit) and (row['expected_cache_index'] is None or actual!=row['expected_cache_index'])}
        results.append(record)
        with (out/f'{name}_raw.jsonl').open('a',encoding='utf-8') as f:f.write(json.dumps(record,ensure_ascii=False)+'\n')
      summary[name]={v:{'n':len(rows),'hits':sum(bool(r['variants'][v]['hit']) for r in results),
                       'false_hits':sum(r['variants'][v]['false_hit'] for r in results)} for v in caches}
    summary['scope']='Actual original/final get_cache code and live Milvus using saved real query embeddings; exposed development data, no new API calls'
    (out/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({'run_dir':str(out),'summary':summary},ensure_ascii=False));client.close()

if __name__=='__main__':
    sys.stdout.reconfigure(encoding='utf-8');asyncio.run(main())
