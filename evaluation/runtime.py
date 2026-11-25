import os
import sys
import types
from pathlib import Path
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent
PROJECT = ROOT.parent
VARIANT = os.getenv('CLOUDAGENT_SOURCE_VARIANT', 'baseline')
if VARIANT not in ('baseline', 'working'):
    raise ValueError('Unknown source variant')
SOURCE = PROJECT / ('source_' + VARIANT)
CACHE_COLLECTION = os.getenv('EVAL_CACHE_COLLECTION', 'cloudagent_eval_cache_20261124')
DOC_COLLECTION = os.getenv('EVAL_DOC_COLLECTION', 'cloudagent_eval_docs_20261124')

def configure():
    load_dotenv(PROJECT / '.env', override=False)
    key = os.getenv('DASHSCOPE_API_KEY', '').strip()
    if not key or key.startswith('replace-'):
        raise RuntimeError('Set DASHSCOPE_API_KEY in the repository .env')
    defaults = {'MODEL': 'qwen-plus',
                'BASE_URL': 'https://dashscope.aliyuncs.com/compatible-mode/v1',
                'MILVUS_HOST': '127.0.0.1', 'MILVUS_PORT': '19530',
                'REDIS_URL': 'redis://127.0.0.1:16379/12',
                'NEO4J_URI': 'bolt://127.0.0.1:17687', 'NEO4J_USER': 'neo4j',
                'NEO4J_PASSWORD': 'cloudagent_local', 'LANGCHAIN_TRACING_V2': 'false'}
    for name, value in defaults.items():
        os.environ.setdefault(name, value)
    sys.path[:0] = [str(SOURCE / 'agent'), str(SOURCE / 'app')]
    for name, rel in [('core', 'core'), ('core.workflow', 'core/workflow'), ('agents', 'agents')]:
        if name not in sys.modules:
            module = types.ModuleType(name)
            module.__path__ = [str(SOURCE / 'agent' / rel)]
            module.__package__ = name
            sys.modules[name] = module
    return key

def cache_module():
    import infra.cache as module
    module.COLLECTION_NAME = CACHE_COLLECTION
    return module
