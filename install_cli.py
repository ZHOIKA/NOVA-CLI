#!/usr/bin/env python3
from __future__ import annotations
import os
import re
import subprocess
from pathlib import Path

PREFIX = Path(os.environ.get('PREFIX', '/data/data/com.termux/files/usr'))
TARGET = PREFIX / 'bin' / 'nova'

WRAPPER = '''#!/data/data/com.termux/files/usr/bin/sh
set -e
for root in "$HOME/NOVA-CLI" "$HOME/nova-cli" "/storage/emulated/0/Download/cheats/NOVA-CLI" "/storage/emulated/0/Download/cheats"; do
    if [ -f "$root/nova_cli.py" ]; then
        exec /data/data/com.termux/files/usr/bin/python "$root/nova_cli.py" "$@"
    fi
done
printf '%s\\n' "NOVA-CLI não encontrado. Clone em ~/NOVA-CLI ou /storage/emulated/0/Download/cheats/NOVA-CLI." >&2
exit 1
'''

def termux_uid():
    if os.getuid() != 0:
        return os.getuid()
    try:
        out = subprocess.check_output(['dumpsys', 'package', 'com.termux'], text=True, stderr=subprocess.DEVNULL)
        m = re.search(r'uid=(\d+)', out)
        return int(m.group(1)) if m else None
    except Exception:
        return None

def main():
    TARGET.parent.mkdir(parents=True, exist_ok=True)
    uid = termux_uid()
    if os.getuid() == 0 and uid is not None:
        subprocess.run(['chown', f'{uid}:{uid}', str(TARGET.parent)], check=False)
        if TARGET.exists():
            subprocess.run(['chown', f'{uid}:{uid}', str(TARGET)], check=False)
    try:
        TARGET.write_text(WRAPPER)
        TARGET.chmod(0o755)
    except PermissionError:
        if uid is None:
            print('[-] sem permissão para instalar o comando nova')
            return 1
        subprocess.run(['chown', f'{uid}:{uid}', str(TARGET.parent)], check=False)
        if TARGET.exists():
            subprocess.run(['rm', '-f', str(TARGET)], check=False)
        TARGET.write_text(WRAPPER)
        TARGET.chmod(0o755)
    if os.getuid() == 0 and uid is not None:
        subprocess.run(['chown', f'{uid}:{uid}', str(TARGET)], check=False)
    print(f'[+] {TARGET}')
    print('[+] use: nova')
    return 0

if __name__ == '__main__':
    raise SystemExit(main())
