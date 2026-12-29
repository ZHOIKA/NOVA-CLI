"""Read-only Frida health probes. A listening socket is not a working API."""
from __future__ import annotations

import platform
import re
import socket
import struct
import subprocess
from pathlib import Path

FRIDA_HOST = '127.0.0.1'
FRIDA_PORT = 27042
SERVER_PATHS = (
    Path('/data/local/tmp/frida-server'),
    Path(__file__).resolve().parent / 'runtime' / 'frida' / 'frida-server',
)


def server_path():
    return next((p for p in SERVER_PATHS if p.is_file()), None)


def elf_arch(path):
    """Return ELF architecture without executing the file."""
    try:
        with Path(path).open('rb') as stream:
            header = stream.read(20)
        if len(header) < 20 or header[:4] != b'\x7fELF':
            return None
        endian = {1: '<', 2: '>'}.get(header[5])
        if not endian:
            return None
        machine = struct.unpack(endian + 'H', header[18:20])[0]
        return {(1, 40): 'arm', (2, 183): 'arm64', (1, 3): 'x86',
                (2, 62): 'x86_64'}.get((header[4], machine))
    except OSError:
        return None


def android_arch():
    machine = platform.machine().lower()
    return {'aarch64': 'arm64', 'arm64': 'arm64', 'armv7l': 'arm',
            'armv8l': 'arm', 'arm': 'arm', 'x86_64': 'x86_64',
            'i686': 'x86', 'i386': 'x86'}.get(machine)


def server_processes():
    try:
        result = subprocess.run(['ps', '-A'], capture_output=True, text=True, timeout=5)
        if result.returncode:
            return []
        lines = result.stdout.splitlines()
        if not lines:
            return []
        header = lines[0].split()
        if 'PID' not in header:
            return []
        pid_index = header.index('PID')
        found = []
        for line in lines[1:]:
            fields = line.split()
            if len(fields) > pid_index and Path(fields[-1]).name == 'frida-server' and 'grep' not in fields[:-1]:
                if fields[pid_index].isdecimal():
                    found.append(int(fields[pid_index]))
        return found
    except (OSError, subprocess.TimeoutExpired):
        return []


def server_running():
    return bool(server_processes())


def server_version(path=None):
    path = path or server_path()
    if path is None:
        return None, 'executável ausente'
    try:
        result = subprocess.run([str(path), '--version'], capture_output=True,
                                text=True, timeout=5)
        value = result.stdout.strip()
        if result.returncode == 0 and re.fullmatch(r'\d+\.\d+\.\d+(?:[-+][\w.-]+)?', value):
            return value, value
        return None, (result.stderr or value or 'versão não identificada').strip()
    except (OSError, subprocess.TimeoutExpired) as exc:
        return None, str(exc)


def api_probe():
    """Return independent transport, device API and process enumeration results."""
    report = {'transport': (False, 'porta indisponível'),
              'api': (False, 'não testada'), 'processes': (False, 'não testados')}
    try:
        with socket.create_connection((FRIDA_HOST, FRIDA_PORT), timeout=2):
            report['transport'] = (True, 'TCP conectado')
    except OSError as exc:
        report['transport'] = (False, str(exc))
        return report
    try:
        import frida
        device = frida.get_device_manager().add_remote_device(
            f'{FRIDA_HOST}:{FRIDA_PORT}')
        # add_remote_device can succeed before the remote API is usable.
        device.query_system_parameters()
        report['api'] = (True, 'API respondeu')
        processes = device.enumerate_processes()
        report['processes'] = (True, f'{len(processes)} processos')
    except Exception as exc:
        key = 'processes' if report['api'][0] else 'api'
        report[key] = (False, f'{type(exc).__name__}: {exc}')
    return report


def client_check():
    probe = api_probe()
    return probe['processes'] if probe['api'][0] else probe['api']


def ensure_server():
    """Report status only; starting a server requires an explicit setup action."""
    if server_running():
        return True, 'processo frida-server detectado; execute doctor para testar a API'
    return False, 'processo frida-server não detectado'
