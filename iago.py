#Iago predicts the final disc margin from its own self-play

from importlib.resources import files
from math import isfinite
from pathlib import Path

from .patterns import Patterns
from .Model.model import Model
from .Model.search import DEPTH, Search

LAB = Path.home() / "Documents/Codex/Iago-lab"
CHAMPION = Path(__file__).resolve().with_name("iago.npz")
PATTERN_BENCHMARK = LAB / "runs/self-play-01/iago.npz"


def load_checkpoint(path):
    return Patterns.load(path)


def saved_player():
    bundled = files(__package__).joinpath("player.bin")
    if bundled.is_file():
        return Patterns.unpack(bundled.read_bytes())
    try:
        return load_checkpoint(CHAMPION)
    except ModuleNotFoundError as error:
        if error.name != "numpy":
            raise
        return Patterns.read_player(CHAMPION)


class Iago(Search):
    def __init__(self, network=None, depth=DEPTH):
        super().__init__(depth)
        self.network = saved_player() if network is None else network

    @classmethod
    def fresh(cls, depth=DEPTH):
        return cls(Patterns(), depth)

    @classmethod
    def benchmark(cls, depth=DEPTH):
        #Frozen self-play pattern player for direct comparisons
        network = Patterns.load(PATTERN_BENCHMARK)
        if network.games != 98_304:
            raise ValueError("Expected the 98,304-game pattern benchmark")
        return cls(network, depth)

    def get_move(self, model):
        #Return a legal row, column or None on a pass
        if not isinstance(model, Model):
            model = Model(grid=model.grid, player=model.player)
        return super().get_move(model)

    def _score(self, mine: int, theirs: int, side: int) -> float:
        #Disc margin for selfme, the player who started the search
        margin = self.network.predict(mine, theirs)
        if not isfinite(margin):
            raise ValueError("Expected a finite margin")
        margin = max(-64.0, min(64.0, round(margin, 6)))
        return margin if side == self.me else -margin


def choose_move(board, player, moves, *, depth=DEPTH):
    #Select one of the supplied legal moves
    if len(moves) == 0:
        return None
    move = Iago(depth=depth).get_move(Model(grid=board, player=player))
    for option in moves:
        if list(option) == move:
            return option
    raise ValueError("The supplied legal moves disagree with the board")
