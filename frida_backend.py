#!/usr/bin/env python3
from __future__ import annotations
import os, shlex, shutil, socket, subprocess, time
from pathlib import Path
from frida_setup import SERVER as DOWNLOADED_SERVER

FRIDA_SERVER_CANDIDATES = [
    DOWNLOADED_SERVER,
    Path('/data/local/tmp/frida-server'),
    Path.home() / 'MCP' / 'frida' / 'frida-server',
    Path('/sdcard/Download/frida-server'),
]
FRIDA_HOST = '127.0.0.1'
FRIDA_PORT = 27042


def _which_server():
    for p in FRIDA_SERVER_CANDIDATES:
        if p.is_file():
            return p
    return None


def _backend_runner(command: str):
    from backend import backend, termux_uid, rish_path
    b = backend()
    if b == 'ROOT':
        return subprocess.run(['su', '-c', command], capture_output=True, text=True, timeout=15)
    if b == 'SHIZUKU':
        rish = str(rish_path())
        uid = termux_uid()
        if uid is None:
            raise RuntimeError('UID do Termux não identificado')
        inner = f"export RISH_APPLICATION_ID=com.termux; exec {shlex.quote(rish)} -c {shlex.quote(command)}"
        return subprocess.run(['su', str(uid), '-s', '/system/bin/sh', '-c', inner], capture_output=True, text=True, timeout=15)
    return subprocess.run(command, shell=True, capture_output=True, text=True, timeout=15)


def server_running():
    for proc in ('frida-server',):
        try:
            p = subprocess.run(['ps', '-A'], capture_output=True, text=True, timeout=5)
            if proc in p.stdout:
                return True
        except Exception:
            pass
    # Também testa a porta Frida.
    try:
        with socket.create_connection((FRIDA_HOST, FRIDA_PORT), timeout=1):
            return True
    except OSError:
        return False


def server_start_command(server: Path):
    # O linker do Android não deve buscar bibliotecas no prefixo do Termux.
    # A limpeza ocorre dentro do shell de su/rish, imediatamente antes do exec.
    system_env = '/system/bin/env' if Path('/system/bin/env').is_file() else '/usr/bin/env'
    clean_env = ' '.join(f'-u {name}' for name in (
        'LD_LIBRARY_PATH', 'LD_PRELOAD', 'LD_AUDIT', 'LD_CONFIG_FILE',
    ))
    quoted = shlex.quote(str(server))
    return f'chmod 755 {quoted} || exit 1; {system_env} {clean_env} {quoted} >/dev/null 2>&1 &'


def ensure_server():
    if server_running():
        return True, 'frida-server já está ativo'
    server = _which_server()
    if not server:
        return False, 'frida-server não encontrado'
    cmd = server_start_command(server)
    p = _backend_runner(cmd)
    if p.returncode != 0:
        return False, p.stderr.strip() or 'falha ao iniciar frida-server'
    for _ in range(10):
        if server_running():
            return True, f'frida-server ativo em {FRIDA_HOST}:{FRIDA_PORT}'
        time.sleep(0.5)
    return False, 'frida-server não respondeu na porta 27042'


def client_check():
    try:
        import frida
        d = frida.get_device_manager().add_remote_device(f'{FRIDA_HOST}:{FRIDA_PORT}')
        processes = d.enumerate_processes()
        return True, f'cliente OK; {len(processes)} processos visíveis'
    except Exception as e:
        return False, str(e)

if __name__ == '__main__':
    ok, msg = ensure_server(); print(('OK' if ok else 'ERRO') + ':', msg)
    if ok:
        ok2, msg2 = client_check(); print(('OK' if ok2 else 'ERRO') + ':', msg2)
        raise SystemExit(0 if ok2 else 1)
    raise SystemExit(1)
