from meowscarada.game import (
    GRID_W, GRID_H, PMC, Token, GameState, generate_map, TOKEN_COUNT,
    STATIC_SCAV_COUNT, WANDER_SCAV_COUNT, init_game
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
