from __future__ import annotations
import os
import shutil
import sys
import time
from version import VERSION, CODENAME

RESET = '\033[0m'
DIM = '\033[2m'
BOLD = '\033[1m'
CYAN = '\033[96m'
MAGENTA = '\033[95m'
WHITE = '\033[97m'
GREEN = '\033[92m'
RED = '\033[91m'


def width():
    """Fit the frame to a phone terminal without filling a wide desktop."""
    return min(62, max(20, shutil.get_terminal_size((48, 24)).columns))


def paint(value, color):
    if not sys.stdout.isatty() or 'NO_COLOR' in os.environ or os.environ.get('TERM') == 'dumb':
        return str(value)
    return color + str(value) + RESET


def clear():
    if sys.stdout.isatty() and os.environ.get('TERM') != 'dumb':
        print('\033[2J\033[H', end='')


def hr(ch='─'):
    print(paint(ch * width(), DIM))


def box_top():
    print(paint('╭' + '─' * (width() - 2) + '╮', CYAN))


def box_bottom():
    print(paint('╰' + '─' * (width() - 2) + '╯', CYAN))


def _box_row(value, color):
    inner = width() - 4
    value = str(value)
    if len(value) > inner:
        value = value[:inner - 1] + '…'
    print(paint('│', CYAN) + ' ' + paint(value.ljust(inner), color) + ' ' + paint('│', CYAN))


def title(name='NOVA TOOL', sub='Dragon Crystal'):
    clear()
    box_top()
    _box_row(name, BOLD + WHITE)
    _box_row(sub, MAGENTA)
    box_bottom()


def section(label):
    label = str(label).upper()
    remaining = max(0, width() - len(label) - 4)
    print('  ' + paint(label, BOLD + CYAN) + ' ' + paint('─' * remaining, DIM))


def info_row(label, value):
    prefix = f'  {label:<8} '
    available = max(1, width() - len(prefix))
    remaining = str(value)
    lines = []
    while len(remaining) > available:
        split = max((remaining.rfind(sep, 0, available + 1) + 1
                     for sep in ('.', '/', '_')), default=0)
        if split < available // 2:
            split = available
        lines.append(remaining[:split])
        remaining = remaining[split:]
    lines.append(remaining or '-')
    print(paint(prefix, DIM) + paint(lines[0], WHITE))
    for line in lines[1:]:
        print(' ' * len(prefix) + paint(line, WHITE))


def status(label, value, ok=True):
    mark, color = ('✓', GREEN) if ok else ('!', RED)
    print(f'{paint(mark, color)}  {label:<18} {value}')


def menu_line(key, text, active=False):
    badge = f' {str(key).upper():>2} '
    color = MAGENTA if active else CYAN
    prefix = '  ' + paint('▌', color) + paint(badge, BOLD + color) + ' '
    print(prefix + str(text))


def startup_banner(duration=1.2):
    """Compact logo and a short progress pulse for narrow Android screens."""
    if not sys.stdout.isatty():
        title(f'NOVA CLI v{VERSION}', CODENAME)
        return
    frames = max(1, int(duration / 0.15))
    for frame in range(frames):
        clear()
        box_top()
        _box_row('N O V A', BOLD + CYAN)
        _box_row(f'CLI  /  v{VERSION}  ·  {CODENAME}', MAGENTA)
        box_bottom()
        print()
        bar_width = min(28, max(8, width() - 12))
        filled = min(bar_width, (frame + 1) * bar_width // frames)
        bar = '━' * filled + '─' * (bar_width - filled)
        print(' ' * max(0, (width() - bar_width) // 2) + paint(bar, CYAN))
        time.sleep(duration / frames)
    print()
