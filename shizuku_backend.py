#!/usr/bin/env python3
"""Backend Android via Shizuku, sem remover suporte a ROOT/Frida."""
from __future__ import annotations
import os, re, shlex, shutil, subprocess
from pathlib import Path

RISH = Path.home() / '.nova-shizuku' / 'rish'


def _termux_uid():
    if os.getuid() != 0:
        return os.getuid()
    try:
        out = subprocess.check_output(
            ['dumpsys', 'package', 'com.termux'],
            text=True, stderr=subprocess.DEVNULL
        )
        m = re.search(r'uid=(\d+)', out)
        return int(m.group(1)) if m else None
    except Exception:
        return None


def available():
    if not RISH.is_file() or not os.access(RISH, os.X_OK):
        return False, 'rish não encontrado'
    try:
        if os.getuid() == 0:
            uid = _termux_uid()
            if uid is None:
                return False, 'UID do Termux não identificado'
            inner = f"export RISH_APPLICATION_ID=com.termux; exec {shlex.quote(str(RISH))} -c id"
            p = subprocess.run(
                ['su', str(uid), '-s', '/system/bin/sh', '-c', inner],
                capture_output=True, text=True, timeout=8
            )
        else:
            env = os.environ.copy()
            env['RISH_APPLICATION_ID'] = 'com.termux'
            p = subprocess.run(
                [str(RISH), '-c', 'id'], env=env,
                capture_output=True, text=True, timeout=8
            )
        if p.returncode == 0 and 'uid=2000' in p.stdout:
            return True, p.stdout.strip()
        return False, p.stderr.strip() or p.stdout.strip() or 'Shizuku indisponível'
    except Exception as e:
        return False, str(e)


def exec_cmd(command: str, timeout: int = 15):
    """Executa um comando Android pelo Shizuku."""
    ok, detail = available()
    if not ok:
        raise RuntimeError(detail)
    if os.getuid() == 0:
        uid = _termux_uid()
        if uid is None:
            raise RuntimeError('UID do Termux não identificado')
        inner = (
            'export RISH_APPLICATION_ID=com.termux; '
            f'exec {shlex.quote(str(RISH))} -c {shlex.quote(command)}'
        )
        p = subprocess.run(
            ['su', str(uid), '-s', '/system/bin/sh', '-c', inner],
            capture_output=True, text=True, timeout=timeout
        )
    else:
        env = os.environ.copy()
        env['RISH_APPLICATION_ID'] = 'com.termux'
        p = subprocess.run(
            [str(RISH), '-c', command], env=env,
            capture_output=True, text=True, timeout=timeout
        )
    if p.returncode != 0:
        raise RuntimeError(p.stderr.strip() or p.stdout.strip() or 'Comando Shizuku falhou')
    return p.stdout


def pidof(package: str) -> int | None:
    out = exec_cmd(f'pidof {shlex.quote(package)}').strip()
    return int(out.split()[0]) if out else None


def package_info(package: str) -> str:
    return exec_cmd(f'dumpsys package {shlex.quote(package)}')


def activity_info() -> str:
    return exec_cmd('dumpsys activity activities')


def start_package(component: str) -> str:
    return exec_cmd(f'am start -n {shlex.quote(component)}')


def stop_package(package: str) -> str:
    return exec_cmd(f'am force-stop {shlex.quote(package)}')


def list_packages(filter_text: str = '') -> list[str]:
    out = exec_cmd('pm list packages').splitlines()
    pkgs = [x.removeprefix('package:') for x in out if x.startswith('package:')]
    return [p for p in pkgs if filter_text.lower() in p.lower()] if filter_text else pkgs


if __name__ == '__main__':
    ok, detail = available()
    print(('OK' if ok else 'ERRO') + ':', detail)
    if ok:
        print('PID do Dragon Crystal:', pidof('com.CrystalDev.DragonCrystalArena'))
