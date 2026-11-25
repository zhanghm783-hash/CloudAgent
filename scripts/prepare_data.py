"""Load documents, supplied graph records and four standard FAQ answers."""
import argparse
import asyncio
import importlib.util
import json
import os
from datetime import datetime,timezone
from common import ROOT,SOURCE,configure


async def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--mode',choices=['app','evaluation'],default='app')
    args=parser.parse_args()
    configure()
    from langchain_core.documents import Document
    from langchain_text_splitters import RecursiveCharacterTextSplitter
    from langchain_community.embeddings import DashScopeEmbeddings
    from langchain_milvus import Milvus
    from pymilvus import MilvusClient
    from neo4j import GraphDatabase
    doc_collection='cloud_product_docs' if args.mode=='app' else os.getenv('EVAL_DOC_COLLECTION','cloudagent_eval_docs_20261124')
    cache_collection='qa_semantic_cache' if args.mode=='app' else os.getenv('EVAL_CACHE_COLLECTION','cloudagent_eval_cache_20261124')
    uri=f"http://{os.environ['MILVUS_HOST']}:{os.environ['MILVUS_PORT']}"
    client=MilvusClient(uri=uri,**({'token':os.environ['MILVUS_API_KEY']} if os.getenv('MILVUS_API_KEY') else {}))
    if not client.has_collection(doc_collection):
        docs=[Document(page_content=p.read_text(encoding='utf-8'),metadata={'source':p.name}) for p in sorted((SOURCE/'mock_data').glob('*.md'))]
        chunks=RecursiveCharacterTextSplitter(chunk_size=500,chunk_overlap=50,separators=['\n## ','\n### ','\n\n','\n',' ','']).split_documents(docs)
        Milvus.from_documents(chunks,DashScopeEmbeddings(model='text-embedding-v2'),connection_args={'uri':uri},collection_name=doc_collection,auto_id=True,drop_old=False)
        client.flush(doc_collection)
    driver=GraphDatabase.driver(os.environ['NEO4J_URI'],auth=(os.environ['NEO4J_USER'],os.environ['NEO4J_PASSWORD']))
    with driver.session() as session:node_count=session.run('MATCH (n) RETURN count(n) AS n').single()['n']
    if node_count==0:
        spec=importlib.util.spec_from_file_location('cloudagent_graph_import',SOURCE/'agent/test/build_kg.py')
        importer=importlib.util.module_from_spec(spec);spec.loader.exec_module(importer)
        for p in sorted((SOURCE/'mock_data').glob('*.json')):importer.import_to_neo4j(json.loads(p.read_text(encoding='utf-8')))
    import infra.cache as cache
    cache.COLLECTION_NAME=cache_collection
    store=cache.SemanticCache();await store.initialize()
    if not store.available:raise RuntimeError('Cache collection initialization failed')
    for row in json.loads((ROOT/'evaluation/cache_seed_v1.json').read_text(encoding='utf-8')):
        await store.set_cache(row['query'],row['response'])
    store._client.flush(cache_collection)
    with driver.session() as session:
        graph={'nodes':session.run('MATCH (n) RETURN count(n) AS n').single()['n'],'edges':session.run('MATCH ()-[r]->() RETURN count(r) AS n').single()['n']}
    record={'mode':args.mode,'document_collection':doc_collection,'document_stats':client.get_collection_stats(doc_collection),'cache_collection':cache_collection,'cache_stats':client.get_collection_stats(cache_collection),'graph':graph,'utc':datetime.now(timezone.utc).isoformat()}
    output=ROOT/'evaluation/local_knowledge';output.mkdir(parents=True,exist_ok=True)
    (output/f'{args.mode}.json').write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(record,ensure_ascii=False,indent=2))
    store._client.close();client.close();driver.close()


if __name__=='__main__':asyncio.run(main())
