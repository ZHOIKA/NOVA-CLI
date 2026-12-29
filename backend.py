from __future__ import annotations
import os, re, shutil, subprocess, shlex
from pathlib import Path

PACKAGE = 'com.CrystalDev.DragonCrystalArena'
RISH = Path.home() / '.nova-shizuku' / 'rish'


def root_available():
    if os.getuid() == 0:
        return True
    try:
        p=subprocess.run(['su','-c','id'],capture_output=True,text=True,timeout=3)
        return p.returncode == 0 and 'uid=0' in p.stdout
    except Exception:
        return False


def termux_uid():
    if os.getuid() != 0:
        return os.getuid()
    try:
        out=subprocess.check_output(['dumpsys','package','com.termux'],text=True,stderr=subprocess.DEVNULL)
        m=re.search(r'uid=(\d+)',out)
        return int(m.group(1)) if m else None
    except Exception:
        return None


def rish_path():
    return Path(shutil.which('rish') or RISH)


def shizuku_available():
    rish=rish_path()
    if not rish.is_file() or not os.access(rish,os.X_OK):
        return False, 'rish não encontrado'
    try:
        if os.getuid()==0:
            uid=termux_uid()
            if uid is None:
                return False, 'UID do Termux não identificado'
            inner=f'export RISH_APPLICATION_ID=com.termux; exec {shlex.quote(str(rish))} -c {shlex.quote("id")}'
            p=subprocess.run(['su',str(uid),'-s','/system/bin/sh','-c',inner],capture_output=True,text=True,timeout=5)
        else:
            env=os.environ.copy(); env['RISH_APPLICATION_ID']='com.termux'
            p=subprocess.run([str(rish),'-c','id'],capture_output=True,text=True,timeout=5,env=env)
        detail=(p.stdout or p.stderr).strip()
        return p.returncode==0 and 'uid=' in p.stdout, detail or 'Shizuku indisponível'
    except Exception as e:
        return False,str(e)


def backend():
    forced=os.environ.get('NOVA_BACKEND','AUTO').upper()
    if forced in {'ROOT','SHIZUKU','NORMAL'}:
        if forced=='ROOT' and not root_available():
            raise RuntimeError('backend ROOT solicitado, mas su não concedeu uid=0')
        if forced=='SHIZUKU' and not shizuku_available()[0]:
            raise RuntimeError('backend SHIZUKU solicitado, mas rish não respondeu')
        return forced
    if root_available():
        return 'ROOT'
    if shizuku_available()[0]:
        return 'SHIZUKU'
    return 'NORMAL'


def run(command, timeout=10):
    b=backend()
    if b=='ROOT':
        p=subprocess.run(['su','-c',command],capture_output=True,text=True,timeout=timeout)
    elif b=='SHIZUKU':
        rish=rish_path(); env=os.environ.copy(); env['RISH_APPLICATION_ID']='com.termux'
        if os.getuid()==0:
            uid=termux_uid()
            inner=f'export RISH_APPLICATION_ID=com.termux; exec {shlex.quote(str(rish))} -c {shlex.quote(command)}'
            p=subprocess.run(['su',str(uid),'-s','/system/bin/sh','-c',inner],capture_output=True,text=True,timeout=timeout)
        else:
            p=subprocess.run([str(rish),'-c',command],capture_output=True,text=True,timeout=timeout,env=env)
    else:
        p=subprocess.run(command,shell=True,capture_output=True,text=True,timeout=timeout)
    return p
