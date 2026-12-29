#!/usr/bin/env python3
import os, subprocess, sys, time
from pathlib import Path
from ui import title, hr, menu_line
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
        title('NOVA TOOL','select game')
        print()
        print('  AVAILABLE TARGETS')
        hr()
        for key, game in GAMES.items():
            menu_line(key, game.name)
        hr()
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
 '9':('Velocidade 5x','games/dragon_crystal/cheats/dragon_velocidade_2x.py'),
 '10':('Poder frente/trás','games/dragon_crystal/cheats/poder_frente_tras_v3.py'),
 '11':('Poder 8 direções','games/dragon_crystal/cheats/poder_todas_direcoes.py'),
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


def run_script(key):
    label,file=SCRIPTS[key]
    pid,_=detect_pid()
    if not pid:
        print('Jogo não detectado. Use A para abrir.')
        input('Enter...')
        return
    from frida_backend import api_probe
    probe = api_probe()
    for label, stage in [('FRIDA API', 'api'), ('PROCESSOS', 'processes')]:
        ok, detail = probe[stage]
        print(f'[{"+" if ok else "-"}] {label}: {detail}')
        if not ok:
            print('Operação interrompida. Execute python nova_cli.py doctor para detalhes.')
            input('Enter...')
            return
    print(f'Executando {label} | PID {pid}')
    env=os.environ.copy(); env['PYTHONPATH']=str(BASE)+os.pathsep+env.get('PYTHONPATH','')
    log_file=LOG_DIR/f'{Path(file).stem}.log'
    log_handle=log_file.open('a', encoding='utf-8')
    try:
        process = subprocess.Popen([PYTHON,str(BASE/file)], cwd=str(BASE), env=env,
                                   stdin=subprocess.DEVNULL, stdout=log_handle,
                                   stderr=subprocess.STDOUT, start_new_session=True, close_fds=True)
    except OSError as exc:
        print(f'[-] SCRIPT: {exc}')
        return
    finally:
        log_handle.close()
    time.sleep(.5)
    status = process.poll()
    if status is not None:
        print(f'[-] SCRIPT: terminou imediatamente (exit={status}). Log: {log_file}')
    else:
        print(f'[!] SCRIPT: processo {process.pid} ativo; carregamento e inicialização não confirmados. Log: {log_file}')
    input('Enter...')


def screen():
    pid,checks=detect_pid()
    b=backend()
    title('NOVA TOOL','Dragon Crystal')
    print(f' PACKAGE   {PACKAGE}')
    print(f' PID       {pid if pid else "-"}')
    print(f' BACKEND   {b}')
    hr()
    menu_line('A','open / reopen game')
    menu_line('B','backend mode')
    menu_line('G','god mode')
    menu_line('D','diagnostics')
    hr()
    for k,(label,_) in SCRIPTS.items():
        menu_line(k,label)
    hr()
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
            print('[-] Inicialização em lote indisponível: os scripts não confirmam carregamento e inicialização.')
            print('Execute python nova_cli.py doctor e consulte os logs individuais.')
            input('Enter...'); continue
        if c in SCRIPTS:
            run_script(c); continue
        print('Opção inválida.'); time.sleep(1)

if __name__=='__main__':
    main()
