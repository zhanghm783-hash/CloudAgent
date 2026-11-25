import asyncio
import hashlib
import json
import sys
import time
from datetime import datetime
from runtime import configure, cache_module, ROOT, CACHE_COLLECTION,VARIANT

async def main():
    configure()
    m=cache_module()
    out=ROOT/'local_runs'/('cache_'+VARIANT+'_'+datetime.now().strftime('%Y%m%d_%H%M%S'))
    out.mkdir(parents=True)
    contract=json.loads((ROOT/'cache_contract_v1.json').read_text(encoding='utf-8'))
    assert hashlib.sha256((ROOT/'cache_cases_v1.json').read_bytes()).hexdigest()==contract['fixture_sha256']
    rows=json.loads((ROOT/'cache_cases_v1.json').read_text(encoding='utf-8'))
    seed=json.loads((ROOT/'cache_seed_v1.json').read_text(encoding='utf-8'))
    cache=m.SemanticCache()
    await cache.initialize()
    if not cache.available:raise RuntimeError('Cache initialization unavailable; no measurement')
    before=cache._client.get_collection_stats(CACHE_COLLECTION)
    (out/'environment.json').write_text(json.dumps({'collection':CACHE_COLLECTION,'stats_before':before,'metric':'COSINE','threshold':m.L1_SEMANTIC_DISTANCE_THRESHOLD},indent=2),encoding='utf-8')
    for item in seed:
        await cache.set_cache(item['query'],item['response'])
    cache._client.flush(CACHE_COLLECTION)
    expected_questions={item['query']:i for i,item in enumerate(seed)}
    results=[]
    for item in rows:
        start=time.perf_counter()
        hit=await cache.get_cache(item['query'],'eval_user')
        record={**item,'latency_ms':(time.perf_counter()-start)*1000,'hit':hit,
                'matched_index':expected_questions.get(hit['matched_question']) if hit else None}
        record['false_hit']=bool(hit) and (item['expected_cache_index'] is None or record['matched_index']!=item['expected_cache_index'])
        record['correct_positive_hit']=bool(hit) and not record['false_hit']
        results.append(record)
        with (out/'raw.jsonl').open('a',encoding='utf-8') as f:f.write(json.dumps(record,ensure_ascii=False)+'\n')
        print(json.dumps({'id':item['id'],'hit':bool(hit),'false_hit':record['false_hit']},ensure_ascii=False),flush=True)
    hits=sum(bool(r['hit']) for r in results)
    summary={'variant':VARIANT,'total':len(results),'hits':hits,'hit_rate':hits/len(results),
             'false_hits':sum(r['false_hit'] for r in results),
             'false_hit_rate_among_hits':sum(r['false_hit'] for r in results)/hits if hits else None,
             'by_kind':{kind:{'n':sum(r['kind']==kind for r in results),'hits':sum(r['kind']==kind and bool(r['hit']) for r in results),'false_hits':sum(r['kind']==kind and r['false_hit'] for r in results)} for kind in sorted({r['kind'] for r in results})},
             'scope':f'{VARIANT} cache logic on 32 curated requests, four original preset answers; not production hit rate'}
    (out/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({'run_dir':str(out),'summary':summary},ensure_ascii=False),flush=True)
    cache._client.close()

if __name__=='__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    asyncio.run(main())
