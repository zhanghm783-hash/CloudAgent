"""Run a fresh model-backed measurement into evaluation/local_runs."""
import argparse
import os
import subprocess
import sys
from common import ROOT,configure


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('metric',choices=['routing','routing-repeat','cache','retrieval','latency-server','latency'])
    parser.add_argument('--variant',choices=['baseline','working'],default='working')
    parser.add_argument('--port',type=int,default=15002)
    args=parser.parse_args()
    configure()
    mapping={'routing':'run_expanded_routing.py','routing-repeat':'run_expanded_routing.py','cache':'run_cache_validation_v2.py','retrieval':'run_expanded_retrieval.py','latency-server':'latency_server.py','latency':'run_latency.py'}
    env=dict(os.environ,CLOUDAGENT_SOURCE_VARIANT=args.variant,CLOUDAGENT_CACHE_VALIDATION='v3',CLOUDAGENT_EVAL_PORT=str(args.port))
    env['CLOUDAGENT_MILVUS_URI']=f"http://{env['MILVUS_HOST']}:{env['MILVUS_PORT']}"
    command=[sys.executable,str(ROOT/'evaluation'/mapping[args.metric])]
    if args.metric=='routing-repeat':command.append('--repeat')
    raise SystemExit(subprocess.call(command,cwd=ROOT,env=env))


if __name__=='__main__':main()
