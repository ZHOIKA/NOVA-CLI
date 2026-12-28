#!/usr/bin/env python3
from __future__ import annotations
import os
import shutil
import subprocess
import sys
from pathlib import Path


def run(cmd, timeout=180):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    except Exception as e:
        return None


def has(name: str) -> bool:
    return shutil.which(name) is not None


def pkg_install(packages: list[tuple[str,str]]):
    missing = [pkg for pkg, binary in packages if not has(binary)]
    if not missing:
        return True, 'pacotes base já instalados'
    if not has('pkg'):
        return False, 'pkg não encontrado'
    r = run(['pkg', 'install', '-y', *missing], 300)
    if not r or r.returncode != 0:
        return False, (r.stderr.strip() if r else 'falha no pkg')
    return True, 'instalado: ' + ', '.join(missing)


def ensure_python():
    try:
        import frida  # noqa: F401
        frida_ok = True
    except Exception:
        frida_ok = False
    tools_ok = has('frida-ps')
    if frida_ok and tools_ok:
        return True, 'Frida pronto'
    # Frida é útil para os módulos de instrumentação, mas não impede o modo
    # Shizuku de funcionar quando o pip/arquitetura do aparelho não suporta.
    r = run([sys.executable, '-m', 'pip', 'install', '--disable-pip-version-check', '-U', 'frida', 'frida-tools'], 300)
    if r and r.returncode == 0:
        return True, 'Frida instalado'
    return False, 'Frida não disponível neste aparelho'


def ensure_all():
    results = []
    # Ferramentas úteis para o fluxo completo no Termux.
    ok, msg = pkg_install([('git','git')])
    results.append(('Git', ok, msg))
    # android-tools fornece adb no Termux. É opcional para o backend Shizuku.
    ok, msg = pkg_install([('android-tools','adb')])
    results.append(('ADB', ok, msg))
    ok, msg = ensure_python()
    results.append(('Frida', ok, msg))
    try:
        from frida_setup import download_server, server_status
        ok, msg = download_server()
        results.append(('Frida srv', ok, msg))
        ok2, msg2 = server_status()
        results.append(('Frida srv', ok2, msg2))
    except Exception as e:
        results.append(('Frida srv', False, f'erro: {e}'))
    return results


def print_report():
    results = ensure_all()
    for name, ok, msg in results:
        mark = '+' if ok else '!'
        print(f'  [{mark}] {name:<12} {msg}')
    # Git + Python são essenciais. ADB e Frida podem faltar se Shizuku existir.
    try:
        from shizuku_backend import available
        shizuku_ok = available()[0]
    except Exception:
        shizuku_ok = False
    essential_ok = has('python') and has('git')
    return essential_ok

if __name__ == '__main__':
    raise SystemExit(0 if print_report() else 1)
