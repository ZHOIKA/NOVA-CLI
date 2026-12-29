"""Read-only Android/Frida diagnostics; does not attach to any process."""
from __future__ import annotations

import json
import os
import platform
import re
import shutil
import subprocess
from datetime import datetime, timezone
from pathlib import Path

import frida_backend as fb
from backend import root_available

BASE = Path(__file__).resolve().parent


def command(args):
    try:
        return subprocess.run(args, capture_output=True, text=True, timeout=5)
    except (OSError, subprocess.TimeoutExpired):
        return None


def property_value(name):
    result = command(['getprop', name])
    return result.stdout.strip() if result and result.returncode == 0 else None


def root_kind():
    # The su executable alone does not identify the root provider.
    result = command(['su', '-c', 'id -Z']) if root_available() else None
    context = result.stdout.strip() if result and result.returncode == 0 else ''
    provider = ('KernelSU (contexto observado)' if re.search(r'\bksu\b', context)
                else 'não identificado')
    return provider, context


def server_loader_environment(pid):
    """Read only loader-related variables; never include the full environment in logs."""
    try:
        values = Path(f'/proc/{pid}/environ').read_bytes().split(b'\0')
        paths = next((item.split(b'=', 1)[1].decode('utf-8', 'replace')
                      for item in values if item.startswith(b'LD_LIBRARY_PATH=')), '')
        preload = any(item.startswith(b'LD_PRELOAD=') for item in values)
    except OSError as exc:
        return {'ok': False, 'detail': f'ambiente do processo inacessível: {exc}'}
    termux_path = '/data/data/com.termux/files/usr/lib'
    polluted = termux_path in paths.split(':')
    return {'ok': not polluted and not preload,
            'detail': f'LD_LIBRARY_PATH={paths or "não definido"}; '
                      f'LD_PRELOAD={"definido" if preload else "não definido"}'}


def dependencies():
    path = Path('/apex/com.android.art/lib64/libart.so')
    if not path.is_file():
        return {'status': 'indisponível', 'detail': f'{path} não acessível'}
    readelf = shutil.which('readelf')
    if not readelf:
        return {'status': 'indisponível', 'detail': 'readelf não instalado'}
    result = command([readelf, '-d', str(path)])
    if not result or result.returncode:
        return {'status': 'falhou', 'detail': result.stderr.strip() if result else 'readelf falhou'}
    needed = re.findall(r'\(NEEDED\).*?\[(.*?)\]', result.stdout)
    missing = [lib for lib in needed if lib == 'libz.so' and not
               any((Path(directory) / lib).is_file() for directory in
                   ('/system/lib64', '/apex/com.android.art/lib64'))]
    version_requirements = []
    version_definitions = []
    if 'libz.so' in needed:
        versions = command([readelf, '-V', str(path)])
        if versions and versions.returncode == 0:
            section = re.search(r'File: libz\.so.*?(?=\n\s*0x[0-9a-f]+: Version: 1  File:|\Z)',
                                versions.stdout, re.S)
            if section:
                version_requirements = re.findall(r'Name: (ZLIB_[\w.]+)', section.group())
        zlib = Path('/system/lib64/libz.so')
        if zlib.is_file():
            definitions = command([readelf, '-V', str(zlib)])
            if definitions and definitions.returncode == 0:
                version_definitions = re.findall(r'Cnt: \d+  Name: (ZLIB_[\w.]+)',
                                                 definitions.stdout)
    return {'status': 'observado', 'needed': needed, 'missing_on_disk': missing,
            'libz_required_versions': version_requirements,
            'system_libz_defined_versions': version_definitions,
            'detail': 'presença no disco não comprova visibilidade no namespace do linker'}


def collect():
    checks = {}
    root = root_available()
    provider, context = root_kind() if root else ('não identificado', '')
    checks['ROOT'] = {'ok': root, 'detail': f'{provider}; {context}' if root else 'su sem uid=0'}
    arch = fb.android_arch()
    checks['ARQUITETURA'] = {'ok': bool(arch), 'detail': f'{arch or platform.machine()}; ABI={property_value("ro.product.cpu.abilist") or "indisponível"}'}
    android = property_value('ro.build.version.release')
    checks['ANDROID'] = {'ok': bool(android), 'detail': android or 'getprop indisponível'}
    path = fb.server_path()
    checks['FRIDA SERVER'] = {'ok': bool(path), 'detail': str(path) if path else 'executável não encontrado nos caminhos conhecidos'}
    if path:
        binary_arch = fb.elf_arch(path)
        checks['ELF'] = {'ok': bool(binary_arch and binary_arch == arch),
                         'detail': f'{binary_arch or "ELF não identificado"}; dispositivo={arch}'}
    else:
        checks['ELF'] = {'ok': False, 'detail': 'sem executável para verificar'}
    pids = fb.server_processes()
    checks['PROCESSO'] = {'ok': bool(pids), 'detail': f'PIDs {pids}' if pids else 'frida-server não encontrado no ps'}
    checks['AMBIENTE SERVER'] = (server_loader_environment(pids[0]) if pids else
                                 {'ok': False, 'detail': 'processo ausente'})
    try:
        import frida
        client = frida.__version__
    except Exception as exc:
        client = None
        checks['VERSÕES'] = {'ok': False, 'detail': f'cliente indisponível: {exc}'}
    if client:
        server, detail = fb.server_version(path) if path else (None, 'servidor ausente')
        running_path = None
        if pids:
            try:
                running_path = Path(os.readlink(f'/proc/{pids[0]}/exe'))
            except OSError:
                pass
        same_binary = bool(path and running_path and running_path == path.resolve())
        checks['VERSÕES'] = {'ok': bool(server and client == server and same_binary),
                             'detail': f'cliente={client}; arquivo={server or detail}; '
                                       f'binário em execução={running_path or "não verificável"}'}
    probe = fb.api_probe()
    for label, key in [('TCP', 'transport'), ('FRIDA API', 'api'), ('PROCESSOS', 'processes')]:
        ok, detail = probe[key]
        checks[label] = {'ok': ok, 'detail': detail}
    deps = dependencies()
    hypotheses = []
    recommendations = []
    if 'libz.so' in checks['PROCESSOS']['detail'] or 'libz.so' in checks['FRIDA API']['detail']:
        hypotheses.append('libz.so pode estar fora do namespace do linker usado para carregar o ART; confirmar no dispositivo')
    if 'libz.so' in deps.get('needed', []):
        hypotheses.append('libart.so declara libz.so em DT_NEEDED; a presença do arquivo não prova resolução no namespace')
    required = set(deps.get('libz_required_versions', []))
    if required and not required.issubset(deps.get('system_libz_defined_versions', [])):
        hypotheses.append('as versões ZLIB exigidas pelo ART não aparecem nas definições ELF de /system/lib64/libz.so; confirmar mecanismo de resolução do linker')
    if not checks['VERSÕES']['ok']:
        recommendations.append('Conferir versão do binário em execução e do cliente; não assumir a versão do arquivo instalado')
    if probe['transport'][0] and not probe['processes'][0]:
        recommendations.append('Coletar a saída integral da falha Frida e logs do frida-server; não inferir funcionalidade a partir do TCP')
    if 'com.termux/files/usr/lib' in checks['AMBIENTE SERVER']['detail']:
        hypotheses.append('frida-server herdou o diretório de bibliotecas do Termux; outra libz.so pode ser priorizada no carregamento')
        recommendations.append('Comparar a resolução ELF no processo servidor com a configuração do linker Android; preservar o ambiente observado no relatório')
    if not root:
        recommendations.append('Verificar autorização su para o Termux; Shizuku não equivale a root')
    return {'generated_at': datetime.now(timezone.utc).isoformat(), 'checks': checks,
            'dependencies': deps, 'hypotheses': hypotheses, 'recommendations': recommendations}


def main():
    report = collect()
    for label, result in report['checks'].items():
        print(f'[{"+" if result["ok"] else "-"}] {label}: {result["detail"]}')
    print('DEPENDÊNCIAS:', json.dumps(report['dependencies'], ensure_ascii=False))
    for title in ('hypotheses', 'recommendations'):
        for item in report[title]:
            print(f'{title.upper()}: {item}')
    log_dir = BASE / 'logs'
    try:
        log_dir.mkdir(exist_ok=True)
        destination = log_dir / 'doctor.json'
        destination.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        print(f'RELATÓRIO: {destination}')
    except OSError as exc:
        print(f'RELATÓRIO: falha ao gravar: {exc}')
    return 0 if all(report['checks'][key]['ok'] for key in
                    ('ROOT', 'FRIDA SERVER', 'ELF', 'PROCESSO', 'AMBIENTE SERVER',
                     'VERSÕES', 'FRIDA API', 'PROCESSOS')) else 1


if __name__ == '__main__':
    raise SystemExit(main())
