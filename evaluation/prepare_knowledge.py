import os
import hashlib
import importlib.util
import json
import sys
from runtime import configure, ROOT, SOURCE, DOC_COLLECTION

def main():
    configure()
    from langchain_core.documents import Document
    from langchain_text_splitters import RecursiveCharacterTextSplitter
    from langchain_community.embeddings import DashScopeEmbeddings
    from langchain_milvus import Milvus
    from pymilvus import MilvusClient
    from neo4j import GraphDatabase
    milvus=MilvusClient(uri=os.getenv('CLOUDAGENT_MILVUS_URI', 'http://127.0.0.1:19530'))
    initial_collections=milvus.list_collections()
    if DOC_COLLECTION in initial_collections:
        raise RuntimeError('Knowledge collection already exists; preserve it and inspect before reuse.')
    docs=[Document(page_content=p.read_text(encoding='utf-8'),metadata={'source':p.name}) for p in sorted((SOURCE/'mock_data').glob('*.md'))]
    splitter=RecursiveCharacterTextSplitter(chunk_size=500,chunk_overlap=50,separators=['\n## ','\n### ','\n\n','\n',' ',''])
    chunks=splitter.split_documents(docs)
    embeddings=DashScopeEmbeddings(model='text-embedding-v2')
    store=Milvus.from_documents(chunks,embeddings,connection_args={'uri':os.getenv('CLOUDAGENT_MILVUS_URI', 'http://127.0.0.1:19530')},collection_name=DOC_COLLECTION,drop_old=False,auto_id=True)
    milvus.flush(DOC_COLLECTION)
    # Reuse the supplied graph JSON; no new model extraction or changes to its facts.
    spec=importlib.util.spec_from_file_location('baseline_kg_builder', SOURCE/'agent/test/build_kg.py')
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    driver=GraphDatabase.driver(os.getenv('NEO4J_URI', 'bolt://127.0.0.1:17687'),auth=(os.getenv('NEO4J_USER', 'neo4j'),os.getenv('NEO4J_PASSWORD', 'cloudagent_local')))
    with driver.session() as session:
        n=session.run('MATCH (n) RETURN count(n) AS n').single()['n']
        if n:raise RuntimeError('New graph is not empty; preserve and inspect before reuse.')
    graph_files=[]
    for p in sorted((SOURCE/'mock_data').glob('*.json')):
        data=json.loads(p.read_text(encoding='utf-8'))
        module.import_to_neo4j(data)
        graph_files.append({'file':p.name,'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'nodes':len(data['nodes']),'edges':len(data['edges'])})
    with driver.session() as session:
        graph_counts={'nodes':session.run('MATCH (n) RETURN count(n) AS n').single()['n'],
                      'edges':session.run('MATCH ()-[r]->() RETURN count(r) AS n').single()['n']}
    result={'docs':len(docs),'chunks':len(chunks),'collection':DOC_COLLECTION,
            'stats':milvus.get_collection_stats(DOC_COLLECTION),'embedding_model':'text-embedding-v2',
            'original_splitter':{'chunk_size':500,'chunk_overlap':50,'separators':['\n## ','\n### ','\n\n','\n',' ','']},
            'initial_milvus_collections':initial_collections,'graph_files':graph_files,'graph_counts':graph_counts,
            'scope':'Dedicated CloudAgent knowledge collection and newly created dedicated Neo4j container only'}
    (ROOT/'knowledge_environment.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    (ROOT/'knowledge_chunks.json').write_text(json.dumps([{'text':d.page_content,'source':d.metadata['source']} for d in chunks],ensure_ascii=False,indent=2),encoding='utf-8')
    driver.close();milvus.close()
    print(json.dumps(result,ensure_ascii=False),flush=True)

if __name__=='__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    main()
