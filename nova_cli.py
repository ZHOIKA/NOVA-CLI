#!/usr/bin/env python3
from __future__ import annotations
import os
import subprocess
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent
from version import VERSION


def run(cmd, timeout=120):
    try:
        return subprocess.run(cmd, cwd=BASE, capture_output=True, text=True, timeout=timeout)
    except Exception as e:
        return None


def git_repo():
    return (BASE / '.git').is_dir()


def git_update():
    if not git_repo():
        return True, 'local copy'
    p = run(['git', 'fetch', '--quiet', 'origin'], 60)
    if not p or p.returncode != 0:
        return True, 'offline, mantendo versão local'
    p = run(['git', 'status', '--porcelain'])
    if p and p.stdout.strip():
        return False, 'alterações locais detectadas; atualização automática cancelada'
    p = run(['git', 'rev-list', '--count', 'HEAD..origin/main'])
    if p and p.returncode == 0 and int(p.stdout.strip() or '0') > 0:
        p = run(['git', 'pull', '--ff-only', 'origin', 'main'], 90)
        if not p or p.returncode != 0:
            return False, 'falha ao atualizar pelo Git'
        return True, 'atualizado'
    return True, 'já atualizado'


def bootstrap():
    p = run([sys.executable, str(BASE / 'doctor_fix.py')], 180)
    return bool(p and p.returncode == 0), (p.stdout if p else 'bootstrap falhou')


def start():
    os.execv(sys.executable, [sys.executable, str(BASE / 'setup_and_start.py')])


def main():
    print(f'NOVA CLI v{VERSION}')
    print('syncing...')
    ok, msg = git_update()
    print('[+] ' + msg if ok else '[-] ' + msg)
    if not ok:
        return 1
    if not (BASE / 'launcher.py').exists():
        print('[-] instalação incompleta')
        return 1
    print('checking runtime...')
    ok, out = bootstrap()
    print('[+] runtime ready' if ok else '[-] runtime check failed')
    if not ok:
        print(out.strip())
        return 1
    start()
    return 0

if __name__ == '__main__':
    raise SystemExit(main())
