#!/usr/bin/env python3
"""Read-only Shizuku discovery and Frida session test for an owned debug build."""
from __future__ import annotations

import argparse
import re
import shlex

PACKAGE = re.compile(r'[A-Za-z_][A-Za-z_0-9]*(?:\.[A-Za-z_][A-Za-z_0-9]*)+')


def inspect(package: str, *, own_build: bool = False):
    """Return (success, observations). Never load a script or start frida-server."""
    observations = []
    if not own_build:
        return False, ['Use --own-build somente com um app seu, compilado para depuração.']
    if not PACKAGE.fullmatch(package):
        return False, ['Identificador de pacote inválido.']

    from shizuku_backend import available, exec_cmd
    ready, detail = available()
    if not ready:
        return False, [f'Shizuku indisponível: {detail}']
    observations.append(f'Shizuku: {detail}')

    try:
        owner = exec_cmd(f'run-as {shlex.quote(package)} id -un', timeout=10).strip()
    except (RuntimeError, OSError) as exc:
        return False, observations + [f'run-as recusado: {exc}; app precisa ser depurável.']
    if not owner or '\n' in owner:
        return False, observations + ['Não foi possível confirmar o usuário do app com run-as.']
    observations.append(f'run-as: usuário {owner}')

    try:
        raw = exec_cmd(f'pidof {shlex.quote(package)}', timeout=10).strip()
        candidates = [int(value) for value in raw.split() if value.isdecimal()]
        listing = exec_cmd('/system/bin/ps -A -o PID,USER,CMD', timeout=10)
    except (RuntimeError, OSError, ValueError) as exc:
        return False, observations + [f'Não foi possível verificar o processo: {exc}']
    if not candidates:
        return False, observations + ['App depurável não está em execução.']
    # Require an exact package name and matching app user; a PID alone is not proof.
    matches = []
    for line in listing.splitlines()[1:]:
        fields = line.split(maxsplit=2)
        if len(fields) == 3 and fields[0].isdecimal():
            pid, user, command = int(fields[0]), fields[1], fields[2].strip()
            if pid in candidates and user == owner and command == package:
                matches.append(pid)
    if len(matches) != 1:
        return False, observations + ['PID encontrado, mas nome/UID não confirmados pelo shell.']
    pid = matches[0]
    observations.append(f'PID {pid} confirmado via Shizuku; isso não autoriza anexação.')

    try:
        import frida
        device = frida.get_usb_device(timeout=5)
        access = device.query_system_parameters().get('access')
        if access != 'jailed':
            return False, observations + [f'Frida: conexão ADB sem root não confirmada (access={access}).']
        app = next((item for item in device.enumerate_applications(scope='metadata')
                    if item.identifier == package), None)
        if app is None or app.pid != pid:
            return False, observations + ['Frida: app/PID não coincidem com a conexão ADB.']
        if (getattr(app, 'parameters', None) or {}).get('debuggable') is not True:
            return False, observations + ['Frida: app não identificado como depurável.']
        session = device.attach(pid)
        try:
            observations.append('Frida: sessão aberta com o app depurável; nenhuma ação executada.')
        finally:
            session.detach()
        return True, observations
    except Exception as exc:
        return False, observations + [f'Frida via ADB indisponível: {type(exc).__name__}: {exc}']


def main(argv=None):
    parser = argparse.ArgumentParser(
        description='Diagnóstico Shizuku + Frida para app próprio depurável, sem root.'
    )
    parser.add_argument('package', help='ex.: com.example.meuapp')
    parser.add_argument('--own-build', action='store_true',
                        help='confirma que este é um build de depuração do seu app')
    args = parser.parse_args(argv)
    success, messages = inspect(args.package, own_build=args.own_build)
    for message in messages:
        print(message)
    return 0 if success else 1


if __name__ == '__main__':
    raise SystemExit(main())
