"""Check Python syntax, JSONL records and public-package file hygiene."""
import json
import os
import re
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
SKIP={'node_modules','__pycache__','.venv','.git','dist','.verification','local_runs','local_reports','local_knowledge'}
TOKEN=re.compile(r'(?i)(sk-[a-z0-9_-]{18,}|gh[pousr]_[a-z0-9]{20,}|github_pat_[a-z0-9_]{20,}|AKIA[0-9A-Z]{16}|Bearer\s+[a-z0-9_-]{24,})')


def public_files():
    for folder,dirs,files in os.walk(ROOT):
        dirs[:]=[d for d in dirs if d not in SKIP]
        for name in files:yield Path(folder)/name


def main():
    issues=[];python_n=0;jsonl_rows=0;files=list(public_files())
    for p in files:
        rel=p.relative_to(ROOT).as_posix()
        if p.name=='.env' or p.suffix in {'.pyc','.db','.sqlite','.log'}:issues.append((rel,'runtime file'))
        try:text=p.read_text(encoding='utf-8-sig')
        except UnicodeDecodeError:continue
        if TOKEN.search(text):issues.append((rel,'credential-shaped literal'))
        if re.search(r'C:[\\/]+Users[\\/]+',text,re.I):issues.append((rel,'machine path'))
        if p.suffix=='.py':
            compile(text,str(p),'exec');python_n+=1
        if p.suffix=='.jsonl':
            for line in text.splitlines():
                if line.strip():json.loads(line);jsonl_rows+=1
    if issues:
        print(json.dumps({'issues':issues},ensure_ascii=False,indent=2));raise SystemExit(1)
    print(json.dumps({'public_files':len(files),'python_syntax_checked':python_n,'jsonl_rows_checked':jsonl_rows,'file_hygiene':'passed'},ensure_ascii=False))


if __name__=='__main__':main()
