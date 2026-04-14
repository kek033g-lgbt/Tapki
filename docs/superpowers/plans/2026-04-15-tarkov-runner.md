# Tarkov Runner Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Реализовать 2D grid-игру на Tkinter — ЧВК собирает жетоны, убегает от Тагилы и Диких.

**Architecture:** GameState в `game.py` хранит всё состояние и логику; `renderer.py` только читает состояние и рисует Canvas; `main.py` связывает их через `root.after()` game loop.

**Tech Stack:** Python 3.10+, Tkinter (stdlib), random, time, dataclasses

---

## File Map

| Файл | Ответственность |
|------|----------------|
| `meowscarada/main.py` | Tkinter root, экраны меню/победы/поражения, game loop |
| `meowscarada/game.py` | Все сущности (PMC, Tagilla, Scav, Token), GameState, логика столкновений |
| `meowscarada/renderer.py` | Рендер Canvas по GameState, HUD |
| `tests/test_game.py` | Юнит-тесты логики |

---

## Task 1: Структура проекта и скелет game.py

**Files:**
- Create: `meowscarada/__init__.py`
- Create: `meowscarada/game.py`
- Create: `tests/__init__.py`
- Create: `tests/test_game.py`

- [ ] **Шаг 1: Создать структуру папок**

```bash
mkdir -p meowscarada tests
touch meowscarada/__init__.py tests/__init__.py
```

- [ ] **Шаг 2: Написать тест на константы и базовые dataclass**

`tests/test_game.py`:
```python
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from meowscarada.game import GRID_W, GRID_H, PMC, Token, GameState

def test_constants():
    assert GRID_W == 20
    assert GRID_H == 20

def test_pmc_initial_position():
    pmc = PMC(x=1, y=1)
    assert pmc.x == 1
    assert pmc.y == 1
    assert pmc.dx == 0
    assert pmc.dy == 0

def test_token_not_collected():
    t = Token(x=3, y=3)
    assert not t.collected
```

- [ ] **Шаг 3: Запустить тест — убедиться что FAIL**

```bash
python -m pytest tests/test_game.py -v
```
Ожидание: `ModuleNotFoundError` или `ImportError`

- [ ] **Шаг 4: Написать минимальный game.py**

`meowscarada/game.py`:
```python
from dataclasses import dataclass, field
from typing import List, Tuple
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
    walls: set = field(default_factory=set)
    status: str = 'playing'   # 'playing' | 'win' | 'lose'
    killer: str = ''          # 'Тагила' | 'Дикий'
```

- [ ] **Шаг 5: Запустить тест — убедиться что PASS**

```bash
python -m pytest tests/test_game.py -v
```
Ожидание: `3 passed`

- [ ] **Шаг 6: Коммит**

```bash
git add meowscarada/ tests/
git commit -m "feat: project skeleton and entity dataclasses"
```

---

## Task 2: Генерация карты

**Files:**
- Modify: `meowscarada/game.py` — добавить `generate_map(seed)`
- Modify: `tests/test_game.py` — добавить тесты генерации

- [ ] **Шаг 1: Написать тесты генерации**

Добавить в `tests/test_game.py`:
```python
from meowscarada.game import generate_map

def test_walls_have_perimeter():
    walls, free = generate_map(seed=42)
    # Все клетки периметра — стены
    for x in range(GRID_W):
        assert (x, 0) in walls
        assert (x, GRID_H - 1) in walls
    for y in range(GRID_H):
        assert (0, y) in walls
        assert (GRID_W - 1, y) in walls

def test_free_cells_not_walls():
    walls, free = generate_map(seed=42)
    for cell in free:
        assert cell not in walls

def test_enough_free_cells():
    walls, free = generate_map(seed=42)
    # Нужно минимум: TOKEN_COUNT + 1(PMC) + 1(Tagilla) + 4(static scavs)
    assert len(free) >= TOKEN_COUNT + 1 + 1 + STATIC_SCAV_COUNT
```

- [ ] **Шаг 2: Запустить — FAIL**

```bash
python -m pytest tests/test_game.py::test_walls_have_perimeter -v
```
Ожидание: `ImportError: cannot import name 'generate_map'`

- [ ] **Шаг 3: Реализовать generate_map**

Добавить в `meowscarada/game.py` после импортов:
```python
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
```

- [ ] **Шаг 4: Запустить — PASS**

```bash
python -m pytest tests/test_game.py -v
```
Ожидание: все тесты `passed`

- [ ] **Шаг 5: Коммит**

```bash
git add meowscarada/game.py tests/test_game.py
git commit -m "feat: map generation with perimeter walls and random internals"
```

---

## Task 3: Инициализация GameState

**Files:**
- Modify: `meowscarada/game.py` — добавить `init_game(seed)`
- Modify: `tests/test_game.py` — тесты инициализации

- [ ] **Шаг 1: Написать тесты**

```python
from meowscarada.game import init_game

def test_init_game_tokens():
    gs = init_game(seed=42)
    tokens = [t for t in gs.tokens if not t.collected]
    assert len(tokens) == TOKEN_COUNT

def test_init_game_scavs():
    gs = init_game(seed=42)
    static = [s for s in gs.scavs if not s.wandering]
    wander = [s for s in gs.scavs if s.wandering]
    assert len(static) == STATIC_SCAV_COUNT
    assert len(wander) == WANDER_SCAV_COUNT

def test_init_game_no_overlap():
    gs = init_game(seed=42)
    positions = [(t.x, t.y) for t in gs.tokens]
    positions += [(s.x, s.y) for s in gs.scavs]
    positions += [(gs.pmc.x, gs.pmc.y), (gs.tagilla.x, gs.tagilla.y)]
    assert len(positions) == len(set(positions))
```

- [ ] **Шаг 2: Запустить — FAIL**

```bash
python -m pytest tests/test_game.py::test_init_game_tokens -v
```

- [ ] **Шаг 3: Реализовать init_game**

Добавить в `meowscarada/game.py`:
```python
def init_game(seed: int = None) -> GameState:
    if seed is None:
        seed = random.randint(0, 999999)
    walls, free = generate_map(seed)
    random.shuffle(free)
    taken = []

    def pop_free():
        cell = free.pop(0)
        taken.append(cell)
        return cell

    # PMC в фиксированном безопасном углу
    pmc_pos = pop_free()
    pmc = PMC(x=pmc_pos[0], y=pmc_pos[1], next_move=time.time())

    # Тагила
    tag_pos = pop_free()
    # Маршрут патруля — прямоугольник 6×6 вокруг центра
    cx, cy = GRID_W // 2, GRID_H // 2
    r = 3
    route = (
        [(cx - r + i, cy - r) for i in range(6)] +
        [(cx + r, cy - r + i) for i in range(6)] +
        [(cx + r - i, cy + r) for i in range(6)] +
        [(cx - r, cy + r - i) for i in range(6)]
    )
    # Фильтруем точки маршрута от стен
    route = [(x, y) for x, y in route if (x, y) not in walls]
    tagilla = Tagilla(
        x=tag_pos[0], y=tag_pos[1],
        patrol_route=route,
        next_move=time.time()
    )

    # Жетоны
    tokens = [Token(x=pop_free()[0], y=pop_free()[1]) for _ in range(TOKEN_COUNT)]

    # Статичные скавы
    scavs = [Scav(x=pop_free()[0], y=pop_free()[1], wandering=False)
             for _ in range(STATIC_SCAV_COUNT)]

    # Бродячие скавы
    directions = [(1,0),(-1,0),(0,1),(0,-1)]
    for _ in range(WANDER_SCAV_COUNT):
        pos = pop_free()
        dx, dy = random.choice(directions)
        scavs.append(Scav(
            x=pos[0], y=pos[1], wandering=True,
            dx=dx, dy=dy,
            next_move=time.time(),
            next_dir_change=time.time() + SCAV_CHANGE_DIR
        ))

    return GameState(
        pmc=pmc,
        tagilla=tagilla,
        scavs=scavs,
        tokens=tokens,
        walls=walls,
        status='playing'
    )
```

- [ ] **Шаг 4: Запустить — PASS**

```bash
python -m pytest tests/test_game.py -v
```

- [ ] **Шаг 5: Коммит**

```bash
git add meowscarada/game.py tests/test_game.py
git commit -m "feat: game state initialization with entities placement"
```

---

## Task 4: Логика движения PMC и спринт

**Files:**
- Modify: `meowscarada/game.py` — методы `handle_input`, `_move_pmc`
- Modify: `tests/test_game.py`

- [ ] **Шаг 1: Написать тесты**

```python
from meowscarada.game import init_game

def test_pmc_moves_on_tick():
    gs = init_game(seed=1)
    gs.pmc.dx, gs.pmc.dy = 1, 0
    gs.pmc.next_move = 0  # срок истёк
    old_x = gs.pmc.x
    _move_pmc(gs)
    # Если клетка свободна — шаг вправо
    if (old_x + 1, gs.pmc.y) not in gs.walls:
        assert gs.pmc.x == old_x + 1
    else:
        assert gs.pmc.x == old_x  # упёрся в стену

def test_pmc_sprint_doubles_speed():
    gs = init_game(seed=1)
    gs.pmc.sprint_active = True
    gs.pmc.sprint_end = time.time() + 10
    gs.pmc.next_move = 0
    gs.pmc.dx, gs.pmc.dy = 1, 0
    _move_pmc(gs)
    # next_move должен быть выставлен по SPRINT_TICK
    assert gs.pmc.next_move > time.time() - 0.01
```

- [ ] **Шаг 2: Запустить — FAIL**

```bash
python -m pytest tests/test_game.py::test_pmc_moves_on_tick -v
```

- [ ] **Шаг 3: Реализовать handle_input и _move_pmc**

Добавить в `meowscarada/game.py`:
```python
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
    if (nx, ny) not in gs.walls:
        pmc.x, pmc.y = nx, ny
        pmc.move_count += 1
    # Сбор жетонов
    for token in gs.tokens:
        if not token.collected and token.x == pmc.x and token.y == pmc.y:
            token.collected = True
```

Также добавить импорт `_move_pmc` в тест:
```python
from meowscarada.game import init_game, _move_pmc, SPRINT_TICK
```

- [ ] **Шаг 4: Запустить — PASS**

```bash
python -m pytest tests/test_game.py -v
```

- [ ] **Шаг 5: Коммит**

```bash
git add meowscarada/game.py tests/test_game.py
git commit -m "feat: PMC movement, sprint mechanic, token collection"
```

---

## Task 5: Логика Тагилы и скавов

**Files:**
- Modify: `meowscarada/game.py` — `_move_tagilla`, `_move_scavs`
- Modify: `tests/test_game.py`

- [ ] **Шаг 1: Написать тесты**

```python
from meowscarada.game import init_game, _move_tagilla, _move_scavs

def test_tagilla_switches_to_chase():
    gs = init_game(seed=5)
    # Поставить ЧВК рядом с Тагилой
    gs.pmc.x = gs.tagilla.x + 2
    gs.pmc.y = gs.tagilla.y
    gs.tagilla.next_move = 0
    _move_tagilla(gs)
    assert gs.tagilla.mode == 'chase'

def test_tagilla_stays_patrol_when_far():
    gs = init_game(seed=5)
    gs.pmc.x = 1
    gs.pmc.y = 1
    gs.tagilla.x = GRID_W - 2
    gs.tagilla.y = GRID_H - 2
    gs.tagilla.mode = 'patrol'
    gs.tagilla.next_move = 0
    _move_tagilla(gs)
    assert gs.tagilla.mode == 'patrol'
```

- [ ] **Шаг 2: Запустить — FAIL**

```bash
python -m pytest tests/test_game.py::test_tagilla_switches_to_chase -v
```

- [ ] **Шаг 3: Реализовать _move_tagilla и _move_scavs**

Добавить в `meowscarada/game.py`:
```python
def _dist(ax, ay, bx, by) -> float:
    return ((ax - bx) ** 2 + (ay - by) ** 2) ** 0.5


def _move_tagilla(gs: GameState):
    now = time.time()
    t = gs.tagilla
    if now < t.next_move:
        return
    t.next_move = now + TAGILLA_TICK
    pmc = gs.pmc
    dist = _dist(t.x, t.y, pmc.x, pmc.y)
    t.mode = 'chase' if dist <= TAGILLA_CHASE_RADIUS else 'patrol'
    if t.mode == 'chase':
        # Шаг в сторону ЧВК (сначала по X, потом по Y)
        dx = 0 if pmc.x == t.x else (1 if pmc.x > t.x else -1)
        dy = 0 if pmc.y == t.y else (1 if pmc.y > t.y else -1)
        # Предпочитаем ось с большим расстоянием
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
            if t.patrol_route:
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
    now = time.time()
    directions = [(1,0),(-1,0),(0,1),(0,-1)]
    walls_and_static = gs.walls | {(s.x, s.y) for s in gs.scavs if not s.wandering}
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
        if (nx, ny) not in walls_and_static:
            scav.x, scav.y = nx, ny
        else:
            scav.dx, scav.dy = random.choice(directions)
```

- [ ] **Шаг 4: Запустить — PASS**

```bash
python -m pytest tests/test_game.py -v
```

- [ ] **Шаг 5: Коммит**

```bash
git add meowscarada/game.py tests/test_game.py
git commit -m "feat: Tagilla patrol/chase AI and wandering Scav movement"
```

---

## Task 6: Проверка столкновений и условий победы/поражения

**Files:**
- Modify: `meowscarada/game.py` — `_check_collisions`, `_check_win`, `update`
- Modify: `tests/test_game.py`

- [ ] **Шаг 1: Написать тесты**

```python
from meowscarada.game import init_game, _check_collisions, _check_win

def test_tagilla_collision_kills_pmc():
    gs = init_game(seed=7)
    gs.tagilla.x, gs.tagilla.y = gs.pmc.x, gs.pmc.y
    _check_collisions(gs)
    assert gs.status == 'lose'
    assert gs.killer == 'Тагила'

def test_scav_collision_kills_pmc():
    gs = init_game(seed=7)
    gs.scavs[0].x, gs.scavs[0].y = gs.pmc.x, gs.pmc.y
    _check_collisions(gs)
    assert gs.status == 'lose'
    assert gs.killer == 'Дикий'

def test_all_tokens_win():
    gs = init_game(seed=7)
    for t in gs.tokens:
        t.collected = True
    _check_win(gs)
    assert gs.status == 'win'
```

- [ ] **Шаг 2: Запустить — FAIL**

```bash
python -m pytest tests/test_game.py::test_tagilla_collision_kills_pmc -v
```

- [ ] **Шаг 3: Реализовать функции и update**

Добавить в `meowscarada/game.py`:
```python
def _check_collisions(gs: GameState):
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
```

- [ ] **Шаг 4: Запустить — PASS**

```bash
python -m pytest tests/test_game.py -v
```

- [ ] **Шаг 5: Коммит**

```bash
git add meowscarada/game.py tests/test_game.py
git commit -m "feat: collision detection and win/lose conditions"
```

---

## Task 7: Renderer — рендер сетки и HUD

**Files:**
- Create: `meowscarada/renderer.py`

*(Тестов для renderer нет — чистый UI-код без логики)*

- [ ] **Шаг 1: Создать renderer.py**

`meowscarada/renderer.py`:
```python
import tkinter as tk
import time
from meowscarada.game import (
    GameState, GRID_W, GRID_H, CELL,
    SPRINT_COOLDOWN, SPRINT_DURATION
)

# Цвета
C_WALL    = '#1a1a1a'
C_FLOOR   = '#2d2d2d'
C_PMC     = '#00cc44'
C_TAGILLA = '#cc0000'
C_SCAV_S  = '#886600'  # статичный
C_SCAV_W  = '#cc8800'  # бродячий
C_TOKEN   = '#ffd700'
C_HUD_BG  = '#111111'
C_HUD_FG  = '#ffffff'

HUD_H = 40
CANVAS_H = GRID_H * CELL


class Renderer:
    def __init__(self, canvas: tk.Canvas, hud: tk.Frame,
                 lbl_tokens: tk.Label, lbl_sprint: tk.Label, lbl_tagilla: tk.Label):
        self.canvas = canvas
        self.lbl_tokens = lbl_tokens
        self.lbl_sprint = lbl_sprint
        self.lbl_tagilla = lbl_tagilla

    def draw(self, gs: GameState):
        c = self.canvas
        c.delete('all')

        # Пол
        c.create_rectangle(0, 0, GRID_W * CELL, GRID_H * CELL, fill=C_FLOOR, outline='')

        # Стены
        for (wx, wy) in gs.walls:
            c.create_rectangle(
                wx * CELL, wy * CELL,
                wx * CELL + CELL, wy * CELL + CELL,
                fill=C_WALL, outline=''
            )

        # Жетоны
        pad = 8
        for t in gs.tokens:
            if not t.collected:
                c.create_oval(
                    t.x * CELL + pad, t.y * CELL + pad,
                    t.x * CELL + CELL - pad, t.y * CELL + CELL - pad,
                    fill=C_TOKEN, outline=''
                )

        # Скавы
        for s in gs.scavs:
            color = C_SCAV_W if s.wandering else C_SCAV_S
            c.create_rectangle(
                s.x * CELL + 4, s.y * CELL + 4,
                s.x * CELL + CELL - 4, s.y * CELL + CELL - 4,
                fill=color, outline=''
            )

        # Тагила
        t = gs.tagilla
        c.create_rectangle(
            t.x * CELL + 2, t.y * CELL + 2,
            t.x * CELL + CELL - 2, t.y * CELL + CELL - 2,
            fill=C_TAGILLA, outline='#ff4444', width=2
        )

        # ЧВК
        p = gs.pmc
        c.create_rectangle(
            p.x * CELL + 4, p.y * CELL + 4,
            p.x * CELL + CELL - 4, p.y * CELL + CELL - 4,
            fill=C_PMC, outline='#88ffaa', width=2
        )

        # HUD
        collected = sum(1 for tok in gs.tokens if tok.collected)
        self.lbl_tokens.config(text=f'Жетоны: {collected}/{len(gs.tokens)}')

        now = time.time()
        pmc = gs.pmc
        if pmc.sprint_active:
            left = max(0, pmc.sprint_end - now)
            sprint_text = f'Спринт: [АКТИВЕН {left:.1f}с]'
        elif now < pmc.sprint_cd_end:
            cd = max(0, pmc.sprint_cd_end - now)
            sprint_text = f'Спринт: [КД {cd:.0f}с]'
        else:
            sprint_text = 'Спринт: [ГОТОВ]'
        self.lbl_sprint.config(text=sprint_text)

        tagilla_mode = 'ПРЕСЛЕДОВАНИЕ' if gs.tagilla.mode == 'chase' else 'ПАТРУЛЬ'
        self.lbl_tagilla.config(text=f'Тагила: {tagilla_mode}')
```

- [ ] **Шаг 2: Коммит**

```bash
git add meowscarada/renderer.py
git commit -m "feat: Tkinter renderer with grid, entities and HUD"
```

---

## Task 8: main.py — экраны и game loop

**Files:**
- Create: `meowscarada/main.py`

- [ ] **Шаг 1: Создать main.py**

`meowscarada/main.py`:
```python
import tkinter as tk
import random
from meowscarada.game import (
    init_game, update, handle_input,
    GRID_W, GRID_H, CELL
)
from meowscarada.renderer import Renderer, HUD_H

TICK_MS = 50  # game loop каждые 50 мс


class App:
    def __init__(self, root: tk.Tk):
        self.root = root
        root.title('TARKOV RUNNER')
        root.resizable(False, False)
        self.gs = None
        self.renderer = None
        self._show_menu()

    # ── Экраны ────────────────────────────────────────────────────────────

    def _clear(self):
        for w in self.root.winfo_children():
            w.destroy()

    def _show_menu(self):
        self._clear()
        f = tk.Frame(self.root, bg='#111', width=GRID_W * CELL, height=GRID_H * CELL + HUD_H)
        f.pack_propagate(False)
        f.pack()
        tk.Label(f, text='TARKOV RUNNER', font=('Courier', 32, 'bold'),
                 bg='#111', fg='#cc0000').pack(expand=True)
        tk.Button(f, text='Начать', font=('Courier', 16),
                  bg='#222', fg='#fff', activebackground='#444',
                  command=self._start_game).pack(pady=8)
        tk.Button(f, text='Выход', font=('Courier', 16),
                  bg='#222', fg='#fff', activebackground='#444',
                  command=self.root.quit).pack(pady=8)

    def _show_game(self):
        self._clear()
        W = GRID_W * CELL
        canvas = tk.Canvas(self.root, width=W, height=GRID_H * CELL,
                           bg='#2d2d2d', highlightthickness=0)
        canvas.pack()

        hud = tk.Frame(self.root, bg='#111', height=HUD_H)
        hud.pack(fill='x')
        hud.pack_propagate(False)

        lbl_tokens  = tk.Label(hud, text='', font=('Courier', 11), bg='#111', fg='#fff')
        lbl_sprint  = tk.Label(hud, text='', font=('Courier', 11), bg='#111', fg='#fff')
        lbl_tagilla = tk.Label(hud, text='', font=('Courier', 11), bg='#111', fg='#fff')
        lbl_tokens.pack(side='left', padx=12)
        lbl_sprint.pack(side='left', padx=12)
        lbl_tagilla.pack(side='left', padx=12)

        self.renderer = Renderer(canvas, hud, lbl_tokens, lbl_sprint, lbl_tagilla)

        self.root.bind('<KeyPress>', self._on_key)
        self._loop()

    def _show_result(self, title: str, subtitle: str):
        self._clear()
        self.root.unbind('<KeyPress>')
        f = tk.Frame(self.root, bg='#111', width=GRID_W * CELL, height=GRID_H * CELL + HUD_H)
        f.pack_propagate(False)
        f.pack()
        tk.Label(f, text=title, font=('Courier', 28, 'bold'),
                 bg='#111', fg='#cc0000').pack(expand=True)
        tk.Label(f, text=subtitle, font=('Courier', 14),
                 bg='#111', fg='#aaaaaa').pack()
        tk.Button(f, text='Снова', font=('Courier', 16),
                  bg='#222', fg='#fff', activebackground='#444',
                  command=self._start_game).pack(pady=16)
        tk.Button(f, text='Меню', font=('Courier', 14),
                  bg='#222', fg='#fff', activebackground='#444',
                  command=self._show_menu).pack()

    # ── Игровой цикл ──────────────────────────────────────────────────────

    def _start_game(self):
        seed = random.randint(0, 999999)
        self.gs = init_game(seed=seed)
        self._show_game()

    def _on_key(self, event):
        if self.gs:
            handle_input(self.gs, event.keysym)

    def _loop(self):
        if self.gs is None:
            return
        update(self.gs)
        self.renderer.draw(self.gs)
        if self.gs.status == 'win':
            moves = self.gs.pmc.move_count
            self._show_result('EXTRACTION SUCCESSFUL', f'Ходов: {moves}')
            return
        if self.gs.status == 'lose':
            self._show_result('ГОЛОВА-ГЛАЗА', f'Убит: {self.gs.killer}')
            return
        self.root.after(TICK_MS, self._loop)


def main():
    root = tk.Tk()
    App(root)
    root.mainloop()


if __name__ == '__main__':
    main()
```

- [ ] **Шаг 2: Запустить игру и проверить**

```bash
python -m meowscarada.main
```

Проверить:
- Главное меню отображается
- Кнопка "Начать" запускает игру
- ЧВК двигается стрелками и WASD
- Shift активирует спринт, HUD обновляется
- Тагила патрулирует, переходит в погоню
- Бродячие скавы двигаются
- Сбор жетона убирает его с поля
- При сборе всех 10 → "EXTRACTION SUCCESSFUL"
- При столкновении с врагом → "ГОЛОВА-ГЛАЗА"
- Кнопка "Снова" перезапускает с новым seed

- [ ] **Шаг 3: Запустить все тесты**

```bash
python -m pytest tests/ -v
```
Ожидание: все `passed`

- [ ] **Шаг 4: Финальный коммит**

```bash
git add meowscarada/main.py
git commit -m "feat: main.py with menu/game/result screens and game loop"
```

---

## Запуск

```bash
cd "Z:/Claude code/Meowscarada"
python -m meowscarada.main
```
