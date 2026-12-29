#!/usr/bin/env python3
from __future__ import annotations
import hashlib
import json
import lzma
import os
import platform
import shutil
import stat
import subprocess
import tempfile
import urllib.request
from pathlib import Path
from frida_backend import android_arch, server_path, server_processes

BASE = Path(__file__).resolve().parent
RUNTIME = BASE / 'runtime' / 'frida'
SERVER = RUNTIME / 'frida-server'
API = 'https://api.github.com/repos/frida/frida/releases?per_page=20'


def local_version():
    try:
        import frida
        return frida.__version__
    except Exception:
        return None


def fetch_json(url):
    req = urllib.request.Request(url, headers={'Accept': 'application/vnd.github+json', 'User-Agent': 'NOVA-CLI'})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read().decode())


def sha256(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def download_server():
    version = local_version()
    if not version:
        return False, 'Frida Python não está instalado'
    arch = android_arch()
    if not arch:
        return False, f'arquitetura Android não suportada: {platform.machine()}'
    asset_name = f'frida-server-{version}-android-{arch}.xz'
    try:
        releases = fetch_json(API)
    except Exception as e:
        return False, f'falha ao consultar releases oficiais: {e}'
    release = next((r for r in releases if r.get('tag_name') == version or r.get('name') == version), None)
    if not release:
        return False, f'release oficial {version} não encontrado'
    asset = next((a for a in release.get('assets', []) if a.get('name') == asset_name), None)
    if not asset:
        return False, f'asset não encontrado: {asset_name}'
    RUNTIME.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix='frida-', suffix='.xz', dir=str(RUNTIME))
    os.close(fd)
    tmp_path = Path(tmp)
    try:
        req = urllib.request.Request(asset['browser_download_url'], headers={'User-Agent': 'NOVA-CLI'})
        with urllib.request.urlopen(req, timeout=60) as src, tmp_path.open('wb') as dst:
            shutil.copyfileobj(src, dst)
        digest = sha256(tmp_path)
        expected = asset.get('digest', '')
        if not expected.startswith('sha256:'):
            return False, 'release sem SHA-256 verificável; instalação interrompida'
        expected = expected.split(':', 1)[1]
        if digest.lower() != expected.lower():
            return False, 'checksum SHA-256 inválido'
        raw = tmp_path.read_bytes()
        data = lzma.decompress(raw)
        if elf_arch_bytes(data) != arch:
            return False, 'arquitetura ELF do asset diferente da arquitetura detectada'
        fd, staged = tempfile.mkstemp(prefix='.frida-server-', dir=str(RUNTIME))
        try:
            with os.fdopen(fd, 'wb') as stream:
                stream.write(data)
            os.chmod(staged, 0o755)
            os.replace(staged, SERVER)
        finally:
            if os.path.exists(staged):
                os.unlink(staged)
        return True, f'frida-server {version} / {arch} instalado'
    except Exception as e:
        return False, str(e)
    finally:
        try: tmp_path.unlink()
        except OSError: pass


def server_status():
    path = server_path()
    if not path:
        return False, 'frida-server ainda não instalado'
    pids = server_processes()
    if pids:
        return True, f'frida-server detectado: PIDs {pids}; API não testada'
    return False, f'frida-server instalado em {path}, processo não detectado'


def elf_arch_bytes(data):
    import struct
    if len(data) < 20 or data[:4] != b'\x7fELF':
        return None
    endian = {1: '<', 2: '>'}.get(data[5])
    if not endian:
        return None
    return {(1, 40): 'arm', (2, 183): 'arm64', (1, 3): 'x86',
            (2, 62): 'x86_64'}.get((data[4], struct.unpack(endian + 'H', data[18:20])[0]))

if __name__ == '__main__':
    ok,msg=download_server(); print(('[+]' if ok else '[-]')+' '+msg)
    ok2,msg2=server_status(); print(('[+]' if ok2 else '[!]')+' '+msg2)
    raise SystemExit(0 if ok else 1)
