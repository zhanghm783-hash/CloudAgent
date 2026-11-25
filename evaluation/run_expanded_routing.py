import asyncio
import hashlib
import json
import os
import sys
import time
from datetime import datetime, timezone
from runtime import configure, ROOT, SOURCE, VARIANT


async def main():
    configure()
    from agents.orchestrator import OrchestratorAgent
    contract=json.loads((ROOT/'routing_contract_expanded_v1.json').read_text(encoding='utf-8'))
    data=(ROOT/'routing_cases_expanded_v1.json').read_bytes()
    assert hashlib.sha256(data).hexdigest()==contract['cases_sha256']
    assert hashlib.sha256((SOURCE/'agent/agents/orchestrator.py').read_bytes()).hexdigest()==contract['source_sha256'][VARIANT]
    repeat='--repeat' in sys.argv
    cases=json.loads(data)
    if repeat:
        assert VARIANT=='working'
        cases=[c for i,c in enumerate(cases) if i%10 in (0,5)]
    out=ROOT/'local_runs'/f'routing_expanded_{VARIANT}_{"repeat" if repeat else "main"}_{datetime.now():%Y%m%d_%H%M%S}'
    out.mkdir(parents=True)
    llm=OrchestratorAgent().llm
    llm.max_retries=0
    llm.request_timeout=35
    sem=asyncio.Semaphore(4)
    records=[]
    async def one(case):
        async with sem:
            row=dict(case)
            t=time.perf_counter()
            class Capture:
                async def ainvoke(self,messages):
                    res=await llm.ainvoke(messages,max_tokens=64)
                    row.update(raw_model_response=res.content,model_metadata=res.response_metadata,usage=res.usage_metadata)
                    return res
            local=OrchestratorAgent.__new__(OrchestratorAgent)
            local.llm=Capture()
            try:
                state=dict(messages=[('user',case['query'])],user_id='eval_user',session_id=case['id'],memory_context=case['memory_context'],next_agent='',metadata={})
                res=await local.route(state)
                row.update(actual_next_agent=res['next_agent'],actual_finops=bool(res['metadata'].get('is_finops_workflow')),status='ok')
                row['correct']=row['actual_next_agent']==case['expected_next_agent'] and row['actual_finops']==case['expected_finops']
            except Exception as exc:
                row.update(status='error',correct=False,error_type=type(exc).__name__)
            row.update(elapsed_s=time.perf_counter()-t,utc=datetime.now(timezone.utc).isoformat())
            with (out/'raw.jsonl').open('a',encoding='utf-8') as f:
                f.write(json.dumps(row,ensure_ascii=False,default=str)+'\n')
            return row
    for start in range(0,len(cases),4):
        batch=await asyncio.gather(*(one(c) for c in cases[start:start+4]))
        records.extend(batch)
        tokens_in=sum((r.get('usage') or {}).get('input_tokens',0) for r in records)
        tokens_out=sum((r.get('usage') or {}).get('output_tokens',0) for r in records)
        cost=(tokens_in*.8+tokens_out*8)/1e6
        print(json.dumps(dict(variant=VARIANT,executed=len(records),correct=sum(r['correct'] for r in records),estimated_rmb=cost),ensure_ascii=False),flush=True)
        if any(r['status']=='error' for r in batch) or cost>=.22:
            break
    summary=dict(variant=VARIANT,repeat=repeat,scheduled=len(cases),executed=len(records),correct=sum(r['correct'] for r in records),errors=sum(r['status']=='error' for r in records),input_tokens=tokens_in,output_tokens=tokens_out,conservative_estimated_rmb=cost,cases_sha256=contract['cases_sha256'],source_sha256=contract['source_sha256'][VARIANT])
    if len(records)==len(cases):
        summary['accuracy']=summary['correct']/len(cases)
    (out/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(dict(run_dir=str(out),summary=summary),ensure_ascii=False),flush=True)


if __name__=='__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    asyncio.run(main())
