#!/usr/bin/env python3
from __future__ import annotations
import os
from pathlib import Path

PREFIX = Path(os.environ.get('PREFIX','/data/data/com.termux/files/usr'))
TARGET = PREFIX / 'bin' / 'nova'

WRAPPER = r'''#!/data/data/com.termux/files/usr/bin/sh
set -e
for root in "$HOME/NOVA-CLI" "$HOME/nova-cli" "/storage/emulated/0/Download/cheats"; do
    if [ -f "$root/nova_cli.py" ]; then
        exec /data/data/com.termux/files/usr/bin/python "$root/nova_cli.py" "$@"
    fi
done
printf '%s\n' "NOVA-CLI não encontrado. Clone em ~/NOVA-CLI ou execute python nova_cli.py." >&2
exit 1
'''

def main():
    TARGET.parent.mkdir(parents=True, exist_ok=True)
    TARGET.write_text(WRAPPER)
    TARGET.chmod(0o755)
    print(f'[+] {TARGET}')
    print('[+] use: nova')

if __name__ == '__main__':
    main()
