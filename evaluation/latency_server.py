import asyncio
import json
import sys
import os
from runtime import configure,cache_module,ROOT,DOC_COLLECTION,VARIANT

configure()
from fastapi import FastAPI, HTTPException
from contextlib import asynccontextmanager
from langchain_community.embeddings import DashScopeEmbeddings
from langchain_milvus import Milvus
from core.workflow.graph_manager import AgentGraphManager
from tools import vector_tool
import service.chat_service as service
from router.chat import router

@asynccontextmanager
async def lifespan(app):
    vector_tool._milvus_instance=Milvus(embedding_function=DashScopeEmbeddings(model='text-embedding-v2'),connection_args={'uri':os.getenv('CLOUDAGENT_MILVUS_URI', 'http://127.0.0.1:19530')},collection_name=DOC_COLLECTION,drop_old=False,auto_id=True)
    manager=AgentGraphManager()
    for agent in [manager.orchestrator,manager.product_node,manager.billing_node,manager.promotion_node,manager.recommendation_node,manager.finops_node]:
        agent.llm.max_retries=0
        agent.llm.request_timeout=40
        agent.llm.max_tokens=800
    service.graph=manager.build_graph()
    service.memory=None  # same empty-history condition in both arms; no shared memory writes
    await cache_module().semantic_cache.initialize()
    if not service.semantic_cache.available:raise RuntimeError('Cache unavailable')
    manifest={'source_handler':f'source_{VARIANT}/app/service/chat_service.py:stream_chat',
              'source_endpoint':f'source_{VARIANT}/app/router/chat.py:chat_endpoint',
              'variant':VARIANT,
              'memory':'disabled, empty history in both arms',
              'namespaces':'dedicated cache, document collection and Neo4j container',
              'generation_max_tokens':800,'max_retries':0,'model':'qwen-plus',
              'scope':'Original graph, router endpoint and stream handler in isolated harness; no Vue browser timing or production authentication'}
    (ROOT/f'latency_environment_{VARIANT}.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
    yield
    service.semantic_cache._client.close()

app=FastAPI(lifespan=lifespan)
app.include_router(router,prefix='/api')

@app.get('/health')
def health():return {'ready':True}

@app.post('/evaluation/cache/{enabled}')
def set_cache(enabled:int):
    if enabled not in (0,1):raise HTTPException(400)
    service.semantic_cache._available=bool(enabled)
    return {'cache_enabled':bool(enabled)}

if __name__=='__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    import uvicorn
    uvicorn.run(app,host='127.0.0.1',port=int(os.getenv('CLOUDAGENT_EVAL_PORT','15001')),log_level='warning')
