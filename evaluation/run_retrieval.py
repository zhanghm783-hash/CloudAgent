import os
import hashlib
import json
import sys
import time
from datetime import datetime
from runtime import configure, ROOT, DOC_COLLECTION

def main():
    key=configure()
    from langchain_community.embeddings import DashScopeEmbeddings
    from langchain_milvus import Milvus
    from langchain_openai import ChatOpenAI
    from langchain_community.callbacks.manager import get_openai_callback
    from tools import vector_tool,graph_tool
    contract=json.loads((ROOT/'retrieval_contract_v2.json').read_text(encoding='utf-8'))
    assert hashlib.sha256((ROOT/'retrieval_cases_v2.json').read_bytes()).hexdigest()==contract['cases_sha256']
    cases=json.loads((ROOT/'retrieval_cases_v2.json').read_text(encoding='utf-8'))
    out=ROOT/'local_runs'/('retrieval_'+datetime.now().strftime('%Y%m%d_%H%M%S'));out.mkdir(parents=True)
    vector_tool._milvus_instance=Milvus(embedding_function=DashScopeEmbeddings(model='text-embedding-v2'),connection_args={'uri':os.getenv('CLOUDAGENT_MILVUS_URI', 'http://127.0.0.1:19530')},collection_name=DOC_COLLECTION,drop_old=False,auto_id=True)
    graph_chain=graph_tool._get_graph_chain()
    graph=graph_tool._graph_instance
    original_query=graph.query
    captured=[]
    def capture_query(query,params=None,**kwargs):
        if any(word in query.upper().split() for word in ['DELETE','DETACH','CREATE','MERGE','SET','DROP','REMOVE']):
            raise ValueError('Evaluation query must be read-only')
        rows=original_query(query,params or {},**kwargs)
        captured.append({'query':query,'params':params or {},'rows':rows})
        return rows
    graph.query=capture_query
    judge=ChatOpenAI(api_key=key,model='qwen-plus',temperature=0,base_url='https://dashscope.aliyuncs.com/compatible-mode/v1',max_tokens=1200,timeout=40,max_retries=0)
    results=[]
    with get_openai_callback() as usage:
        for i,case in enumerate(cases):
            captured.clear();start=time.perf_counter()
            record=dict(case)
            try:
                vector=vector_tool.query_vector_db.invoke({'query':case['query']})
                graph_answer=graph_tool.query_knowledge_graph.invoke({'query':case['query']})
                graph_evidence=json.dumps(captured,ensure_ascii=False,default=str) if captured else ''
                contexts={'vector':vector[:3000],'hybrid':vector[:1500]+'\n[GRAPH RAW DATA]\n'+graph_evidence[:1500]}
                order=['vector','hybrid'] if i%2==0 else ['hybrid','vector']
                record.update(vector_tool_output=vector,graph_tool_output=graph_answer,graph_raw=captured.copy(),contexts=contexts,blind_order=order)
                prompt=('判断两组检索上下文是否完整支持问题要求的全部事实。只能根据上下文，不能用常识或模型知识补齐。'
                        '参考原文用于确定事实标准。缺少任一要求的事实判false；仅出现不相关数值不能算命中。'
                        '图查询及真实数据库结果可以作为证据，报错或无结果不是证据。'
                        '返回JSON对象，键A和B，每个值含complete布尔值、reason中文理由（30字以内）和evidence摘录（100字以内）。\n'
                        +json.dumps({'question':case['query'],'reference':case['gold_reference_excerpt'],
                                     'A':contexts[order[0]],'B':contexts[order[1]]},ensure_ascii=False))
                response=judge.invoke(prompt,response_format={'type':'json_object'})
                record['raw_judge_response']=response.content
                record['judge_response_metadata']=response.response_metadata
                grading=json.loads(response.content)
                record['raw_judgment']=grading
                record['judgments']={arm:grading[label] for label,arm in zip(['A','B'],order)}
                assert all(isinstance(v['complete'],bool) for v in record['judgments'].values())
                record['status']='ok'
            except Exception as exc:
                record.update(status='error',error_type=type(exc).__name__)
            record['elapsed_s']=time.perf_counter()-start
            results.append(record)
            with (out/'raw.jsonl').open('a',encoding='utf-8') as f:f.write(json.dumps(record,ensure_ascii=False,default=str)+'\n')
            print(json.dumps({'id':case['id'],'status':record['status'],'judgments':record.get('judgments')},ensure_ascii=False),flush=True)
            estimated=(usage.prompt_tokens*.8+usage.completion_tokens*8)/1_000_000
            if record['status']=='error' or estimated>1.5:break
        summary={'scheduled':len(cases),'executed':len(results),'errors':sum(r['status']=='error' for r in results),
                 'counts':{arm:sum(bool(r.get('judgments',{}).get(arm,{}).get('complete')) for r in results) for arm in ['vector','hybrid']},
                 'input_tokens':usage.prompt_tokens,'output_tokens':usage.completion_tokens,
                 'conservative_estimated_rmb':(usage.prompt_tokens*.8+usage.completion_tokens*8)/1_000_000,
                 'grading':'AI preliminary judgments, requires inspection of raw contexts', 'contract_sha256':contract['cases_sha256']}
        if len(results)==len(cases):summary['rates']={arm:n/len(cases) for arm,n in summary['counts'].items()}
        (out/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
        print(json.dumps({'run_dir':str(out),'summary':summary},ensure_ascii=False),flush=True)

if __name__=='__main__':
    sys.stdout.reconfigure(encoding='utf-8');main()
