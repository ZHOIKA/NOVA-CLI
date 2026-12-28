#!/usr/bin/env python3
from __future__ import annotations
import subprocess
from pathlib import Path

BASE = Path(__file__).resolve().parent
REPO = 'https://github.com/ZHOIKA/NOVA-CLI.git'


def run(args, timeout=30):
    try:
        return subprocess.run(args, cwd=BASE, capture_output=True, text=True, timeout=timeout)
    except Exception as e:
        return None


def is_git_repo():
    return (BASE / '.git').is_dir()


def update():
    if not is_git_repo():
        return False, 'não é um clone Git'
    p=run(['git','fetch','origin'],45)
    if not p or p.returncode != 0:
        return False, (p.stderr.strip() if p else 'git fetch falhou')
    p=run(['git','status','--porcelain'])
    if p and p.stdout.strip():
        return False, 'há alterações locais; update cancelado para preservar seus arquivos'
    p=run(['git','rev-list','--count','HEAD..origin/main'])
    if not p or p.returncode != 0:
        return False, 'não foi possível verificar a versão remota'
    count=p.stdout.strip() or '0'
    if count == '0':
        return True, 'já está atualizado'
    p=run(['git','pull','--ff-only','origin','main'],60)
    if not p or p.returncode != 0:
        return False, p.stderr.strip() if p else 'git pull falhou'
    return True, f'atualizado ({count} commit(s))'


def check_remote():
    if not is_git_repo():
        return False, 'não é um clone Git'
    p=run(['git','fetch','origin'],45)
    if not p or p.returncode != 0:
        return False, 'sem acesso ao GitHub'
    p=run(['git','rev-list','--count','HEAD..origin/main'])
    if not p or p.returncode != 0:
        return False, 'versão remota indisponível'
    n=int(p.stdout.strip() or '0')
    return True, ('nova versão disponível' if n else 'atualizado')

if __name__ == '__main__':
    ok,msg=update(); print(('OK' if ok else 'ERRO')+': '+msg); raise SystemExit(0 if ok else 1)
