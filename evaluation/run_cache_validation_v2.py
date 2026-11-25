import asyncio
import hashlib
import importlib.util
import json
import os
import sys
from datetime import datetime
from runtime import configure,ROOT,PROJECT,CACHE_COLLECTION
VERSION=os.getenv('CLOUDAGENT_CACHE_VALIDATION','v2')
assert VERSION in ('v2','v3')

def load_cache(variant):
    p=PROJECT/f'source_{variant}/app/infra/cache.py'
    spec=importlib.util.spec_from_file_location('eval_cache_'+variant,p)
    mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
    mod.COLLECTION_NAME=CACHE_COLLECTION
    return mod

async def main():
    key=configure()
    from openai import AsyncOpenAI
    from pymilvus import MilvusClient
    contract=json.loads((ROOT/f'cache_contract_validation_{VERSION}.json').read_text(encoding='utf-8'))
    data=(ROOT/f'cache_cases_validation_{VERSION}.json').read_bytes()
    assert hashlib.sha256(data).hexdigest()==contract['cases_sha256']
    cases=json.loads(data)
    freeze={'cache_validation_sha256':contract['cases_sha256'],
            'working_cache_sha256':hashlib.sha256((PROJECT/'source_working/app/infra/cache.py').read_bytes()).hexdigest(),
            'working_router_sha256':hashlib.sha256((PROJECT/'source_working/agent/agents/orchestrator.py').read_bytes()).hexdigest(),
            'threshold_similarity':.65 if VERSION=='v3' else .72,'minimum_margin':.10,'scope':'Code fixed before validation query scores; no API judge, matched cache ID vs frozen label'}
    stamp=ROOT/f'improvement_frozen_{VERSION}.json'
    if stamp.exists():assert json.loads(stamp.read_text(encoding='utf-8'))==freeze
    else:stamp.write_text(json.dumps(freeze,ensure_ascii=False,indent=2),encoding='utf-8')
    out=ROOT/'local_runs'/('cache_validation_'+VERSION+'_'+datetime.now().strftime('%Y%m%d_%H%M%S'));out.mkdir(parents=True)
    client=MilvusClient(uri=os.getenv('CLOUDAGENT_MILVUS_URI', 'http://127.0.0.1:19530'))
    seeds=json.loads((ROOT/'cache_seed_v1.json').read_text(encoding='utf-8'))
    mapping={s['query']:i for i,s in enumerate(seeds)}
    api=AsyncOpenAI(api_key=key,base_url=os.environ['BASE_URL'],max_retries=0,timeout=35)
    caches={variant:load_cache(variant).SemanticCache() for variant in ['baseline','working']}
    stats_before=client.get_collection_stats(CACHE_COLLECTION)
    tokens=0;results=[]
    for case in cases:
        normalized=' '.join(case['query'].strip().lower().split())
        response=await api.embeddings.create(model='text-embedding-v2',input=normalized)
        tokens+=response.usage.total_tokens
        vector=response.data[0].embedding
        class SharedEmbedding:
            async def aembed_query(self,text):
                assert text==normalized
                return vector
        candidates=client.search(CACHE_COLLECTION,data=[vector],limit=4,filter='enabled == 1 and scope == "public"',output_fields=['question'])
        record={**case,'embedding':vector,'candidates':[{'index':mapping[x['entity']['question']],'score':float(x['distance'])} for x in candidates[0]],'variants':{}}
        for variant,cache in caches.items():
            cache._available=True;cache._client=client;cache._embeddings=SharedEmbedding()
            hit=await cache.get_cache(case['query'],'eval_user')
            actual=mapping.get(hit['matched_question']) if hit else None
            wrong=bool(hit) and (case['expected_cache_index'] is None or actual!=case['expected_cache_index'])
            record['variants'][variant]={'hit':hit,'matched_index':actual,'false_hit':wrong}
        results.append(record)
        with (out/'raw.jsonl').open('a',encoding='utf-8') as f:f.write(json.dumps(record,ensure_ascii=False)+'\n')
        print(json.dumps({'id':case['id'],'kind':case['kind'],'expected':case['expected_cache_index'],
                         'baseline_hit':bool(record['variants']['baseline']['hit']),
                         'working_hit':bool(record['variants']['working']['hit']),
                         'working_false_hit':record['variants']['working']['false_hit']},ensure_ascii=False),flush=True)
    summary={'n':len(results),'cases_sha256':contract['cases_sha256'],'input_tokens':tokens,
             'embedding_estimated_rmb':tokens*.7/1_000_000,'embedding_model':'text-embedding-v2',
             'execution':'Same actual query embedding shared across both original cache implementations; each executes real Milvus queries; no learned judge',
             'collection_stats_before':stats_before,'collection_stats_after':client.get_collection_stats(CACHE_COLLECTION),'variants':{}}
    for variant in caches:
        hits=sum(bool(r['variants'][variant]['hit']) for r in results)
        summary['variants'][variant]={'hits':hits,'hit_rate':hits/len(results),'false_hits':sum(r['variants'][variant]['false_hit'] for r in results),
          'by_kind':{kind:{'n':sum(r['kind']==kind for r in results),
                          'hits':sum(r['kind']==kind and bool(r['variants'][variant]['hit']) for r in results),
                          'false_hits':sum(r['kind']==kind and r['variants'][variant]['false_hit'] for r in results)} for kind in sorted({r['kind'] for r in results})}}
    (out/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({'run_dir':str(out),'summary':summary},ensure_ascii=False),flush=True)
    client.close();await api.close()

if __name__=='__main__':
    sys.stdout.reconfigure(encoding='utf-8');asyncio.run(main())
