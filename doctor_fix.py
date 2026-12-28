#!/usr/bin/env python3
from __future__ import annotations
import os, shutil, subprocess, sys
from pathlib import Path

BASE=Path(__file__).resolve().parent
HOME=Path.home()
TARGET=HOME/'.nova-shizuku'
RUNTIME=BASE/'runtime'/'shizuku'


def run(cmd,timeout=30):
    try:
        return subprocess.run(cmd,capture_output=True,text=True,timeout=timeout)
    except Exception:
        return None


def termux_uid():
    if os.getuid()!=0: return os.getuid()
    p=run(['dumpsys','package','com.termux'],5)
    if not p: return None
    import re
    m=re.search(r'uid=(\d+)',p.stdout)
    return int(m.group(1)) if m else None


def fix_shizuku_files():
    src_rish=RUNTIME/'rish'; src_dex=RUNTIME/'rish_shizuku.dex'
    if not src_rish.is_file() or not src_dex.is_file(): return False,'bundle Shizuku ausente'
    TARGET.mkdir(parents=True,exist_ok=True)
    uid=termux_uid()
    if os.getuid()==0 and uid:
        run(['chown','-R',f'{uid}:{uid}',str(TARGET)])
    for dst,src in ((TARGET/'rish',src_rish),(TARGET/'rish_shizuku.dex',src_dex)):
        try:
            if dst.exists(): dst.unlink()
            shutil.copy2(src,dst)
        except PermissionError:
            if os.getuid()==0 and uid:
                run(['chown','-R',f'{uid}:{uid}',str(TARGET)])
                if dst.exists(): dst.unlink()
                shutil.copy2(src,dst)
            else: return False,f'permissão negada: {dst.name}'
    try:
        os.chmod(TARGET/'rish',0o700); os.chmod(TARGET/'rish_shizuku.dex',0o400)
        if os.getuid()==0 and uid:
            run(['chown',f'{uid}:{uid}',str(TARGET/'rish'),str(TARGET/'rish_shizuku.dex')])
    except Exception: pass
    return True,'Shizuku preparado'


def fix_frida():
    from frida_install import ensure_frida
    return ensure_frida()


def run_all():
    results=[]
    ok,msg=fix_shizuku_files(); results.append(('Shizuku',ok,msg))
    ok,msg=fix_frida(); results.append(('Frida',ok,msg))
    probe = run(['su', '-c', 'id'], timeout=5) if os.getuid() != 0 else None
    root = os.getuid() == 0 or bool(probe and probe.returncode == 0 and 'uid=0' in probe.stdout)
    if root:
        try:
            from frida_setup import download_server, server_status
            ok,msg=download_server(); results.append(('Frida srv',ok,msg))
            ok,msg=server_status(); results.append(('Frida srv',ok,msg))
        except Exception as e:
            results.append(('Frida srv',True,f'opcional: {e}'))
    else:
        results.append(('Frida srv', True, 'sem root: servidor não necessário para app próprio depurável via ADB'))
    return results

if __name__=='__main__':
    for n,o,m in run_all(): print(f'[{"+" if o else "-"}] {n:<10} {m}')
