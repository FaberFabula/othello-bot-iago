#Tk is imported only for the graphical game

import tkinter as tk
from tkinter import messagebox, ttk

from .terminal import COLORS
from ..Model import BLACK, WHITE

GREEN = "#008c68"
LINE = "#00392d"
DISC = {BLACK: "#101c1b", WHITE: "#f7fffc"}
CELL = 58
SIZE = CELL * 8


class BoardView:
    def __init__(self, default_depth):
        self.root = tk.Tk()
        self.root.title("Iago  ·  Othello")
        self.root.resizable(False, False)
        panel = ttk.Frame(self.root, padding=16)
        panel.pack()
        self.players = {}
        self.depths = {}
        for column, side in enumerate((BLACK, WHITE)):
            controls = ttk.Frame(panel)
            controls.grid(row=0, column=column, sticky="w" if side == BLACK else "e")
            ttk.Label(controls, text=COLORS[side], font=("Helvetica", 13, "bold")).grid(
                row=0, column=0, sticky="w", pady=(0, 4))
            ttk.Label(controls, text="Depth").grid(row=0, column=1, pady=(0, 4))
            player = ttk.Combobox(controls, values=("Human", "Iago"), width=9, state="readonly")
            player.set("Human" if side == BLACK else "Iago")
            player.grid(row=1, column=0, padx=(0, 8))
            depth = ttk.Entry(controls, width=4, justify="center")
            depth.insert(0, str(default_depth))
            depth.grid(row=1, column=1)
            self.players[side] = player
            self.depths[side] = depth
            player.bind("<<ComboboxSelected>>", self.update_inputs)
        self.update_inputs()

        self.board = tk.Canvas(panel, width=SIZE, height=SIZE, background=GREEN,
                               highlightthickness=1, highlightbackground=LINE)
        self.board.grid(row=1, column=0, columnspan=2, pady=(14, 12))
        self.score = ttk.Label(panel, font=("Helvetica", 14, "bold"))
        self.score.grid(row=2, column=0, sticky="w")
        self.status = ttk.Label(panel)
        self.status.grid(row=3, column=0, columnspan=2, sticky="w", pady=(4, 0))
        self.restart = ttk.Button(panel, text="New game")
        self.restart.grid(row=2, column=1, sticky="e")

    def update_inputs(self, event=None):
        for side, player in self.players.items():
            state = "normal" if player.get() == "Iago" else "disabled"
            self.depths[side].configure(state=state)

    def set_depth(self, side, depth):
        entry = self.depths[side]
        entry.delete(0, "end")
        entry.insert(0, str(depth))

    def settings(self):
        return {side: (player.get(), self.depths[side].get())
                for side, player in self.players.items()}

    def run(self, new_game, click, close):
        def start():
            new_game(self.settings())

        def stop():
            close()
            self.root.destroy()

        self.root.protocol("WM_DELETE_WINDOW", stop)
        self.restart.configure(command=start)
        for entry in self.depths.values():
            entry.bind("<Return>", lambda event: self.board.focus_set())
        self.board.bind("<Button-1>", lambda event: click((event.y-1)//CELL, (event.x-1)//CELL))
        start()
        self.root.mainloop()

    def after(self, delay, callback):
        self.root.after(delay, callback)

    def error(self, message):
        messagebox.showerror("Iago", message, parent=self.root)

    def circle(self, x, y, radius, color, outline="", tag=""):
        self.board.create_oval(x-radius, y-radius, x+radius, y+radius,
                               fill=color, outline=outline, tags=tag)

    def draw(self, game, passed, thinking):
        self.board.delete("all")
        for i in range(1, 8):
            line = CELL * i
            self.board.create_line(line, 0, line, SIZE, fill=LINE)
            self.board.create_line(0, line, SIZE, line, fill=LINE)
        for x in (2, 6):
            for y in (2, 6):
                self.circle(x*CELL, y*CELL, 3, "#102a22")

        legal = game.moves()
        for row, discs in enumerate(game.grid):
            for col, disc in enumerate(discs):
                x = col * CELL + CELL // 2
                y = row * CELL + CELL // 2
                if disc:
                    self.circle(x, y, CELL//2 - 4, DISC[disc], LINE, "disc")
                elif [row, col] in legal:
                    self.circle(x, y, 6, "#b1bdbb", tag="legal")

        self.score.configure(text=f"Black  {game.count(BLACK)}     White  {game.count(WHITE)}")
        if game.is_terminal():
            winner = game.winner()
            message = f"{COLORS[winner]} wins" if winner else "Draw"
        else:
            message = f"{COLORS[game.player]} to move"
            if thinking:
                message += "  ·  Iago is thinking…"
            if passed is not None:
                message = f"{COLORS[passed]} passes  ·  " + message
        self.status.configure(text=message)
