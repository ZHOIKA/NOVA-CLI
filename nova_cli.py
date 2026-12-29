#!/usr/bin/env python3
from __future__ import annotations
import os
import subprocess
import sys
from pathlib import Path
from updater import update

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
    return update()


def bootstrap():
    try:
        from doctor_fix import run_all
        results = run_all()
        ok = all(item[1] for item in results)
        out = '\n'.join(f"[{"+" if good else "-"}] {name}: {detail}" for name, good, detail in results)
        return ok, out
    except Exception as e:
        return False, f'bootstrap falhou: {e}'


def start():
    os.execv(sys.executable, [sys.executable, str(BASE / 'setup_and_start.py')])


def main():
    if len(sys.argv) > 1 and sys.argv[1] == 'debug-app':
        if not (BASE / "debug_app.py").is_file():
            print("[-] debug-app indisponível nesta instalação")
            return 1
        from debug_app import main as debug_app_main
        return debug_app_main(sys.argv[2:])
    print(f'NOVA CLI v{VERSION}')
    print('syncing...')
    ok, msg = git_update()
    print('[+] ' + msg if ok else '[-] ' + msg)
    if not ok:
        return 1
    if msg.startswith('atualizado ('):
        os.execv(sys.executable, [sys.executable, str(BASE / 'nova_cli.py'), *sys.argv[1:]])
    if not (BASE / 'launcher.py').exists():
        print('[-] instalação incompleta')
        return 1
    start()
    return 0

if __name__ == '__main__':
    raise SystemExit(main())
