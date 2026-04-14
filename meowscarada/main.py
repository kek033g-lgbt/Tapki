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
        self._after_id = None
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
        self.renderer = None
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
        if self._after_id is not None:
            self.root.after_cancel(self._after_id)
            self._after_id = None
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
        self._after_id = self.root.after(TICK_MS, self._loop)


def main():
    root = tk.Tk()
    App(root)
    root.mainloop()


if __name__ == '__main__':
    main()
