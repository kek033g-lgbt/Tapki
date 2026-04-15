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
    rng = random.Random(seed)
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
            if rng.random() < 0.15:
                walls.add((x, y))
    # Свободные клетки
    free = [
        (x, y)
        for x in range(1, GRID_W - 1)
        for y in range(1, GRID_H - 1)
        if (x, y) not in walls
    ]
    return walls, free


def init_game(seed: int = None) -> GameState:
    """Инициализирует игровое состояние с размещением всех сущностей."""
    if seed is None:
        seed = random.randint(0, 999999)
    walls, free = generate_map(seed)
    rng = random.Random(seed)
    rng.shuffle(free)

    def pop_free():
        return free.pop(0)

    # PMC
    pmc_pos = pop_free()
    pmc = PMC(x=pmc_pos[0], y=pmc_pos[1], next_move=0.0)

    # Тагила
    tag_pos = pop_free()
    cx, cy = GRID_W // 2, GRID_H // 2
    r = 3
    route = (
        [(cx - r + i, cy - r) for i in range(6)] +      # top: left→right
        [(cx + r, cy - r + i) for i in range(1, 6)] +   # right: top→bottom (skip corner)
        [(cx + r - i, cy + r) for i in range(1, 6)] +   # bottom: right→left (skip corner)
        [(cx - r, cy + r - i) for i in range(1, 6)]     # left: bottom→top (skip corner)
    )
    route = [(x, y) for x, y in route if (x, y) not in walls]
    if not route:
        route = [(tag_pos[0], tag_pos[1])]
    tagilla = Tagilla(
        x=tag_pos[0], y=tag_pos[1],
        patrol_route=route,
        next_move=0.0
    )

    # Жетоны
    tokens = []
    for _ in range(TOKEN_COUNT):
        pos = pop_free()
        tokens.append(Token(x=pos[0], y=pos[1]))

    # Статичные скавы
    scavs = []
    for _ in range(STATIC_SCAV_COUNT):
        pos = pop_free()
        scavs.append(Scav(x=pos[0], y=pos[1], wandering=False))

    # Бродячие скавы
    directions = [(1, 0), (-1, 0), (0, 1), (0, -1)]
    for _ in range(WANDER_SCAV_COUNT):
        pos = pop_free()
        dx, dy = rng.choice(directions)
        scavs.append(Scav(
            x=pos[0], y=pos[1], wandering=True,
            dx=dx, dy=dy,
            next_move=0.0,
            next_dir_change=0.0
        ))

    return GameState(
        pmc=pmc,
        tagilla=tagilla,
        scavs=scavs,
        tokens=tokens,
        walls=walls,
        status='playing'
    )


def handle_input(gs: GameState, event_keysym: str):
    """Обновляет направление ЧВК или активирует спринт."""
    if gs.status != 'playing':
        return
    key = event_keysym.lower()
    if key in ('left', 'a'):
        gs.pmc.dx, gs.pmc.dy = -1, 0
    elif key in ('right', 'd'):
        gs.pmc.dx, gs.pmc.dy = 1, 0
    elif key in ('up', 'w'):
        gs.pmc.dx, gs.pmc.dy = 0, -1
    elif key in ('down', 's'):
        gs.pmc.dx, gs.pmc.dy = 0, 1
    elif key in ('shift_l', 'shift_r'):
        now = time.time()
        if not gs.pmc.sprint_active and now >= gs.pmc.sprint_cd_end:
            gs.pmc.sprint_active = True
            gs.pmc.sprint_end = now + SPRINT_DURATION
            gs.pmc.sprint_cd_end = now + SPRINT_DURATION + SPRINT_COOLDOWN


def _move_pmc(gs: GameState):
    """Движение ЧВК, сбор жетонов, управление спринтом."""
    now = time.time()
    pmc = gs.pmc
    # Завершение спринта
    if pmc.sprint_active and now >= pmc.sprint_end:
        pmc.sprint_active = False
    if now < pmc.next_move:
        return
    tick = SPRINT_TICK if pmc.sprint_active else PMC_TICK
    pmc.next_move = now + tick
    nx, ny = pmc.x + pmc.dx, pmc.y + pmc.dy
    static_positions = {(s.x, s.y) for s in gs.scavs if not s.wandering}
    if (nx, ny) not in gs.walls and (nx, ny) not in static_positions:
        pmc.x, pmc.y = nx, ny
        pmc.move_count += 1
        # Сбор жетонов
        for token in gs.tokens:
            if not token.collected and token.x == pmc.x and token.y == pmc.y:
                token.collected = True


def _dist(ax: int, ay: int, bx: int, by: int) -> float:
    """Евклидово расстояние между двумя точками."""
    return ((ax - bx) ** 2 + (ay - by) ** 2) ** 0.5


def _move_tagilla(gs: GameState):
    """Движение Тагилы: патруль или преследование ЧВК."""
    now = time.time()
    t = gs.tagilla
    if now < t.next_move:
        return
    t.next_move = now + TAGILLA_TICK
    pmc = gs.pmc
    dist = _dist(t.x, t.y, pmc.x, pmc.y)
    t.mode = 'chase' if dist <= TAGILLA_CHASE_RADIUS else 'patrol'
    if t.mode == 'chase':
        # Шаг в направлении ЧВК, предпочитаем ось с большей разницей
        dx = 0 if pmc.x == t.x else (1 if pmc.x > t.x else -1)
        dy = 0 if pmc.y == t.y else (1 if pmc.y > t.y else -1)
        if abs(pmc.x - t.x) >= abs(pmc.y - t.y):
            step = (t.x + dx, t.y)
        else:
            step = (t.x, t.y + dy)
        if step not in gs.walls:
            t.x, t.y = step
    else:
        if not t.patrol_route:
            return
        target = t.patrol_route[t.patrol_idx % len(t.patrol_route)]
        if (t.x, t.y) == target:
            t.patrol_idx += 1
            target = t.patrol_route[t.patrol_idx % len(t.patrol_route)]
        dx = 0 if target[0] == t.x else (1 if target[0] > t.x else -1)
        dy = 0 if target[1] == t.y else (1 if target[1] > t.y else -1)
        if abs(target[0] - t.x) >= abs(target[1] - t.y):
            step = (t.x + dx, t.y)
        else:
            step = (t.x, t.y + dy)
        if step not in gs.walls:
            t.x, t.y = step


def _move_scavs(gs: GameState):
    """Движение скавов: статичные остаются, бродячие блуждают и меняют направление."""
    now = time.time()
    directions = [(1, 0), (-1, 0), (0, 1), (0, -1)]
    static_positions = {(s.x, s.y) for s in gs.scavs if not s.wandering}
    for scav in gs.scavs:
        if not scav.wandering:
            continue
        if now >= scav.next_dir_change:
            scav.dx, scav.dy = random.choice(directions)
            scav.next_dir_change = now + SCAV_CHANGE_DIR
        if now < scav.next_move:
            continue
        scav.next_move = now + SCAV_WANDER_TICK
        nx, ny = scav.x + scav.dx, scav.y + scav.dy
        blocked = gs.walls | static_positions
        if (nx, ny) not in blocked:
            scav.x, scav.y = nx, ny
        else:
            scav.dx, scav.dy = random.choice(directions)


def _check_collisions(gs: GameState):
    """Проверка столкновений ЧВК с врагами."""
    if gs.tagilla.x == gs.pmc.x and gs.tagilla.y == gs.pmc.y:
        gs.status = 'lose'
        gs.killer = 'Тагила'
        return
    for scav in gs.scavs:
        if scav.x == gs.pmc.x and scav.y == gs.pmc.y:
            gs.status = 'lose'
            gs.killer = 'Дикий'
            return


def _check_win(gs: GameState):
    """Проверка условия победы — все жетоны собраны."""
    if all(t.collected for t in gs.tokens):
        gs.status = 'win'


def update(gs: GameState):
    """Главная функция тика — вызывается из game loop."""
    if gs.status != 'playing':
        return
    _move_pmc(gs)
    _move_tagilla(gs)
    _move_scavs(gs)
    _check_collisions(gs)
    _check_win(gs)
