import asyncio
import contextlib
import hashlib
import importlib.metadata
import io
import json
import os
import sys
import time
import types
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PROJECT = ROOT.parent
REPO = PROJECT.parent
VARIANT = os.getenv('CLOUDAGENT_SOURCE_VARIANT', 'baseline')
assert VARIANT in ('baseline','working')
SOURCE = PROJECT / ('source_' + VARIANT)
CASESET = os.getenv('CLOUDAGENT_ROUTING_CASESET','v1')
assert CASESET in ('v1','validation_v2')

async def main():
    from runtime import configure
    configure()
    sys.path.insert(0, str(SOURCE / 'agent'))
    # Isolate the router unit from package initializers which eagerly import all specialists.
    # Source files and routing logic remain unchanged; this is not a full application boot test.
    for name, path in [('core', 'core'), ('core.workflow', 'core/workflow'), ('agents', 'agents')]:
        namespace = types.ModuleType(name)
        namespace.__path__ = [str(SOURCE / 'agent' / path)]
        namespace.__package__ = name
        sys.modules[name] = namespace
    from agents.orchestrator import OrchestratorAgent
    contract = json.loads((ROOT / f'routing_contract_{CASESET}.json').read_text(encoding='utf-8'))
    raw = (ROOT / f'routing_cases_{CASESET}.json').read_bytes()
    assert hashlib.sha256(raw).hexdigest() == contract['cases_sha256']
    cases = json.loads(raw)
    run_dir = ROOT/'local_runs'/ ('routing_' + VARIANT + '_' + CASESET + '_' + datetime.now().strftime('%Y%m%d_%H%M%S'))
    run_dir.mkdir(parents=True)
    result_path = run_dir / 'raw.jsonl'
    sem = asyncio.Semaphore(2)
    router = OrchestratorAgent()
    llm = router.llm
    llm.max_retries = 0
    llm.request_timeout = 35
    usages = []

    async def one(case):
        async with sem:
            record = dict(case)
            started = time.perf_counter()
            class Capture:
                async def ainvoke(self, messages):
                    response = await llm.ainvoke(messages, max_tokens=64)
                    record['raw_model_response'] = response.content
                    record['model_metadata'] = response.response_metadata
                    record['usage'] = response.usage_metadata
                    return response
            local = OrchestratorAgent.__new__(OrchestratorAgent)
            local.llm = Capture()
            state = {'messages': [('user', case['query'])], 'user_id': 'eval_user',
                     'session_id': case['id'], 'memory_context': case['memory_context'],
                     'next_agent': '', 'metadata': {}}
            try:
                result = await local.route(state)
                record['actual_next_agent'] = result['next_agent']
                record['actual_finops'] = bool(result['metadata'].get('is_finops_workflow'))
                record['correct'] = (record['actual_next_agent'] == case['expected_next_agent']
                                     and record['actual_finops'] == case['expected_finops'])
                record['status'] = 'ok'
            except Exception as exc:
                record.update(status='error', correct=False, error_type=type(exc).__name__)
            record['latency_ms'] = round((time.perf_counter()-started)*1000, 3)
            record['utc'] = datetime.now(timezone.utc).isoformat()
            with result_path.open('a', encoding='utf-8') as f:
                f.write(json.dumps(record, ensure_ascii=False, default=str)+'\n')
            usages.append(record.get('usage') or {})
            print(json.dumps({'id': case['id'], 'status': record['status'], 'correct': record['correct']}, ensure_ascii=False), flush=True)
            return record

    records = []
    for start in range(0, len(cases), 2):
        batch = await asyncio.gather(*(one(c) for c in cases[start:start+2]))
        records.extend(batch)
        if any(r['status'] == 'error' for r in batch):
            print('Stopped on request error; remaining cases were not executed.', flush=True)
            break
        cost = sum((u.get('input_tokens',0)*0.8 + u.get('output_tokens',0)*8)/1_000_000 for u in usages)
        if cost >= 2:
            break
    total_input = sum(u.get('input_tokens',0) for u in usages)
    total_output = sum(u.get('output_tokens',0) for u in usages)
    summary = {'variant':VARIANT,'caseset':CASESET,'model': llm.model_name, 'cases_sha256': contract['cases_sha256'],
               'scheduled': len(cases), 'executed': len(records),
               'correct': sum(r['correct'] for r in records),
               'errors': sum(r['status']=='error' for r in records),
               'accuracy_over_all_scheduled': sum(r['correct'] for r in records)/len(cases) if len(records)==len(cases) else None,
               'input_tokens': total_input, 'output_tokens': total_output,
               'conservative_estimated_rmb': (total_input*.8+total_output*8)/1_000_000,
               'dependency_versions': {p:importlib.metadata.version(p) for p in ['langchain-openai','langchain-core','langgraph']},
               'by_category': {k:{'count':sum(r['business_label']==k for r in records),
                                  'correct':sum(r['business_label']==k and r['correct'] for r in records)}
                               for k in sorted({c['business_label'] for c in cases})}}
    (run_dir/'summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2),encoding='utf-8')
    print(json.dumps({'run_dir':str(run_dir),'summary':summary},ensure_ascii=False),flush=True)

if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    asyncio.run(main())
