import os
import asyncio
import json
import sys
from runtime import configure, ROOT, CACHE_COLLECTION

async def main():
    configure()
    from openai import AsyncOpenAI
    from pymilvus import MilvusClient
    import os
    target=ROOT/'cache_score_development_v1.json'
    if target.exists():raise RuntimeError('Saved scores exist; use them for replay instead of calling again')
    cases=json.loads((ROOT/'cache_cases_v1.json').read_text(encoding='utf-8'))
    client=MilvusClient(uri=os.getenv('CLOUDAGENT_MILVUS_URI', 'http://127.0.0.1:19530'))
    api=AsyncOpenAI(api_key=os.environ['DASHSCOPE_API_KEY'],base_url=os.environ['BASE_URL'],max_retries=0,timeout=35)
    seeds=json.loads((ROOT/'cache_seed_v1.json').read_text(encoding='utf-8'))
    mapping={item['query']:i for i,item in enumerate(seeds)}
    rows=[];tokens=0
    for case in cases:
        normalized=' '.join(case['query'].strip().lower().split())
        response=await api.embeddings.create(model='text-embedding-v2',input=normalized)
        tokens+=response.usage.total_tokens
        vector=response.data[0].embedding
        candidates=client.search(CACHE_COLLECTION,data=[vector],limit=4,filter='enabled == 1 and scope == "public"',output_fields=['question','answer'])
        hits=[{'index':mapping[h['entity']['question']],'similarity':float(h['distance']),'question':h['entity']['question']} for h in candidates[0]]
        rows.append({**case,'embedding':vector,'candidates':hits})
        print(json.dumps({'id':case['id'],'kind':case['kind'],'expected':case['expected_cache_index'],'candidates':hits[:2]},ensure_ascii=False),flush=True)
    result={'model':'text-embedding-v2','input_tokens':tokens,'estimated_rmb':tokens*.7/1_000_000,'rows':rows}
    target.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    client.close();await api.close()

if __name__=='__main__':
    sys.stdout.reconfigure(encoding='utf-8');asyncio.run(main())
