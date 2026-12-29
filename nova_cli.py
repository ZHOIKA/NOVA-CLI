#!/usr/bin/env python3
from __future__ import annotations
import os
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
        from backend import root_available
        root = root_available()
        ok = all(good for name, good, _ in results
                 if name == 'Python/Frida' or name.startswith('Frida srv') or
                 (name == 'Shizuku' and not root))
        out = '\n'.join(f"[{"+" if good else "-"}] {name}: {detail}" for name, good, detail in results)
        return ok, out
    except Exception as e:
        return False, f'bootstrap falhou: {e}'


def start():
    os.execv(sys.executable, [sys.executable, str(BASE / 'setup_and_start.py')])


def main():
    if len(sys.argv) > 1 and sys.argv[1] == 'doctor':
        from doctor import main as doctor_main
        return doctor_main()
    if len(sys.argv) > 1 and sys.argv[1] == 'debug-app':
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
    print('checking runtime...')
    ok, out = bootstrap()
    print('[+] dependências verificadas; API Frida requer doctor' if ok else '[-] dependências falharam')
    if not ok:
        print(out.strip())
        return 1
    # Diagnóstico automático somente leitura. Nenhum processo é anexado aqui.
    try:
        from shizuku_backend import available
        ready, detail = available()
        print(('[+] ' if ready else '[!] ') + f'Shizuku: {detail}')
        import frida
        device = frida.get_usb_device(timeout=3)
        access = device.query_system_parameters().get('access')
        print(f'[+] Frida via ADB: {access}' if access == 'jailed' else
              f'[!] Frida via ADB: {access}; dispositivo depurável não confirmado')
    except Exception as exc:
        print(f'[!] Diagnóstico ADB: {type(exc).__name__}: {exc}')
    start()
    return 0

if __name__ == '__main__':
    raise SystemExit(main())
