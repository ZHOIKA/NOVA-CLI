#!/usr/bin/env python3
from __future__ import annotations
import os
import shutil
import subprocess
from pathlib import Path

BASE = Path(__file__).resolve().parent
HOME = Path.home()
RISH_DIR = HOME / '.nova-shizuku'
RISH = RISH_DIR / 'rish'
DEX = RISH_DIR / 'rish_shizuku.dex'
BUNDLED_RISH = BASE / 'runtime' / 'shizuku' / 'rish'
BUNDLED_DEX = BASE / 'runtime' / 'shizuku' / 'rish_shizuku.dex'
DOWNLOAD_SHIZUKU = Path('/sdcard/Download/Terminal shizuko')


def cmd_ok(args, timeout=20):
    try:
        p = subprocess.run(args, capture_output=True, text=True, timeout=timeout)
        return p.returncode == 0, (p.stdout or p.stderr).strip()
    except Exception as e:
        return False, str(e)


def install_python_deps():
    from frida_install import ensure_frida
    return ensure_frida()


def install_rish_files():
    src_rish = BUNDLED_RISH if BUNDLED_RISH.is_file() else DOWNLOAD_SHIZUKU / 'rish'
    src_dex = BUNDLED_DEX if BUNDLED_DEX.is_file() else DOWNLOAD_SHIZUKU / 'rish_shizuku.dex'
    if not src_rish.is_file() or not src_dex.is_file():
        return False, 'arquivos rish/rish_shizuku.dex não encontrados em Download/Terminal shizuko'
    RISH_DIR.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src_rish, RISH)
    shutil.copy2(src_dex, DEX)
    os.chmod(RISH, 0o700)
    os.chmod(DEX, 0o400)
    return True, str(RISH)


def prepare():
    results = []
    results.append(('Python/Frida', *install_python_deps()))
    if not RISH.is_file() or not DEX.is_file():
        results.append(('Shizuku/rish', *install_rish_files()))
    else:
        results.append(('Shizuku/rish', True, str(RISH)))
    return results


if __name__ == '__main__':
    for name, ok, detail in prepare():
        print(f'[{"OK" if ok else "ERRO"}] {name}: {detail}')
