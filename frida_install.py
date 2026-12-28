#!/usr/bin/env python3
"""Use the Android Frida build already installed or built in ~/frida."""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

FRIDA_VERSION = '17.32.3'
TOOLS_VERSION = '14.13.2'
SOURCE_COMMIT = '5c540842482b92f689891b539f21b79fbd3623e6'
SOURCE = Path.home() / 'frida' / 'frida-python'
DEVKIT = Path.home() / 'frida' / 'devkit'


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


def ensure_frida():
    current = _working_version()
    if current != FRIDA_VERSION:
        if not (SOURCE / 'setup.py').is_file() or not (DEVKIT / 'libfrida-core.a').is_file():
            return False, f'Frida {FRIDA_VERSION} ausente; prepare ~/frida/frida-python e ~/frida/devkit'
        checkout = _run(['git', '-C', str(SOURCE), 'rev-parse', 'HEAD'], timeout=10)
        if not checkout or checkout.returncode != 0 or checkout.stdout.strip() != SOURCE_COMMIT:
            return False, 'checkout ~/frida/frida-python diferente do commit esperado'
        env = os.environ.copy()
        env['FRIDA_VERSION'] = FRIDA_VERSION
        env['FRIDA_CORE_DEVKIT'] = str(DEVKIT)
        result = _run([sys.executable, '-m', 'pip', 'install', '--no-build-isolation', str(SOURCE)],
                      timeout=900, env=env)
        if not result or result.returncode != 0 or _working_version() != FRIDA_VERSION:
            return False, 'falha ao compilar Frida do diretório ~/frida (verifique setuptools, clang e glib)'

    if _tools_version() != TOOLS_VERSION or not shutil.which('frida-ps'):
        # Install the tools' Python dependencies separately. --no-deps guarantees
        # that pip will never replace the locally built Android Frida with a PyPI wheel.
        requirements = ['colorama>=0.2.7,<1', 'prompt-toolkit>=2,<4',
                        'pygments>=2.0.2,<3', 'websockets>=13,<14']
        deps = _run([sys.executable, '-m', 'pip', 'install', *requirements], timeout=300)
        if not deps or deps.returncode != 0:
            return False, 'falha ao instalar dependências do frida-tools'
        tools = _run([sys.executable, '-m', 'pip', 'install', '--no-deps',
                      f'frida-tools=={TOOLS_VERSION}'], timeout=300)
        if not tools or tools.returncode != 0 or not shutil.which('frida-ps'):
            return False, 'falha ao instalar frida-tools'
    return True, f'Frida {FRIDA_VERSION} local e frida-tools {TOOLS_VERSION} prontos'
