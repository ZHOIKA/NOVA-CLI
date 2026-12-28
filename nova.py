#!/usr/bin/env python3
from __future__ import annotations
import os, shutil, subprocess, sys, socket
from pathlib import Path
from ui import title, hr
from version import VERSION, CODENAME
from security import doctor_security
from updater import check_remote, update
from doctor_fix import run_all

BASE=Path(__file__).resolve().parent
PKG='com.CrystalDev.DragonCrystalArena'
RISH=Path.home()/'.nova-shizuku'/'rish'
DEX=Path.home()/'.nova-shizuku'/'rish_shizuku.dex'


def run(cmd, timeout=8):
    try:
        p=subprocess.run(cmd,capture_output=True,text=True,timeout=timeout)
        return p.returncode,(p.stdout or '').strip(),(p.stderr or '').strip()
    except Exception as e:
        return 1,'',str(e)


def root_test():
    rc,out,err=run(['su','-c','id'])
    return rc==0 and 'uid=0' in out, out or err


def shizuku_test():
    try:
        from shizuku_backend import available
        return available()
    except Exception as e:
        return False,str(e)


def frida_client_test():
    try:
        import frida
        return True,frida.__version__
    except Exception as e:
        return False,str(e)


def frida_server_test():
    paths=['/data/local/tmp/frida-server',str(Path.home()/'MCP'/'frida'/'frida-server')]
    found=next((p for p in paths if Path(p).is_file()),None)
    if not found: return False,'frida-server não encontrado'
    active=False
    rc,out,err=run(['ps','-A'],5)
    if 'frida-server' in out: active=True
    if not active:
        try:
            with socket.create_connection(('127.0.0.1',27042),1): active=True
        except OSError: pass
    return active,found+(' (ativo)' if active else ' (parado)')


def game_test():
    # Prefer backend manager, but don't force root for the diagnostic.
    try:
        from shizuku_backend import pidof, available
        if available()[0]:
            p=pidof(PKG)
            if p: return True,f'PID {p} via Shizuku'
    except Exception: pass
    rc,out,err=run(['su','-c',f'pidof {PKG}'],5)
    if rc==0 and out: return True,f'PID {out.split()[0]} via ROOT'
    return False,'jogo não aberto'


def doctor():
    tests=[]
    tests.append(('Python',True,sys.version.split()[0]))
    tests.append(('ADB',shutil.which('adb') is not None,shutil.which('adb') or '-'))
    tests.append(('ROOT',*root_test()))
    tests.append(('Shizuku',*shizuku_test()))
    tests.append(('Frida',*frida_client_test()))
    tests.append(('Frida srv',*frida_server_test()))
    tests.append(('Game',*game_test()))
    bundle=(BASE/'runtime'/'shizuku'/'rish').is_file() and (BASE/'runtime'/'shizuku'/'rish_shizuku.dex').is_file()
    tests.append(('Shizuku core',bundle,'ready' if bundle else 'missing'))
    for name, ok, detail in doctor_security():
        tests.append((f'Sec: {name}', ok, detail))
    good=sum(bool(x[1]) for x in tests)
    from backend import backend
    title('NOVA DOCTOR','system check')
    for name,ok,detail in tests:
        mark='+' if ok else '-'
        print(f'[{mark}] {name:<14} {detail}')
    hr()
    print(f' BACKEND   {backend()}')
    print(f' VERSION   {VERSION} \u2022 {CODENAME}')
    print(f' SCORE     {good}/{len(tests)}')
    print()
    return good==len(tests)


def self_repair():
    from ui import title, hr
    title('NOVA DOCTOR','self repair')
    for name, ok, detail in run_all():
        print(f"[{'+' if ok else '-'}] {name:<14} {detail}")
    hr()
    print(' repair complete')


def update_cmd():
    from ui import title, hr
    title('NOVA UPDATE','repository')
    ok,msg=update()
    print(('[+] ' if ok else '[-] ')+msg)
    hr()
    return ok

def main():
    cmd=sys.argv[1].lower() if len(sys.argv)>1 else 'doctor'
    if cmd in {'doctor','check','diagnose'}:
        raise SystemExit(0 if doctor() else 1)
    if cmd in {'repair','fix'}:
        self_repair(); raise SystemExit(0)
    if cmd in {'update','upgrade'}:
        raise SystemExit(0 if update_cmd() else 1)
    if cmd=='start':
        os.execv(sys.executable,[sys.executable,str(BASE/'setup_and_start.py')])
    if cmd=='debug-app':
        from debug_app import main as debug_app_main
        raise SystemExit(debug_app_main(sys.argv[2:]))
    print('Uso: python nova.py doctor | repair | update | start | debug-app PACOTE --own-build')
    raise SystemExit(2)

if __name__=='__main__': main()
