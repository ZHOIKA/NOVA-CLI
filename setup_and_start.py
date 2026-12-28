#!/usr/bin/env python3
from __future__ import annotations
import os, shutil, subprocess, sys, time
from pathlib import Path
from ui import startup_banner
from version import VERSION
from updater import check_remote, update
from dependencies import ensure_all

BASE = Path(__file__).resolve().parent
HOME = Path.home()
RUNTIME = BASE / 'runtime' / 'shizuku'
TARGET = HOME / '.nova-shizuku'
RISH = TARGET / 'rish'
DEX = TARGET / 'rish_shizuku.dex'


def run(cmd, timeout=30):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    except Exception as e:
        return None


def ok(label, detail=''):
    print(f'  ✓ {label:<23} {detail}')


def warn(label, detail=''):
    print(f'  ! {label:<23} {detail}')


def prepare_shizuku_files():
    src_rish = RUNTIME / 'rish'
    src_dex = RUNTIME / 'rish_shizuku.dex'
    if not src_rish.exists() or not src_dex.exists():
        return False, 'arquivos internos ausentes'
    TARGET.mkdir(parents=True, exist_ok=True)
    # Corrige restos de uma instalação anterior executada como root.
    uid = termux_uid()
    if os.getuid() == 0 and uid:
        run(['chown', '-R', f'{uid}:{uid}', str(TARGET)])
    try:
        if RISH.exists(): RISH.unlink()
        if DEX.exists(): DEX.unlink()
    except PermissionError:
        if os.getuid() == 0 and uid:
            run(['chown', '-R', f'{uid}:{uid}', str(TARGET)])
            if RISH.exists(): RISH.unlink()
            if DEX.exists(): DEX.unlink()
        else:
            return False, 'sem permissão para atualizar ~/.nova-shizuku'
    shutil.copy2(src_rish, RISH)
    shutil.copy2(src_dex, DEX)
    try:
        os.chmod(RISH, 0o700)
        os.chmod(DEX, 0o400)
    except PermissionError:
        pass
    if os.getuid() == 0 and uid:
        run(['chown', f'{uid}:{uid}', str(RISH), str(DEX)])
        os.chmod(RISH, 0o700)
        os.chmod(DEX, 0o400)
    return True, str(RISH)


def termux_uid():
    if os.getuid() != 0:
        return os.getuid()
    p = run(['dumpsys', 'package', 'com.termux'])
    if not p:
        return None
    import re
    m = re.search(r'uid=(\d+)', p.stdout)
    return int(m.group(1)) if m else None


def root_test():
    p = run(['su', '-c', 'id'], 5)
    return bool(p and p.returncode == 0 and 'uid=0' in p.stdout)


def shizuku_test():
    if not RISH.exists():
        return False, 'rish não preparado'
    uid = termux_uid()
    if os.getuid() == 0 and uid:
        inner = f"export RISH_APPLICATION_ID=com.termux; exec {RISH} -c id"
        p = run(['su', str(uid), '-s', '/system/bin/sh', '-c', inner], 8)
    else:
        env = os.environ.copy(); env['RISH_APPLICATION_ID'] = 'com.termux'
        try:
            p = subprocess.run([str(RISH), '-c', 'id'], env=env, capture_output=True, text=True, timeout=8)
        except Exception:
            return False, 'falha ao executar rish'
    if p and p.returncode == 0 and 'uid=2000' in p.stdout:
        return True, 'Shizuku ativo'
    msg = ((p.stderr if p else '') or (p.stdout if p else '')).strip().splitlines()
    return False, msg[-1] if msg else 'Shizuku não respondeu'


def python_deps():
    try:
        import frida  # noqa: F401
        frida_ok = True
    except Exception:
        frida_ok = False
    tools_ok = shutil.which('frida-ps') is not None
    if frida_ok and tools_ok:
        return True, 'Frida pronto'
    print('  → Instalando componentes Python...')
    p = run([sys.executable, '-m', 'pip', 'install', '-U', 'frida', 'frida-tools'], 180)
    if not p or p.returncode != 0:
        return False, 'não foi possível instalar Frida'
    return True, 'Frida instalado'



def prepare_dependencies():
    print('')
    print('DEPENDENCIES')
    print('-' * 62)
    for name, ok, msg in ensure_all():
        mark='✓' if ok else '!'
        print(f'  {mark} {name:<12} {msg}')
    print('-' * 62)

def diagnose():
    print('\n' + '=' * 62)
    print('                 NOVA CHEAT TOOL')
    print('                 preparação automática')
    print('=' * 62)
    ok('Python', sys.executable)
    if shutil.which('adb'): ok('ADB', shutil.which('adb'))
    else: warn('ADB', 'não encontrado')
    dep_ok, dep_msg = python_deps()
    (ok if dep_ok else warn)('Frida', dep_msg)
    bundle_ok, bundle_msg = prepare_shizuku_files()
    (ok if bundle_ok else warn)('Shizuku arquivos', bundle_msg)
    root = root_test()
    (ok if root else warn)('ROOT', 'disponível' if root else 'não disponível')
    shk, msg = shizuku_test()
    (ok if shk else warn)('Shizuku', msg)
    if root:
        backend = 'ROOT'
    elif shk:
        backend = 'SHIZUKU'
    else:
        backend = 'NORMAL'
    print('-' * 62)
    print(f'Backend escolhido automaticamente: {backend}')
    print('=' * 62 + '\n')
    core_ok = bundle_ok and (root or shk or backend == 'NORMAL')
    return core_ok, backend


def main():
    startup_banner()
    print(f'NOVA v{VERSION}')
    try:
        remote_ok, remote_msg = check_remote()
        if remote_ok and remote_msg == 'nova versão disponível':
            print('Nova versão disponível. Atualizando...')
            ok,msg = update()
            print('[+] '+msg if ok else '[-] '+msg)
            if ok:
                os.execv(sys.executable,[sys.executable,str(BASE/'setup_and_start.py')])
    except Exception:
        pass
    try:
        import install_cli
        install_cli.main()
    except Exception:
        pass
    prepare_dependencies()
    dep_ok, _ = diagnose()
    if not dep_ok:
        print('Ambiente sem backend utilizável. O launcher não será iniciado.')
        input('Enter...')
        return 1
    time.sleep(0.8)
    os.execv(sys.executable, [sys.executable, str(BASE / 'launcher.py')])

if __name__ == '__main__':
    raise SystemExit(main())
