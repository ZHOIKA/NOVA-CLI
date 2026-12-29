from __future__ import annotations
import os
import sys
import time
from version import VERSION, CODENAME

W = 58
RESET='\033[0m'
DIM='\033[2m'
BOLD='\033[1m'
CYAN='\033[96m'
MAGENTA='\033[95m'
BLUE='\033[94m'
WHITE='\033[97m'
GREEN='\033[92m'
YELLOW='\033[93m'
RED='\033[91m'


def clear():
    os.system('clear')


def hr(ch='─'):
    print(ch * W)


def box_top():
    print('┌' + '─' * (W - 2) + '┐')


def box_bottom():
    print('└' + '─' * (W - 2) + '┘')


def title(name='NOVA TOOL', sub='Dragon Crystal'):
    clear()
    box_top()
    print('│ ' + BOLD + WHITE + name.center(W - 4) + RESET + ' │')
    print('│ ' + DIM + sub.center(W - 4) + RESET + ' │')
    box_bottom()


def status(label, value, ok=True):
    mark = '+' if ok else '-'
    color = GREEN if ok else RED
    print(f'[{color}{mark}{RESET}] {label:<18} {value}')


def menu_line(key, text, active=False):
    prefix = f'{BOLD}{CYAN}>{RESET}' if active else ' '
    print(f' {prefix} {key:>2}  {text}')


def startup_banner(duration=3.6):
    """Banner animado curto, estilo terminal técnico."""
    clear()
    frames = [
        ['N', 'NO', 'NOV', 'NOVA'],
        ['NOVA', 'NOVA', 'NOVA', 'NOVA'],
    ]
    art = [
        '███╗   ██╗ ██████╗ ██╗   ██╗ █████╗',
        '████╗  ██║██╔═══██╗██║   ██║██╔══██╗',
        '██╔██╗ ██║██║   ██║╚██╗ ██╔╝███████║',
        '██║╚██╗██║██║   ██║ ╚████╔╝ ██╔══██║',
        '██║ ╚████║╚██████╔╝  ╚██╔╝  ██║  ██║',
        '╚═╝  ╚═══╝ ╚═════╝    ╚═╝   ╚═╝  ╚═╝',
    ]
    steps = max(1, int(duration / 0.45))
    for i in range(steps):
        clear()
        glow = [CYAN, BLUE, MAGENTA, CYAN][i % 4]
        print()
        for line in art:
            print(' ' * max(0, (W-len(line))//2) + glow + BOLD + line + RESET)
        print()
        phase = frames[0][min(i, len(frames[0])-1)]
        print((' ' * ((W-12)//2)) + DIM + 'INITIALIZING ' + RESET + BOLD + WHITE + phase + RESET)
        print()
        bar_len = 34
        filled = min(bar_len, int((i+1) / steps * bar_len))
        bar = '█' * filled + '░' * (bar_len - filled)
        print(' ' * ((W-bar_len)//2) + CYAN + bar + RESET)
        time.sleep(0.45)

    clear()
    print()
    for line in art:
        print(' ' * max(0, (W-len(line))//2) + CYAN + BOLD + line + RESET)
    print()
    print(' ' * 13 + DIM + 'UNIVERSAL CONTROL TOOL' + RESET)
    print(' ' * 13 + BOLD + CYAN + f'NOVA CLI v{VERSION} · {CODENAME}' + RESET)
    print()
    time.sleep(1.2)
