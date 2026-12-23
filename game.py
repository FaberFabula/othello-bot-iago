#Select a view only when launching a game

from .Controller import Controller
from .Model import BLACK, WHITE, Game
from .View.terminal import COLORS, View
from .iago import Iago


def terminal():
    view = View()
    print("IAGO    Othello    B Black   W White   + Legal move   Q Quit")
    try:
        while True:
            players = {}
            for color, default in [(BLACK, "Human"), (WHITE, "Iago")]:
                choice = view.select_player(color, default)
                if choice == "Human":
                    players[color] = None
                    continue
                while True:
                    text = view.ask(f"{COLORS[color]} depth [{Controller.default_depth}] > ")
                    try:
                        depth = Controller.read_depth(text)
                        break
                    except ValueError:
                        print("Enter a whole number from 1 to 60.")
                players[color] = Iago(depth=depth)
                print(f"{COLORS[color]} uses Iago at depth {depth}")
            Controller(players[BLACK], players[WHITE], view=view).play()
            if view.ask("Play again? [y/N] > ") not in ("Y", "YES"):
                break
    except (EOFError, KeyboardInterrupt):
        print()


def main():
    import sys
    if "--terminal" in sys.argv:
        return terminal()
    try:
        from .View.board import BoardView
    except ModuleNotFoundError as error:
        if error.name not in ("tkinter", "_tkinter"):
            raise
        print("Tkinter is unavailable in this Python. Opening the terminal game.")
        return terminal()

    from .Controller.window import WindowController
    view = BoardView(Controller.default_depth)
    controller = WindowController(view)
    view.run(controller.new_game, controller.click, controller.close)
