# Tarkov Runner — Design Spec
**Date:** 2026-04-15  
**Status:** Approved

---

## Overview

2D grid-based survival game set in the Escape from Tarkov universe. The player controls a PMC who must collect all tokens on the map while evading Tagilla (boss pursuer) and Scavs (obstacles). Built in Python using Tkinter.

---

## Architecture

```
meowscarada/
├── main.py        # Entry point, Tkinter root, game loop via root.after()
├── game.py        # All game logic: state, entities, rules, collision
└── renderer.py    # Canvas rendering based on GameState
```

**Data flow:**
1. `main.py` creates `GameState` and `Renderer`, starts loop via `root.after()`
2. Each tick: `GameState.update()` → updates all entity positions → `Renderer.draw()` → redraws Canvas
3. Key press events → `GameState.handle_input()` → changes direction / activates sprint

---

## Game Field

- Grid: **20×20 cells**, each cell **32×32 px** → window **640×640 px** + HUD strip at bottom
- Walls along perimeter + random internal walls generated at start
- Map seed: random per new game (reproducible via `random.seed`)

---

## Entities

### PMC (Player)
- Movement: Arrow keys or WASD, one cell per tick (~150 ms)
- **Sprint** (Shift): speed ×2 for 2 seconds, cooldown 5 seconds
- Loses on contact with any enemy

### Tagilla (Pursuer)
- **Patrol mode:** walks a rectangular route around the center of the map
- **Chase mode:** triggered when PMC enters 6-cell radius — moves directly toward PMC
- Tick rate: ~200 ms (slightly slower than PMC; sprint lets player escape)

### Scavs (Obstacles) — 7 total
- **4 static:** fixed positions, block movement like walls
- **3 wandering:** change direction randomly every ~1.5 s, tick rate ~300 ms

### Tokens
- **10 tokens** placed randomly on free cells at game start
- Collected by walking over them

---

## Win / Lose Conditions

| Condition | Result |
|-----------|--------|
| All 10 tokens collected | **EXTRACTION SUCCESSFUL** |
| Tagilla or any Scav enters PMC's cell | **ГОЛОВА-ГЛАЗА** |

---

## HUD

Bottom strip below the canvas:

```
Жетоны: 3/10    Спринт: [ГОТОВ]    Тагила: ПАТРУЛЬ
```

Sprint states: `ГОТОВ` / `АКТИВЕН` / `КД 3с`  
Tagilla states: `ПАТРУЛЬ` / `ПРЕСЛЕДОВАНИЕ`

---

## Screens / Game States

| Screen | Content |
|--------|---------|
| **Main menu** | "TARKOV RUNNER" title, "Начать" button, "Выход" button |
| **Game** | Canvas grid + HUD strip |
| **Victory** | "EXTRACTION SUCCESSFUL", move count, "Снова" button |
| **Defeat** | "ГОЛОВА-ГЛАЗА", cause of death (Тагила / Дикий), "Снова" button |

---

## Out of Scope

- Sound (Tkinter has no built-in audio — not worth the complexity)
- Difficulty settings (single fixed difficulty)
- Animations / sprite graphics (colored rectangles on Canvas)
- Save system / leaderboard
