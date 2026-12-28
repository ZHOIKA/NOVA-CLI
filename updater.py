#!/usr/bin/env python3
from __future__ import annotations
import subprocess
from pathlib import Path

BASE = Path(__file__).resolve().parent


def run(args, timeout=60):
    try:
        return subprocess.run(args, cwd=BASE, capture_output=True, text=True, timeout=timeout)
    except Exception as e:
        return None


def is_git_repo():
    return (BASE / '.git').is_dir()


def _stash_local():
    p = run(['git', 'status', '--porcelain', '--untracked-files=all'])
    if not p:
        return False, False, 'não foi possível ler o estado Git'
    lines = [line for line in p.stdout.splitlines() if line.strip()]
    meaningful = []
    for line in lines:
        path = line[3:].strip() if len(line) >= 4 else line.strip()
        if path.startswith('__pycache__/') or path.endswith('.pyc') or path.endswith('.pyo'):
            continue
        meaningful.append(line)
    if not meaningful:
        return True, False, 'sem alterações locais'
    msg = 'nova-auto-save'
    s = run(['git', 'stash', 'push', '--include-untracked', '-m', msg], 30)
    if not s or s.returncode != 0:
        return False, False, s.stderr.strip() if s else 'falha ao salvar alterações locais'
    return True, True, 'alterações locais salvas temporariamente'


def _restore_local(stashed):
    if not stashed:
        return True, 'nenhuma alteração para restaurar'
    p = run(['git', 'stash', 'pop'], 30)
    if p and p.returncode == 0:
        return True, 'alterações locais restauradas'
    detail = p.stdout.strip() if p else ''
    err = p.stderr.strip() if p else ''
    return False, 'conflito ao restaurar alterações locais. Seus arquivos continuam preservados no stash. ' + (err or detail)


def update():
    if not is_git_repo():
        return True, 'cópia local'
    ok, stashed, msg = _stash_local()
    if not ok:
        return False, msg
    p = run(['git', 'fetch', '--quiet', 'origin'], 60)
    if not p or p.returncode != 0:
        _restore_local(stashed)
        return True, 'offline, mantendo versão local'
    p = run(['git', 'rev-list', '--count', 'HEAD..origin/main'])
    if not p or p.returncode != 0:
        _restore_local(stashed)
        return False, 'não foi possível verificar a versão remota'
    count = int(p.stdout.strip() or '0')
    if count == 0:
        _restore_local(stashed)
        return True, 'já atualizado'
    p = run(['git', 'pull', '--ff-only', 'origin', 'main'], 90)
    if not p or p.returncode != 0:
        _restore_local(stashed)
        return False, p.stderr.strip() if p else 'git pull falhou'
    restore_ok, restore_msg = _restore_local(stashed)
    if not restore_ok:
        return False, f'código atualizado ({count} commit(s)); {restore_msg}'
    return True, f'atualizado ({count} commit(s)); {restore_msg}'


def check_remote():
    if not is_git_repo():
        return False, 'não é um clone Git'
    p = run(['git', 'fetch', '--quiet', 'origin'], 60)
    if not p or p.returncode != 0:
        return False, 'sem acesso ao GitHub'
    p = run(['git', 'rev-list', '--count', 'HEAD..origin/main'])
    if not p or p.returncode != 0:
        return False, 'versão remota indisponível'
    n = int(p.stdout.strip() or '0')
    return True, ('nova versão disponível' if n else 'atualizado')

if __name__ == '__main__':
    ok, msg = update()
    print(('OK' if ok else 'ERRO') + ': ' + msg)
    raise SystemExit(0 if ok else 1)
