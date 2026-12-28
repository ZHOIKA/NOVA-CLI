from __future__ import annotations
from dataclasses import dataclass

@dataclass(frozen=True)
class Game:
    id: str
    name: str
    package: str

GAMES = {
    '1': Game('dragon_crystal', 'Dragon Crystal', 'com.CrystalDev.DragonCrystalArena'),
}

SELECTED = None

def select_game(key: str) -> Game | None:
    global SELECTED
    game = GAMES.get(key)
    if game:
        SELECTED = game
    return game

def current_game() -> Game:
    if SELECTED is None:
        raise RuntimeError('Nenhum jogo selecionado')
    return SELECTED
