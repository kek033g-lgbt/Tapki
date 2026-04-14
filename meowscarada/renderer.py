import tkinter as tk
import time
from meowscarada.game import (
    GameState, GRID_W, GRID_H, CELL,
    SPRINT_DURATION, SPRINT_COOLDOWN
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
