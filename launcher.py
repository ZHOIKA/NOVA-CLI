#!/usr/bin/env python3
import os, subprocess, sys, time
from pathlib import Path
from ui import title, menu_line, section, info_row
from version import VERSION, CODENAME
from games import GAMES, select_game, current_game

from bootstrap import prepare
from backend import backend, run as backend_run, shizuku_available

PACKAGE='com.CrystalDev.DragonCrystalArena'
BASE=Path(__file__).resolve().parent
GAME_CHEATS=BASE/'games'/'dragon_crystal'/'cheats'
LOG_DIR=BASE/'logs'
LOG_DIR.mkdir(exist_ok=True)
PYTHON=sys.executable

def shizuku_status():
    return shizuku_available()


def sync_game():
    global PACKAGE
    PACKAGE = current_game().package


def select_game_menu():
    while True:
        title(f'NOVA TOOL v{VERSION}', f'{CODENAME} · select game')
        print()
        section('Jogos')
        for key, game in GAMES.items():
            menu_line(key, game.name)
        section('Sair')
        menu_line('0','exit')
        print()
        choice=input(' game > ').strip()
        if choice == '0':
            raise SystemExit(0)
        game=select_game(choice)
        if game:
            sync_game()
            return

SCRIPTS={
 '1':('Vida infinita','games/dragon_crystal/cheats/vida_infinita_dragon_crystal.py'),
 '2':('Energia infinita','games/dragon_crystal/cheats/recursos_recarga_v3.py'),
 '3':('No cooldown','games/dragon_crystal/cheats/sem_cooldown_dragon_crystal.py'),
 '4':('Anti-knockback','games/dragon_crystal/cheats/anti_knockback_dragon_crystal.py'),
 '5':('Aura infinita','games/dragon_crystal/cheats/aura_infinita_visual.py'),
 '6':('Aura recarga','games/dragon_crystal/cheats/aura_recarga_infinita.py'),
 '7':('Rainbow','games/dragon_crystal/cheats/zk_rainbow_nativo.py'),
 '8':('TAG ADM','games/dragon_crystal/cheats/zk_dualtag.py'),
 '9':('Velocidade 4x','games/dragon_crystal/cheats/dragon_velocidade_2x.py'),
 '10':('Poder frente/trás','games/dragon_crystal/cheats/poder_frente_tras_v3.py'),
 '11':('Poder 8 direções','games/dragon_crystal/cheats/poder_todas_direcoes.py'),
 '12':('Pulo grande','games/dragon_crystal/cheats/pulo_grande.py'),
 '13':('VIP + todos os pets','games/dragon_crystal/cheats/vip_pets.py'),
 '14':('1M em todas as moedas','games/dragon_crystal/cheats/dinheiro_1m.py'),
}

GOD_MODE=[
 '1','2','3','4','5','6','7','8','9'
]


def detect_pid():
    b=backend()
    try:
        p=backend_run(f"pidof {PACKAGE}")
        raw=p.stdout.strip()
        if p.returncode==0 and raw:
            return int(raw.split()[0]), [(b, p.stdout.strip())]
        return None, [(b, p.stderr.strip() or 'pid não encontrado')]
    except Exception as e:
        return None, [(b, str(e))]


def open_game():
    subprocess.run(['am','start','-n',f'{PACKAGE}/com.unity3d.player.UnityPlayerActivity'],capture_output=True,text=True,check=False)
    for _ in range(20):
        pid,_=detect_pid()
        if pid:
            return pid
        time.sleep(.5)
    return None


def frida_ready():
    """Ensure the local server is available before checking the Python client."""
    from frida_backend import client_check, ensure_server
    try:
        ready, detail = ensure_server()
        if not ready:
            return False, detail
        return client_check()
    except Exception as exc:
        return False, f'falha ao preparar Frida: {exc}'


def run_script(key):
    label,file=SCRIPTS[key]
    pid,_=detect_pid()
    if not pid:
        print('Jogo não detectado. Use A para abrir.')
        input('Enter...')
        return
    ready, detail = frida_ready()
    if not ready:
        print(f'Frida indisponível: {detail}')
        input('Enter...')
        return
    print(f'Executando {label} | PID {pid}')
    env=os.environ.copy(); env['PYTHONPATH']=str(BASE)+os.pathsep+env.get('PYTHONPATH','')
    log_file=LOG_DIR/f'{Path(file).stem}.log'
    log_handle=log_file.open('a', encoding='utf-8')
    subprocess.Popen([PYTHON,str(BASE/file)], cwd=str(BASE), env=env, stdin=subprocess.DEVNULL, stdout=log_handle, stderr=subprocess.STDOUT, start_new_session=True, close_fds=True)
    log_handle.close()
    print(f'Processo solicitado. Log: {log_file.relative_to(BASE)}')
    input('Enter...')


def screen():
    pid,checks=detect_pid()
    b=backend()
    title(f'NOVA TOOL v{VERSION}', f'{CODENAME} · Dragon Crystal')
    print()
    section('Sessão')
    info_row('PACKAGE', PACKAGE)
    info_row('PID', pid if pid else '-')
    info_row('BACKEND', b)
    print()
    section('Controles')
    menu_line('A','open / reopen game')
    menu_line('B','backend mode')
    menu_line('G','god mode')
    menu_line('D','diagnostics')
    print()
    section('Módulos')
    for k,(label,_) in SCRIPTS.items():
        menu_line(k,label)
    print()
    section('Sair')
    menu_line('0','exit')
    print()


def main():
    select_game_menu()
    for name, ok, detail in prepare():
        if not ok:
            print(f'[{name}] {detail}')
    while True:
        screen()
        c=input('Escolha: ').strip().lower()
        if c=='0': return
        if c=='a':
            pid=open_game(); print('PID detectado:',pid if pid else 'não detectado'); input('Enter...'); continue
        if c=='b':
            current=os.environ.get('NOVA_BACKEND','AUTO')
            print('Backend atual:',current)
            print('1= AUTO | 2= ROOT | 3= SHIZUKU | 4= NORMAL')
            choice=input('Escolha backend: ').strip()
            mapping={'1':'AUTO','2':'ROOT','3':'SHIZUKU','4':'NORMAL'}
            if choice in mapping:
                os.environ['NOVA_BACKEND']=mapping[choice]
                print('Backend definido:',mapping[choice])
            input('Enter...')
            continue
        if c=='d':
            pid,checks=detect_pid(); print('PID=',pid); print('checagens:'); [print(' ',name,'=>',value) for name,value in checks]; input('Enter...'); continue
        if c=='g':
            pid=open_game() if not detect_pid()[0] else detect_pid()[0]
            print('Modo Deus | PID',pid)
            if not pid:
                input('Enter...')
                continue
            ready, detail = frida_ready()
            if not ready:
                print(f'Frida indisponível: {detail}')
                input('Enter...')
                continue
            for k in GOD_MODE:
                if k in SCRIPTS:
                    label,file=SCRIPTS[k]
                    env=os.environ.copy(); env['PYTHONPATH']=str(BASE)+os.pathsep+env.get('PYTHONPATH','')
                    log_file=LOG_DIR/f'{Path(file).stem}.log'
                    log_handle=log_file.open('a', encoding='utf-8')
                    subprocess.Popen([PYTHON,str(BASE/file)], cwd=str(BASE), env=env, stdin=subprocess.DEVNULL, stdout=log_handle, stderr=subprocess.STDOUT, start_new_session=True, close_fds=True)
                    log_handle.close()
                    print(' OK',label)
                    time.sleep(.25)
            input('Enter...'); continue
        if c in SCRIPTS:
            run_script(c); continue
        print('Opção inválida.'); time.sleep(1)

if __name__=='__main__':
    main()
