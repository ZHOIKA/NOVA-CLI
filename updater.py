#!/usr/bin/env python3
from __future__ import annotations
import subprocess
from pathlib import Path
from security import verify_origin, verify_branch, repo_ok

BASE = Path(__file__).resolve().parent


def run(args, timeout=60):
    try:
        return subprocess.run(args, cwd=BASE, capture_output=True, text=True, timeout=timeout)
    except Exception:
        return None


def is_git_repo():
    return (BASE / '.git').is_dir()


def _meaningful_status():
    p = run(['git', 'status', '--porcelain', '--untracked-files=all'])
    if not p or p.returncode != 0:
        return None
    lines = []
    for line in p.stdout.splitlines():
        if not line.strip():
            continue
        path = line[3:].strip() if len(line) >= 4 else line.strip()
        if path.startswith('__pycache__/') or path.endswith(('.pyc','.pyo','.log')):
            continue
        lines.append(line)
    return lines


def _security_gate():
    if not repo_ok():
        return True, 'cópia local'
    ok, msg = verify_origin()
    if not ok:
        return False, msg
    ok, branch = verify_branch()
    if not ok:
        return False, f'branch não suportada: {branch}'
    return True, 'origem verificada'


def update():
    ok, msg = _security_gate()
    if not ok:
        return False, 'segurança: ' + msg
    if not is_git_repo():
        return True, 'cópia local'
    # Fetch and validate before changing the working tree.
    p = run(['git', 'fetch', '--quiet', '--no-tags', 'origin', 'main'], 60)
    if not p or p.returncode != 0:
        return True, 'offline, mantendo versão local'
    p = run(['git', 'merge-base', '--is-ancestor', 'HEAD', 'origin/main'])
    if p is None or p.returncode not in (0, 1):
        return False, 'não foi possível validar a atualização'
    if p.returncode == 1:
        return False, 'histórico divergente; atualização automática bloqueada'
    p = run(['git', 'rev-list', '--count', 'HEAD..origin/main'])
    if not p or p.returncode != 0:
        return False, 'não foi possível verificar a versão remota'
    try:
        count = int(p.stdout.strip())
    except ValueError:
        return False, 'contagem de commits inválida'
    if count == 0:
        return True, 'já atualizado'
    # Never stash or pop user changes automatically. A conflicting pop can
    # leave Python files with conflict markers and prevent the CLI from opening.
    changes = _meaningful_status()
    if changes is None:
        return False, 'não foi possível ler o estado Git'
    if changes:
        return False, ('atualização pausada: há alterações locais. '
                       'Salve ou revise com git status antes de atualizar')
    p = run(['git', 'merge', '--ff-only', '--no-overwrite-ignore', 'origin/main'], 90)
    if not p or p.returncode != 0:
        return False, p.stderr.strip() if p and p.stderr else 'fast-forward falhou'
    return True, f'atualizado ({count} commit(s))'


def check_remote():
    ok, msg = _security_gate()
    if not ok:
        return False, 'segurança: ' + msg
    if not is_git_repo():
        return False, 'não é um clone Git'
    p = run(['git', 'fetch', '--quiet', '--no-tags', 'origin', 'main'], 60)
    if not p or p.returncode != 0:
        return False, 'sem acesso ao GitHub'
    p = run(['git', 'merge-base', '--is-ancestor', 'HEAD', 'origin/main'])
    if not p or p.returncode not in (0,1):
        return False, 'não foi possível validar o histórico remoto'
    if p.returncode == 1:
        return False, 'histórico divergente'
    p = run(['git', 'rev-list', '--count', 'HEAD..origin/main'])
    if not p or p.returncode != 0:
        return False, 'versão remota indisponível'
    n = int(p.stdout.strip() or '0')
    return True, ('nova versão disponível' if n else 'atualizado')

if __name__ == '__main__':
    ok, msg = update()
    print(('OK' if ok else 'ERRO') + ': ' + msg)
    raise SystemExit(0 if ok else 1)
