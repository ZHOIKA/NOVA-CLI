"""Alvo central do Dragon Crystal com backend automático."""
from __future__ import annotations
import shlex
import subprocess

PACKAGE = 'com.CrystalDev.DragonCrystalArena'


def _root_pid():
    try:
        p = subprocess.run(['su','-c',f'pidof {shlex.quote(PACKAGE)}'],capture_output=True,text=True,timeout=5)
        raw = p.stdout.strip()
        return int(raw.split()[0]) if p.returncode == 0 and raw else None
    except Exception:
        return None


def _shizuku_pid():
    try:
        from shizuku_backend import pidof
        return pidof(PACKAGE)
    except Exception:
        return None


def _normal_pid():
    for cmd in (["/system/bin/pidof", PACKAGE], ["pgrep", "-f", PACKAGE]):
        try:
            p = subprocess.run(cmd,capture_output=True,text=True,timeout=3)
            raw = p.stdout.strip()
            if raw:
                return int(raw.split()[0])
        except Exception:
            pass
    return None


def get_pid() -> int:
    pid = _root_pid()
    if pid:
        return pid
    pid = _shizuku_pid()
    if pid:
        return pid
    pid = _normal_pid()
    if pid:
        return pid
    raise RuntimeError('Dragon Crystal não está aberto ou o backend não consegue enxergar o processo')


def shell(command: str) -> str:
    """ROOT -> Shizuku -> Termux, preservando o fallback existente."""
    try:
        p = subprocess.run(['su','-c',command],capture_output=True,text=True,timeout=15)
        if p.returncode == 0:
            return p.stdout
    except Exception:
        pass
    try:
        from shizuku_backend import exec_cmd
        return exec_cmd(command)
    except Exception:
        p = subprocess.run(command,shell=True,capture_output=True,text=True,timeout=15)
        if p.returncode != 0:
            raise RuntimeError(p.stderr.strip() or 'Falha ao executar comando')
        return p.stdout
