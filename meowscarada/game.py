from dataclasses import dataclass, field
from typing import List, Set, Tuple
import random, time

GRID_W = 20
GRID_H = 20
CELL = 32
TOKEN_COUNT = 10
STATIC_SCAV_COUNT = 4
WANDER_SCAV_COUNT = 3
TAGILLA_CHASE_RADIUS = 6

PMC_TICK = 0.15       # seconds per move
SPRINT_TICK = 0.075   # seconds per move while sprinting
SPRINT_DURATION = 2.0
SPRINT_COOLDOWN = 5.0
TAGILLA_TICK = 0.20
SCAV_WANDER_TICK = 0.30
SCAV_CHANGE_DIR = 1.5  # seconds between direction changes


@dataclass
class PMC:
    x: int
    y: int
    dx: int = 0
    dy: int = 0
    sprint_active: bool = False
    sprint_end: float = 0.0
    sprint_cd_end: float = 0.0
    next_move: float = 0.0
    move_count: int = 0


@dataclass
class Token:
    x: int
    y: int
    collected: bool = False


@dataclass
class Scav:
    x: int
    y: int
    wandering: bool = False
    dx: int = 0
    dy: int = 0
    next_move: float = 0.0
    next_dir_change: float = 0.0


@dataclass
class Tagilla:
    x: int
    y: int
    mode: str = 'patrol'   # 'patrol' | 'chase'
    patrol_route: List[Tuple[int,int]] = field(default_factory=list)
    patrol_idx: int = 0
    next_move: float = 0.0


@dataclass
class GameState:
    pmc: PMC = field(default_factory=lambda: PMC(1, 1))
    tagilla: Tagilla = field(default_factory=lambda: Tagilla(10, 10))
    scavs: List[Scav] = field(default_factory=list)
    tokens: List[Token] = field(default_factory=list)
    walls: Set[Tuple[int, int]] = field(default_factory=set)
    status: str = 'playing'   # 'playing' | 'win' | 'lose'
    killer: str = ''          # 'Тагила' | 'Дикий'


def generate_map(seed: int = None):
    """Возвращает (walls: set, free: list) — свободные внутренние клетки."""
    if seed is not None:
        random.seed(seed)
    walls = set()
    # Периметр
    for x in range(GRID_W):
        walls.add((x, 0))
        walls.add((x, GRID_H - 1))
    for y in range(GRID_H):
        walls.add((0, y))
        walls.add((GRID_W - 1, y))
    # Случайные внутренние стены (~15% внутренних клеток)
    for x in range(2, GRID_W - 2):
        for y in range(2, GRID_H - 2):
            if random.random() < 0.15:
                walls.add((x, y))
    # Свободные клетки
    free = [
        (x, y)
        for x in range(1, GRID_W - 1)
        for y in range(1, GRID_H - 1)
        if (x, y) not in walls
    ]
    return walls, free
