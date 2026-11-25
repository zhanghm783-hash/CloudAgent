"""Repository configuration and import paths shared by command-line tools."""
import os
import sys
import types
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/'source_working'


def configure(require_key=True):
    from dotenv import load_dotenv
    load_dotenv(ROOT/'.env',override=False)
    defaults={'MODEL':'qwen-plus','BASE_URL':'https://dashscope.aliyuncs.com/compatible-mode/v1',
              'MILVUS_HOST':'127.0.0.1','MILVUS_PORT':'19530',
              'REDIS_URL':'redis://127.0.0.1:16379/0','MYSQL_HOST':'127.0.0.1',
              'MYSQL_PORT':'3307','MYSQL_USER':'cloudagent','MYSQL_PASSWORD':'cloudagent_local',
              'MYSQL_DATABASE':'cloud_platform','NEO4J_URI':'bolt://127.0.0.1:17687',
              'NEO4J_USER':'neo4j','NEO4J_PASSWORD':'cloudagent_local','LANGCHAIN_TRACING_V2':'false'}
    for key,value in defaults.items():os.environ.setdefault(key,value)
    if require_key and (not os.getenv('DASHSCOPE_API_KEY') or os.environ['DASHSCOPE_API_KEY'].startswith('replace-')):
        raise RuntimeError('Fill DASHSCOPE_API_KEY in the repository .env')
    sys.path[:0]=[str(SOURCE/'agent'),str(SOURCE/'app')]
    # Import the requested modules directly instead of eager aggregate imports.
    for name,rel in [('core','core'),('core.workflow','core/workflow'),('agents','agents')]:
        if name not in sys.modules:
            module=types.ModuleType(name);module.__path__=[str(SOURCE/'agent'/rel)];module.__package__=name;sys.modules[name]=module
    os.environ['PATH']=str(Path(sys.executable).parent)+os.pathsep+os.environ.get('PATH','')
    return SOURCE
