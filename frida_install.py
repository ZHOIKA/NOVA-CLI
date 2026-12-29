#!/usr/bin/env python3
"""Install the pinned Frida Android build from an official devkit and local source."""
from __future__ import annotations

import hashlib
import importlib.util
import os
import platform
import shutil
import subprocess
import sys
import tarfile
import tempfile
import urllib.error
import urllib.request
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

FRIDA_VERSION = '17.32.3'
TOOLS_VERSION = '14.13.2'
SOURCE_COMMIT = '5c540842482b92f689891b539f21b79fbd3623e6'
SOURCE_URL = 'https://github.com/AbhiTheModder/frida-python.git'
DEVKIT_URL = ('https://github.com/frida/frida/releases/download/17.32.3/'
              'frida-core-devkit-17.32.3-android-arm64.tar.xz')
DEVKIT_SHA256 = '5859e941c3530822b8df69906e812bad34be7cafe2652350f7ce399532db4bb6'
ROOT = Path.home() / 'frida'
SOURCE = ROOT / 'frida-python'
DEVKIT = ROOT / 'devkit'
ARCHIVE = ROOT / 'frida-core-devkit.tar.xz'


def _run(args, *, timeout=300, env=None):
    try:
        return subprocess.run(args, capture_output=True, text=True, timeout=timeout, env=env)
    except (OSError, subprocess.TimeoutExpired):
        return None


def _working_version():
    result = _run([sys.executable, '-c', 'import frida; print(frida.__version__)'], timeout=15)
    return result.stdout.strip() if result and result.returncode == 0 else None


def _tools_version():
    try:
        return version('frida-tools')
    except PackageNotFoundError:
        return None


def _sha256(path):
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(chunk)
    return digest.hexdigest()


def _prepare_build_tools():
    required = {'git': 'git', 'clang': 'clang', 'make': 'make', 'pkg-config': 'pkg-config'}
    missing = [package for package, binary in required.items() if not shutil.which(binary)]
    gir = Path(sys.prefix) / 'share' / 'gir-1.0'
    if not all((gir / name).is_file() for name in
               ('GLib-2.0.gir', 'GObject-2.0.gir', 'Gio-2.0.gir')):
        missing.append('glib')
    if importlib.util.find_spec('pip') is None:
        missing.append('python-pip')
    if missing:
        if not shutil.which('pkg'):
            return False, 'Termux pkg não encontrado para instalar: ' + ', '.join(missing)
        result = _run(['pkg', 'install', '-y', *missing], timeout=600)
        if not result or result.returncode != 0:
            return False, 'falha ao instalar dependências de compilação: ' + ', '.join(missing)
    try:
        version('setuptools')
        version('wheel')
    except PackageNotFoundError:
        result = _run([sys.executable, '-m', 'pip', 'install', 'setuptools', 'wheel'], timeout=300)
        if not result or result.returncode != 0:
            return False, 'falha ao instalar setuptools/wheel'
    return True, 'compiladores prontos'


def _prepare_source():
    if SOURCE.exists():
        if not (SOURCE / 'setup.py').is_file():
            return False, 'pasta ~/frida/frida-python existe sem setup.py'
    else:
        ROOT.mkdir(parents=True, exist_ok=True)
        temporary = Path(tempfile.mkdtemp(prefix='.frida-python-', dir=ROOT))
        try:
            result = _run(['git', 'clone', '--quiet', SOURCE_URL, str(temporary)], timeout=300)
            if not result or result.returncode != 0:
                return False, 'falha ao clonar frida-python'
            result = _run(['git', '-C', str(temporary), 'checkout', '--quiet', SOURCE_COMMIT], timeout=60)
            if not result or result.returncode != 0:
                return False, 'commit fixado de frida-python não encontrado'
            temporary.rename(SOURCE)
        finally:
            if temporary.exists():
                shutil.rmtree(temporary)
    checkout = _run(['git', '-C', str(SOURCE), 'rev-parse', 'HEAD'], timeout=10)
    if not checkout or checkout.returncode != 0 or checkout.stdout.strip() != SOURCE_COMMIT:
        return False, 'checkout ~/frida/frida-python diferente do commit esperado'
    return True, 'fonte fixada pronta'


def _prepare_devkit():
    if (DEVKIT / 'libfrida-core.a').is_file() and (DEVKIT / 'frida-core.gir').is_file():
        return True, 'devkit local pronto'
    ROOT.mkdir(parents=True, exist_ok=True)
    if not ARCHIVE.is_file() or _sha256(ARCHIVE) != DEVKIT_SHA256:
        fd, temporary_name = tempfile.mkstemp(prefix='.frida-devkit-', suffix='.xz', dir=ROOT)
        temporary = Path(temporary_name)
        try:
            with os.fdopen(fd, 'wb') as dst:
                request = urllib.request.Request(DEVKIT_URL, headers={'User-Agent': 'NOVA-CLI'})
                with urllib.request.urlopen(request, timeout=60) as src:
                    shutil.copyfileobj(src, dst)
            if _sha256(temporary) != DEVKIT_SHA256:
                return False, 'SHA-256 do devkit oficial não confere'
            os.replace(temporary, ARCHIVE)
        except (OSError, urllib.error.URLError) as exc:
            return False, f'falha ao baixar devkit oficial: {type(exc).__name__}'
        finally:
            if temporary.exists():
                temporary.unlink()
    DEVKIT.mkdir(parents=True, exist_ok=True)
    try:
        with tarfile.open(ARCHIVE, 'r:xz') as archive:
            archive.extractall(DEVKIT, filter='data')
    except (OSError, tarfile.TarError, ValueError):
        return False, 'falha ao extrair devkit oficial'
    if not (DEVKIT / 'libfrida-core.a').is_file() or not (DEVKIT / 'frida-core.gir').is_file():
        return False, 'devkit oficial incompleto'
    return True, 'devkit oficial verificado'


def ensure_frida():
    if _working_version() != FRIDA_VERSION:
        if platform.machine().lower() != 'aarch64':
            return False, 'build automático disponível apenas para Android arm64'
        ok, message = _prepare_build_tools()
        if not ok:
            return ok, message
        ok, message = _prepare_source()
        if not ok:
            return ok, message
        ok, message = _prepare_devkit()
        if not ok:
            return ok, message
        env = os.environ.copy()
        env['FRIDA_VERSION'] = FRIDA_VERSION
        env['FRIDA_CORE_DEVKIT'] = str(DEVKIT)
        result = _run([sys.executable, '-m', 'pip', 'install', '--no-build-isolation', str(SOURCE)],
                      timeout=1200, env=env)
        if not result or result.returncode != 0 or _working_version() != FRIDA_VERSION:
            return False, 'falha ao compilar Frida local (verifique espaço livre e dependências)'

    if _tools_version() != TOOLS_VERSION or not shutil.which('frida-ps'):
        requirements = ['colorama>=0.2.7,<1', 'prompt-toolkit>=2,<4',
                        'pygments>=2.0.2,<3', 'websockets>=13,<14']
        deps = _run([sys.executable, '-m', 'pip', 'install', *requirements], timeout=300)
        if not deps or deps.returncode != 0:
            return False, 'falha ao instalar dependências do frida-tools'
        tools = _run([sys.executable, '-m', 'pip', 'install', '--no-deps',
                      f'frida-tools=={TOOLS_VERSION}'], timeout=300)
        if not tools or tools.returncode != 0 or not shutil.which('frida-ps'):
            return False, 'falha ao instalar frida-tools'
    return True, (f'Frida Python {FRIDA_VERSION} e frida-tools {TOOLS_VERSION} instalados; '
                  'API remota não testada (execute doctor)')
