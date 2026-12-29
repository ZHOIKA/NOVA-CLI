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


def android_arch():
    m = platform.machine().lower()
    mapping = {
        'aarch64': 'arm64', 'arm64': 'arm64',
        'armv7l': 'arm', 'armv8l': 'arm', 'arm': 'arm',
        'x86_64': 'x86_64', 'amd64': 'x86_64',
        'i686': 'x86', 'i386': 'x86', 'x86': 'x86',
    }
    return mapping.get(m)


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


def installed_server_version():
    if not SERVER.is_file():
        return None
    # Mesmo a consulta --version não deve herdar caminhos do linker do Termux.
    env = os.environ.copy()
    for name in ('LD_LIBRARY_PATH', 'LD_PRELOAD', 'LD_AUDIT', 'LD_CONFIG_FILE'):
        env.pop(name, None)
    try:
        result = subprocess.run([str(SERVER), '--version'], capture_output=True,
                                text=True, timeout=5, env=env)
        return result.stdout.strip() if result.returncode == 0 else None
    except (OSError, subprocess.TimeoutExpired):
        return None


def download_server():
    version = local_version()
    if not version:
        return False, 'Frida Python não está instalado'
    arch = android_arch()
    if not arch:
        return False, f'arquitetura Android não suportada: {platform.machine()}'
    if installed_server_version() == version:
        return True, f'frida-server {version} / {arch} já instalado'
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
        if expected and expected.startswith('sha256:'):
            expected = expected.split(':',1)[1]
            if digest.lower() != expected.lower():
                return False, 'checksum SHA-256 inválido'
        raw = tmp_path.read_bytes()
        data = lzma.decompress(raw)
        fd, staged_name = tempfile.mkstemp(prefix='frida-server-', dir=str(RUNTIME))
        staged = Path(staged_name)
        try:
            with os.fdopen(fd, 'wb') as dst:
                dst.write(data)
            os.chmod(staged, 0o755)
            # Substituir o caminho preserva o executável que já está em uso.
            os.replace(staged, SERVER)
        finally:
            if staged.exists():
                staged.unlink()
        return True, f'frida-server {version} / {arch} instalado'
    except Exception as e:
        return False, str(e)
    finally:
        try: tmp_path.unlink()
        except OSError: pass


def server_status():
    if not SERVER.is_file():
        return False, 'frida-server ainda não instalado'
    try:
        p = subprocess.run(['ps','-A'],capture_output=True,text=True,timeout=5)
        if 'frida-server' in p.stdout:
            return True, 'frida-server ativo'
    except Exception: pass
    return True, 'frida-server presente (não iniciado)'

if __name__ == '__main__':
    ok,msg=download_server(); print(('[+]' if ok else '[-]')+' '+msg)
    ok2,msg2=server_status(); print(('[+]' if ok2 else '[!]')+' '+msg2)
    raise SystemExit(0 if ok else 1)
