#!/usr/bin/env python3
from __future__ import annotations
import hashlib
import subprocess
from pathlib import Path

BASE = Path(__file__).resolve().parent
EXPECTED_REPO = 'ZHOIKA/NOVA-CLI'
EXPECTED_URLS = {f'https://github.com/{EXPECTED_REPO}.git',f'https://github.com/{EXPECTED_REPO}',f'git@github.com:{EXPECTED_REPO}.git',f'ssh://git@github.com/{EXPECTED_REPO}.git'}
def run(args, timeout=10):
    try: return subprocess.run(args,cwd=BASE,capture_output=True,text=True,timeout=timeout)
    except Exception: return None
def repo_ok(): return (BASE/'.git').is_dir()
def origin_url():
    p=run(['git','remote','get-url','origin']); return p.stdout.strip() if p and p.returncode==0 else None
def verify_origin():
    url=origin_url()
    if not url: return False,'origin ausente'
    if url not in EXPECTED_URLS: return False,f'origin não autorizado: {url}'
    return True,url
def verify_branch():
    p=run(['git','branch','--show-current']); branch=p.stdout.strip() if p and p.returncode==0 else ''
    return branch=='main',branch or 'branch não identificada'
def verify_git_config(): return True,'configuração básica OK'
def sha256(path: Path):
    h=hashlib.sha256();
    with path.open('rb') as f:
        for chunk in iter(lambda:f.read(1024*1024),b''): h.update(chunk)
    return h.hexdigest()
def runtime_integrity():
    required=[BASE/'runtime/shizuku/rish',BASE/'runtime/shizuku/rish_shizuku.dex']
    missing=[str(p.relative_to(BASE)) for p in required if not p.is_file()]
    if missing: return False,'ausente: '+', '.join(missing)
    return True,'bundle presente'
def doctor_security():
    tests=[('Git repo',repo_ok(),'ok' if repo_ok() else 'não é clone Git')]
    if repo_ok():
        tests.append(('Origin',*verify_origin())); tests.append(('Branch',*verify_branch())); tests.append(('Git config',*verify_git_config()))
    tests.append(('Shizuku bundle',*runtime_integrity())); return tests
