import argparse
import os
from common import configure


def main():
    parser=argparse.ArgumentParser(description='Run the CloudAgent HTTP API')
    parser.add_argument('--host',default='127.0.0.1')
    parser.add_argument('--port',type=int,default=5000)
    args=parser.parse_args()
    source=configure()
    os.chdir(source)
    import uvicorn
    uvicorn.run('app_main:app',host=args.host,port=args.port)


if __name__=='__main__':main()
