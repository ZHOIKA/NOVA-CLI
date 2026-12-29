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


def _stash_local():
    lines = _meaningful_status()
    if lines is None:
        return False, False, 'não foi possível ler o estado Git'
    if not lines:
        return True, False, 'sem alterações locais'
    s = run(['git', 'stash', 'push', '--include-untracked', '-m', 'nova-auto-save'], 30)
    if not s or s.returncode != 0:
        return False, False, s.stderr.strip() if s else 'falha ao salvar alterações locais'
    return True, True, 'alterações locais salvas temporariamente'


def _restore_local(stashed):
    if not stashed:
        return True, 'nenhuma alteração para restaurar'
    p = run(['git', 'stash', 'pop'], 30)
    if p and p.returncode == 0:
        return True, 'alterações locais restauradas'
    return False, 'conflito ao restaurar alterações locais; stash preservado'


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
    ok, stashed, msg = _stash_local()
    if not ok:
        return False, msg
    try:
        p = run(['git', 'merge', '--ff-only', 'origin/main'], 90)
        merged = bool(p and p.returncode == 0)
        message = (p.stderr.strip() if p and p.stderr else 'fast-forward falhou')
    finally:
        restored, restore_msg = _restore_local(stashed)
    if not restored:
        return False, ('código atualizado; ' if merged else '') + restore_msg
    if not merged:
        return False, message
    return True, f'atualizado ({count} commit(s)); {restore_msg}'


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
