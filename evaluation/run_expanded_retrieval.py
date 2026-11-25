import os
import concurrent.futures
import hashlib
import json
import re
import sys
import threading
import time
from datetime import datetime, timezone
from pathlib import Path
from runtime import configure, ROOT, SOURCE, DOC_COLLECTION


def main():
    configure()
    from langchain_community.embeddings import DashScopeEmbeddings
    from langchain_milvus import Milvus
    from langchain_openai import ChatOpenAI
    from langchain_community.callbacks.manager import get_openai_callback
    from langchain_core.callbacks import BaseCallbackHandler
    from pymilvus import MilvusClient
    from tools import vector_tool, graph_tool
    contract=json.loads((ROOT/'retrieval_contract_expanded_v1.json').read_text(encoding='utf-8'))
    raw=(ROOT/'retrieval_cases_expanded_v1.json').read_bytes()
    assert hashlib.sha256(raw).hexdigest()==contract['cases_sha256']
    for p,sha in contract['source_sha256'].items():
        assert hashlib.sha256((SOURCE/p).read_bytes()).hexdigest()==sha
    dataset=json.loads(raw)
    cases=dataset['answerable']+dataset['unanswerable']
    resume=len(sys.argv)>1
    if resume:
        assert len(sys.argv)==3 and sys.argv[1]=='--resume'
        out=Path(sys.argv[2]).resolve()
        assert out.parent==(ROOT/'local_runs').resolve() and out.name.startswith('retrieval_expanded_uncapped_')
        records=[json.loads(line) for line in (out/'raw.jsonl').read_text(encoding='utf-8').splitlines()]
        assert 0<len(records)<len(cases)
        assert all(r['id']==c['id'] and r['query']==c['query'] and r['status']=='ok' for r,c in zip(records,cases))
        prior=json.loads((out/'summary.json').read_text(encoding='utf-8'))
        assert prior['errors']==0 and prior['cases_sha256']==contract['cases_sha256']
        base_cost=prior['conservative_estimated_rmb']
        segment_budget=.34
    else:
        out=ROOT/'local_runs'/f'retrieval_expanded_uncapped_{datetime.now():%Y%m%d_%H%M%S}'
        out.mkdir(parents=True)
        records=[]
        base_cost=0
        segment_budget=contract['max_estimated_rmb']
    vector_tool._milvus_instance=Milvus(embedding_function=DashScopeEmbeddings(model='text-embedding-v2'),connection_args={'uri':os.getenv('CLOUDAGENT_MILVUS_URI', 'http://127.0.0.1:19530')},collection_name=DOC_COLLECTION,drop_old=False,auto_id=True)
    client=MilvusClient(uri=os.getenv('CLOUDAGENT_MILVUS_URI', 'http://127.0.0.1:19530'))
    chain=graph_tool._get_graph_chain()
    graph=graph_tool._graph_instance
    graph_counts=lambda:dict(nodes=graph.query('MATCH (n) RETURN count(n) AS n')[0]['n'],edges=graph.query('MATCH ()-[r]->() RETURN count(r) AS n')[0]['n'])
    before=dict(milvus=client.get_collection_stats(DOC_COLLECTION),graph=graph_counts())
    local=threading.local()
    class ModelCapture(BaseCallbackHandler):
        def on_llm_end(self,response,**kwargs):
            if hasattr(local,'models'):
                local.models.append(dict(llm_output=response.llm_output,generations=[[g.text for g in gs] for gs in response.generations]))
        def on_llm_error(self,error,**kwargs):
            if hasattr(local,'model_errors'):
                local.model_errors.append(type(error).__name__)
    model_capture=ModelCapture()
    seen=set()
    def configure_models(obj):
        if id(obj) in seen:return
        seen.add(id(obj))
        if isinstance(obj,ChatOpenAI):
            obj.max_retries=0
            obj.request_timeout=35
            obj.callbacks=[model_capture]
        for name in ('llm','bound','steps','first','last','middle','qa_chain','cypher_generation_chain'):
            child=getattr(obj,name,None)
            if isinstance(child,(list,tuple)):
                for item in child:configure_models(item)
            elif child is not None:configure_models(child)
    configure_models(chain)
    original_query=graph.query
    def capture_query(query,params=None,**kwargs):
        if re.search(r'\b(DELETE|DETACH|CREATE|MERGE|SET|DROP|REMOVE|LOAD\s+CSV|FOREACH)\b',query,re.I):
            raise ValueError('Read-only evaluation')
        if re.search(r'\bCALL\b',query,re.I):
            raise ValueError('Procedures disabled during evaluation')
        try:
            rows=original_query(query,params or {},**kwargs)
        except Exception as exc:
            local.calls.append(dict(query=query,params=params or {},rows=[],error_type=type(exc).__name__))
            raise
        local.calls.append(dict(query=query,params=params or {},rows=rows))
        return rows
    graph.query=capture_query
    def one(case):
        local.calls=[]
        local.models=[]
        local.model_errors=[]
        t=time.perf_counter()
        row=dict(case)
        with get_openai_callback() as usage:
            try:
                vector=vector_tool.query_vector_db.invoke({'query':case['query']})
                graph_answer=graph_tool.query_knowledge_graph.invoke({'query':case['query']})
                evidence=json.dumps(local.calls,ensure_ascii=False,default=str) if local.calls else ''
                row.update(status='ok',vector_tool_output=vector,graph_tool_output=graph_answer,graph_raw=list(local.calls),contexts={'vector':vector[:3000],'hybrid':vector[:1500]+'\n[GRAPH RAW DATA]\n'+evidence[:1500]})
                if vector.startswith('查询向量数据库时发生错误'):
                    row.update(status='error',error_type='VectorToolError')
                if local.model_errors:
                    row.update(status='request_error',error_type=','.join(local.model_errors))
            except Exception as exc:
                row.update(status='error',error_type=type(exc).__name__)
            row.update(usage=dict(input_tokens=usage.prompt_tokens,output_tokens=usage.completion_tokens),model_calls=list(local.models),model_errors=list(local.model_errors),elapsed_s=time.perf_counter()-t,utc=datetime.now(timezone.utc).isoformat())
        return row
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
        for start in range(len(records),len(cases),2):
            batch=list(pool.map(one,cases[start:start+2]))
            for row in batch:
                with (out/'raw.jsonl').open('a',encoding='utf-8') as f:
                    f.write(json.dumps(row,ensure_ascii=False,default=str)+'\n')
            records.extend(batch)
            tokens_in=sum(r['usage']['input_tokens'] for r in records)
            tokens_out=sum(r['usage']['output_tokens'] for r in records)
            cost=(tokens_in*.8+tokens_out*8)/1e6
            print(json.dumps(dict(executed=len(records),scheduled=len(cases),errors=sum(r['status']!='ok' for r in records),estimated_rmb=cost),ensure_ascii=False),flush=True)
            if any(r['status']!='ok' for r in batch) or cost-base_cost>=segment_budget:
                break
    graph.query=original_query
    after=dict(milvus=client.get_collection_stats(DOC_COLLECTION),graph=graph_counts())
    summary=dict(scheduled=len(cases),executed=len(records),errors=sum(r['status']!='ok' for r in records),input_tokens=tokens_in,output_tokens=tokens_out,conservative_estimated_rmb=cost,cases_sha256=contract['cases_sha256'],environment_before=before,environment_after=after,environment_counts_unchanged=before==after,grading='Deferred to local frozen evidence checks; no LLM grader used',model_cap_tokens=None,runtime_revision='v3: same uncapped model, resume only unfinished suffix after segment budget; no question or label changes',resumed=resume,segment_base_rmb=base_cost,segment_budget_rmb=segment_budget)
    (out/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(dict(run_dir=str(out),summary=summary),ensure_ascii=False),flush=True)
    client.close()


if __name__=='__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    main()
