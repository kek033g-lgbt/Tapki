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

def test_gamestate_defaults():
    gs = GameState()
    assert gs.status == 'playing'
    assert gs.killer == ''
    assert gs.scavs == []
    assert gs.tokens == []
    assert gs.walls == set()
