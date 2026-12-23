#Keep the GUI responsive while Iago searches a snapshot of the board

from queue import Empty, SimpleQueue
from threading import Event, Thread

from .controller import Controller
from ..Model import BLACK, WHITE
from ..iago import Iago


class WindowPlayer(Iago):
    def __init__(self, depth, cancelled):
        super().__init__(depth=depth)
        self.cancelled = cancelled

    def _score(self, mine, theirs, side):
        #Only a new game or a closed window cancels a search
        if self.cancelled.is_set():
            raise InterruptedError
        return super()._score(mine, theirs, side)


def search(player, position, results):
    try:
        results.put(player.get_move(position))
    except Exception as error:
        results.put(error)


class WindowController:
    def __init__(self, view):
        self.view = view
        self.cancelled = Event()
        self.match = None
        self.ready = False

    def new_game(self, settings):
        cancelled = Event()
        players = {}
        for side in (BLACK, WHITE):
            name, text = settings[side]
            if name == "Human":
                players[side] = None
                continue
            try:
                depth = Controller.read_depth(text)
            except ValueError:
                self.view.error("Use a whole number from 1 to 60 for Iago’s depth.")
                return
            players[side] = WindowPlayer(depth, cancelled)

        self.cancelled.set()
        self.cancelled = cancelled
        self.match = Controller(players[BLACK], players[WHITE], view=self.view)
        self.advance()

    def click(self, row, column):
        if not self.ready or [row, column] not in self.match.game.moves():
            return
        self.match.apply_move([row, column])
        self.advance()

    def advance(self):
        self.ready = False
        game = self.match.game
        passed = None
        if not game.is_terminal() and not game.moves():
            passed = game.player
            self.match.apply_move(None)
        player = self.match.players[game.player]
        self.view.draw(game, passed, player is not None)
        if game.is_terminal():
            return
        if player is None:
            self.ready = True
            return

        #Read this side's depth before each search Keep the current search uninterrupted
        name, text = self.view.settings()[game.player]
        if name == "Iago":
            try:
                player.depth = Controller.read_depth(text)
            except ValueError:
                self.view.error(f"Invalid depth. Keeping depth {player.depth}.")
                self.view.set_depth(game.player, player.depth)

        #The worker never touches the window or the live game
        results = SimpleQueue()
        worker = Thread(target=search, args=(player, game.clone(), results), daemon=True)
        worker.start()
        cancelled = self.cancelled
        self.view.after(100, lambda: self.poll(results, cancelled))

    def poll(self, results, cancelled):
        if cancelled.is_set():
            return
        try:
            move = results.get_nowait()
        except Empty:
            self.view.after(40, lambda: self.poll(results, cancelled))
            return
        if isinstance(move, Exception):
            self.view.error(str(move))
            return
        self.match.apply_move(move)
        self.advance()

    def close(self):
        self.cancelled.set()
