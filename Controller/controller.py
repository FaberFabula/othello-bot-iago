from ..Model import BLACK, WHITE, Game
from ..Model.search import DEPTH


class Controller:
    #An agent has get_move(position) None denotes a human with a view

    default_depth = DEPTH

    @classmethod
    def read_depth(cls, text):
        if not text.strip():
            return cls.default_depth
        depth = int(text)
        if not 1 <= depth <= 60:
            raise ValueError("Depth must be between 1 and 60")
        return depth

    def __init__(self, black, white, *, game=None, view=None):
        if view is None and (black is None or white is None):
            raise ValueError("A human player needs a view")
        self.game = Game() if game is None else Game(grid=game.grid, player=game.player)
        self.players = {BLACK: black, WHITE: white}
        self.view = view

    def take_turn(self) -> list[int] | None:
        #One legal placement or a forced pass Returns the chosen move
        if self.game.is_terminal():
            raise RuntimeError("The game is over")
        move = self.choose_move()
        return self.apply_move(move)

    def apply_move(self, move):
        #Validate before updating the live position, including asynchronous moves
        if self.game.is_terminal():
            raise RuntimeError("The game is over")
        if move is None and not self.game.moves():
            self.game.pass_turn()
            return None
        move = self.validate(move)
        self.game.play(move)
        return move

    def choose_move(self) -> list[int] | None:
        legal = self.game.moves()
        if not legal:
            return None
        player = self.players[self.game.player]
        position = self.game.clone()
        if player is None:
            move = self.view.human_move(position)
        else:
            move = player.get_move(position)
        return move

    def validate(self, move):
        legal = self.game.moves()
        if isinstance(move, tuple):
            move = list(move)
        valid_pair = isinstance(move, list) and len(move) == 2
        if not valid_pair or any(type(index) is not int for index in move) or move not in legal:
            color = "Black" if self.game.player == BLACK else "White"
            raise ValueError(f"Illegal move from {color}: {move!r}")
        return move

    def play(self) -> Game:
        if self.view is not None:
            self.view.draw(self.game)
        while not self.game.is_terminal():
            color = self.game.player
            move = self.take_turn()
            if self.view is not None:
                self.view.announce(color, move)
                self.view.draw(self.game)
        if self.view is not None:
            self.view.result(self.game)
        return self.game
