from __future__ import annotations
import importlib.util
import os
import re
import shlex
import shutil
import subprocess
from pathlib import Path

BASE = Path(__file__).resolve().parent
HOME = Path.home()
RISH = HOME / '.nova-shizuku' / 'rish'
DEX = HOME / '.nova-shizuku' / 'rish_shizuku.dex'
SHIZUKU_SRC = Path('/sdcard/Download/Terminal shizuko')


def check_binary(name: str):
    p = shutil.which(name)
    return (p is not None, p or 'não encontrado')


def check_python_module(name: str):
    spec = importlib.util.find_spec(name)
    if not spec:
        return False, 'não instalado'
    try:
        mod = __import__(name)
        version = getattr(mod, '__version__', '')
        return True, version or str(getattr(spec, 'origin', 'instalado'))
    except Exception as e:
        return False, str(e)


def check_rish():
    if not RISH.is_file():
        return False, f'rish ausente: {RISH}'
    if not os.access(RISH, os.X_OK):
        return False, 'rish sem permissão de execução'
    if not DEX.is_file():
        return False, f'dex ausente: {DEX}'
    return True, f'{RISH} + {DEX}'


def _termux_uid():
    if os.getuid() != 0:
        return os.getuid()
    try:
        out = subprocess.check_output(['dumpsys','package','com.termux'], text=True, stderr=subprocess.DEVNULL)
        m = re.search(r'uid=(\d+)', out)
        return int(m.group(1)) if m else None
    except Exception:
        return None

def check_shizuku_service():
    try:
        rish = str(RISH)
        env = os.environ.copy()
        env['RISH_APPLICATION_ID'] = 'com.termux'
        if os.getuid() == 0:
            uid = _termux_uid()
            if uid is None:
                return False, 'UID do Termux não identificado'
            inner = f"export RISH_APPLICATION_ID=com.termux; exec {shlex.quote(rish)} -c id"
            p = subprocess.run(['su', str(uid), '-s', '/system/bin/sh', '-c', inner], capture_output=True, text=True, timeout=5, env=env)
        else:
            p = subprocess.run([rish, '-c', 'id'], capture_output=True, text=True, timeout=5, env=env)
        if p.returncode == 0:
            return True, p.stdout.strip()
        return False, p.stderr.strip() or p.stdout.strip() or 'sem resposta'
    except Exception as e:
        return False, str(e)


def all_checks():
    checks = []
    checks.append(('Python', True, shutil.which('python') or 'python'))
    ok, detail = check_python_module('frida'); checks.append(('Frida Python', ok, detail))
    ok, detail = check_binary('frida-ps'); checks.append(('Frida Tools', ok, detail))
    ok, detail = check_binary('adb'); checks.append(('ADB', ok, detail))
    ok, detail = check_binary('su'); checks.append(('Root/su', ok, detail))
    ok, detail = check_rish(); checks.append(('Shizuku/rish', ok, detail))
    if checks[-1][1]:
        ok, detail = check_shizuku_service(); checks.append(('Shizuku serviço', ok, detail))
    else:
        checks.append(('Shizuku serviço', False, 'rish não preparado'))
    return checks


def print_report():
    checks = all_checks()
    print('=' * 62)
    print('NOVA CHEAT TOOL - DIAGNÓSTICO DE DEPENDÊNCIAS')
    print('=' * 62)
    for name, ok, detail in checks:
        print(f'[{'OK' if ok else 'ERRO':>4}] {name:<18} {detail}')
    print('-' * 62)
    print(f'Pronto: {sum(1 for _,ok,_ in checks if ok)}/{len(checks)}')
    return all(ok for _, ok, _ in checks)

if __name__ == '__main__':
    raise SystemExit(0 if print_report() else 1)
