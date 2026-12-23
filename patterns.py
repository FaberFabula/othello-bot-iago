#Values for local board patterns at three stages of the game

from array import array
from itertools import product
from operator import itemgetter
from pathlib import Path
import os
import sys
import tempfile

from .Model.model import legal, squares

FORMAT = "iago-selfplay-v1"
BOARD_SIZE = 64
PADDING = BOARD_SIZE


class Patterns:
    def __init__(self, weights=None, games=0):
        if weights is None:
            import numpy as np
            weights = np.zeros((FEATURES, 3))
        self.weights = weights
        self.games = games

    def predict(self, mine: int, theirs: int) -> float:
        #Estimated disc margin for the player to move
        empty = BOARD_SIZE - mine.bit_count() - theirs.bit_count()
        column, progress = phase(empty)
        rows = active(mine, theirs)
        weights = memoryview(self.weights)
        earlier = 0.0
        later = 0.0
        for row in rows:
            earlier += weights[row, column]
            later += weights[row, column + 1]
        return earlier * (1 - progress) + later * progress

    def adjust(self, rows, column, earlier_change, later_change):
        #A repeated pattern contributes once per occurrence
        for row in rows:
            self.weights[row, column] += earlier_change
            self.weights[row, column + 1] += later_change

    def save(self, path):
        import numpy as np
        path = Path(path).expanduser()
        path.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
            temp = Path(stream.name)
        try:
            with temp.open("wb") as stream:
                np.savez_compressed(stream, format=FORMAT, weights=self.weights, games=self.games)
            os.link(temp, path)
        finally:
            temp.unlink(missing_ok=True)
        return path

    @classmethod
    def load(cls, path):
        import numpy as np
        with np.load(Path(path).expanduser(), allow_pickle=False) as data:
            if "format" not in data or str(data["format"]) != FORMAT:
                raise ValueError("Expected an Iago self-play checkpoint")
            weights = data["weights"]
            games = data["games"].item()
            if weights.shape != (FEATURES, 3) or not np.isfinite(weights).all():
                raise ValueError("Invalid pattern weights")
            if type(games) is not int or games < 0:
                raise ValueError("Invalid number of games")
            return cls(weights.astype(float, copy=False), games)

    def packed(self):
        #Little-endian doubles for the standalone player
        if self.games < 1 or not self.weights.any():
            raise ValueError("The player needs trained weights")
        return self.games.to_bytes(8, "little") + self.weights.astype("<f8").tobytes()

    @classmethod
    def read_player(cls, path):
        #Read only the numeric arrays in an Iago checkpoint without NumPy
        from ast import literal_eval
        from zipfile import ZipFile

        def read_array(archive, name, shape, dtype, size):
            with archive.open(name + ".npy") as stream:
                if stream.read(8) != b"\x93NUMPY\x01\x00":
                    raise ValueError("Expected a NumPy 1.0 array")
                length = int.from_bytes(stream.read(2), "little")
                header = literal_eval(stream.read(length).decode("ascii"))
                if header != {"descr": dtype, "fortran_order": False, "shape": shape}:
                    raise ValueError(f"Unexpected {name} layout")
                data = stream.read(size + 1)
                if len(data) != size:
                    raise ValueError(f"Unexpected {name} size")
                return data

        with ZipFile(path) as archive:
            tag = read_array(archive, "format", (), f"<U{len(FORMAT)}", 4 * len(FORMAT))
            if tag.decode("utf-32-le") != FORMAT:
                raise ValueError("Expected an Iago pattern player")
            games = read_array(archive, "games", (), "<i8", 8)
            weights = read_array(archive, "weights", (FEATURES, 3), "<f8", FEATURES * 3 * 8)
        return cls.unpack(games + weights)

    @classmethod
    def unpack(cls, data):
        games = int.from_bytes(data[:8], "little")
        if len(data) != 8 + FEATURES * 3 * 8 or games < 1:
            raise ValueError("Incomplete Iago player")
        numbers = array("d", data[8:])
        if sys.byteorder != "little":
            numbers.byteswap()
        table = memoryview(numbers).cast("B").cast("d", (FEATURES, 3))
        return cls(table, games)


SHAPES = (
    (0, 1, 2, 3, 4, 5, 6, 7),          #Rows
    (8, 9, 10, 11, 12, 13, 14, 15),
    (16, 17, 18, 19, 20, 21, 22, 23),
    (24, 25, 26, 27, 28, 29, 30, 31),
    (0, 9, 18, 27, 36, 45, 54, 63),   #Diagonals
    (1, 10, 19, 28, 37, 46, 55),
    (2, 11, 20, 29, 38, 47),
    (3, 12, 21, 30, 39),
    (0, 1, 2, 8, 9, 10, 16, 17, 18),  #Corner regions
    (0, 1, 2, 3, 8, 9, 10, 11),
)


def orientations(shape):
    #All rotations and reflections of the same squares
    coordinates = [divmod(square, 8) for square in shape]
    reflection = [(col, row) for row, col in coordinates]
    for _ in range(4):
        yield tuple(row * 8 + col for row, col in coordinates)
        yield tuple(row * 8 + col for row, col in reflection)
        coordinates = [(col, 7 - row) for row, col in coordinates]
        reflection = [(col, 7 - row) for row, col in reflection]


#A square can be empty, ours or theirs; the first square is the units digit
PATTERN_NUMBER = {
    digits[::-1]: number
    for number, digits in enumerate(product(range(3), repeat=9))
}
READERS = []
MOVE_START = 0
for shape in SHAPES:
    for positions in orientations(shape):
        padded = positions + (PADDING,) * (9 - len(positions))
        READERS.append((MOVE_START, itemgetter(*padded)))
    MOVE_START += 3 ** len(shape)

#Separate table sections for two move counts (0 to 64) and their difference (-64 to 64)
OPPONENT_START = MOVE_START + 65
DIFFERENCE_START = OPPONENT_START + 65
FEATURES = DIFFERENCE_START + 129


def active(mine, theirs):
    #Table rows used to score a single position, including repeated patterns
    board = [0] * (BOARD_SIZE + 1)
    for square in squares(mine):
        board[square] = 1
    for square in squares(theirs):
        board[square] = 2

    rows = [offset + PATTERN_NUMBER[read(board)] for offset, read in READERS]
    my_moves = legal(mine, theirs).bit_count()
    their_moves = legal(theirs, mine).bit_count()
    rows.append(MOVE_START + my_moves)
    rows.append(OPPONENT_START + their_moves)
    rows.append(DIFFERENCE_START + 64 + my_moves - their_moves)
    return rows


def phase(holes):
    #Column and fraction toward the next column at 52, 30 and 8 empty squares
    if holes >= 30:
        return 0, max(0, 52 - holes) / 22
    return 1, min(22, 30 - holes) / 22
