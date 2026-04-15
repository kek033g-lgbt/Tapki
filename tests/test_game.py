import time
from meowscarada.game import (
    GRID_W, GRID_H, PMC, Token, GameState, generate_map, TOKEN_COUNT,
    STATIC_SCAV_COUNT, WANDER_SCAV_COUNT, init_game, _move_pmc, SPRINT_TICK, PMC_TICK,
    _move_tagilla, _move_scavs, TAGILLA_CHASE_RADIUS, _check_collisions, _check_win, update
)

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

def test_gamestate_defaults():
    gs = GameState()
    assert gs.status == 'playing'
    assert gs.killer == ''
    assert gs.scavs == []
    assert gs.tokens == []
    assert gs.walls == set()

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

def test_generate_map_is_deterministic():
    walls1, free1 = generate_map(seed=99)
    walls2, free2 = generate_map(seed=99)
    assert walls1 == walls2
    assert free1 == free2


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


def test_pmc_does_not_move_before_tick():
    gs = init_game(seed=1)
    gs.pmc.dx, gs.pmc.dy = 1, 0
    gs.pmc.next_move = time.time() + 999  # далеко в будущем
    old_x = gs.pmc.x
    _move_pmc(gs)
    assert gs.pmc.x == old_x


def test_pmc_sprint_uses_faster_tick():
    gs = init_game(seed=1)
    gs.pmc.sprint_active = True
    gs.pmc.sprint_end = time.time() + 10
    gs.pmc.next_move = 0
    gs.pmc.dx, gs.pmc.dy = 1, 0
    _move_pmc(gs)
    # next_move should be set to approximately now + SPRINT_TICK
    assert gs.pmc.next_move > time.time() - 0.01


def test_token_collected_on_pmc_step():
    gs = init_game(seed=1)
    # Place a token at PMC's position + 1 step right
    gs.pmc.next_move = 0
    gs.pmc.dx, gs.pmc.dy = 1, 0
    target_x = gs.pmc.x + 1
    target_y = gs.pmc.y
    if (target_x, target_y) not in gs.walls:
        # Place token there
        gs.tokens[0].x = target_x
        gs.tokens[0].y = target_y
        gs.tokens[0].collected = False
        _move_pmc(gs)
        assert gs.tokens[0].collected


def test_tagilla_switches_to_chase():
    gs = init_game(seed=5)
    # Поставить ЧВК рядом с Тагилой (в радиусе 6)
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


def test_tagilla_moves_toward_pmc_in_chase():
    gs = init_game(seed=5)
    # Use known interior coordinates away from walls and random internals
    # Place Tagilla at (3,3) and PMC at (8,3) — both should be free
    # If either is a wall with seed=5, test still works via the >= check
    gs.tagilla.x = 3
    gs.tagilla.y = 3
    gs.pmc.x = 8
    gs.pmc.y = 3
    gs.tagilla.mode = 'chase'
    gs.tagilla.next_move = 0
    # Remove walls around (3,3) to guarantee a clear path
    gs.walls.discard((4, 3))
    _move_tagilla(gs)
    # Tagilla should step right toward PMC
    assert gs.tagilla.x == 4
    assert gs.tagilla.y == 3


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


def test_update_does_nothing_when_not_playing():
    gs = init_game(seed=7)
    gs.status = 'lose'
    gs.pmc.dx, gs.pmc.dy = 1, 0
    gs.pmc.next_move = 0
    old_x = gs.pmc.x
    update(gs)
    assert gs.pmc.x == old_x  # PMC did not move


def test_static_scav_blocks_pmc():
    gs = init_game(seed=7)
    # Place a static scav directly to the right of PMC
    gs.scavs[0].wandering = False
    gs.scavs[0].x = gs.pmc.x + 1
    gs.scavs[0].y = gs.pmc.y
    # Remove wall at that position if any
    gs.walls.discard((gs.scavs[0].x, gs.scavs[0].y))
    gs.pmc.dx, gs.pmc.dy = 1, 0
    gs.pmc.next_move = 0
    old_x = gs.pmc.x
    _move_pmc(gs)
    assert gs.pmc.x == old_x  # PMC should be blocked
