#Othello rules; For search, square A1 is bit 0 and H8 is bit 63

import random
from functools import lru_cache

BLACK, WHITE, EMPTY = 1, -1, 0
FULL = (1 << 64) - 1
INTERIOR = 0x7E7E7E7E7E7E7E7E  #Excludes the A and H files
DIRECTIONS = [(r, c) for r in (-1, 0, 1) for c in (-1, 0, 1) if r or c]


def squares(mask):
    #Yield occupied indices in row-major order
    while mask:
        bit = mask & -mask
        yield bit.bit_length() - 1
        mask ^= bit


def _rays(i):
    for dr, dc in DIRECTIONS:
        r, c = divmod(i, 8)
        line = []
        while 0 <= r+dr < 8 and 0 <= c+dc < 8:
            r, c = r+dr, c+dc
            line.append(1 << (8*r+c))
        if len(line) >= 2:
            yield line


RAYS = [list(_rays(i)) for i in range(64)]


@lru_cache(maxsize=32768)
def legal(mine, theirs):
    #Find empty squares past a connected enemy run in each of eight directions
    moves = 0
    across = theirs & INTERIOR
    for step, enemy in ((1, across), (7, across), (8, theirs), (9, across)):
        #Reach runs of lengths 1, 2, 4, then 6 No legal capture needs more
        f = enemy & (mine << step)
        f |= enemy & (f << step)
        pairs = enemy & (enemy << step)
        f |= pairs & (f << (2*step))
        f |= pairs & (f << (2*step))
        moves |= f << step

        b = enemy & (mine >> step)
        b |= enemy & (b >> step)
        pairs = enemy & (enemy >> step)
        b |= pairs & (b >> (2*step))
        b |= pairs & (b >> (2*step))
        moves |= b >> step
    return moves & (FULL ^ (mine | theirs))


def captures(mine, theirs, i):
    #Return the discs flipped by placing at empty index i
    flips = 0
    for line in RAYS[i]:
        if not theirs & line[0]:
            continue
        run = 0
        for bit in line:
            if bit & theirs:
                run |= bit
            else:
                if bit & mine:
                    flips |= run
                break
    return flips


class Model:
    def __init__(self, n=8, grid=None, player=BLACK):
        if n < 4 or n % 2 or player not in (BLACK, WHITE):
            raise ValueError("Use an even size of at least 4 and a valid color.")
        self.n, self.player = n, player
        if grid is None:
            #Construct a new row each time 0 * n * n would alias the rows
            self.grid = [[EMPTY] * n for _ in range(n)]
            a, b = n // 2 - 1, n // 2
            self.grid[a][a] = self.grid[b][b] = WHITE
            self.grid[a][b] = self.grid[b][a] = BLACK
        else:
            if len(grid) != n or any(len(row) != n for row in grid):
                raise ValueError("Board size mismatch.")
            if any(x not in (BLACK, WHITE, EMPTY) for row in grid for x in row):
                raise ValueError("Invalid disc.")
            self.grid = [list(row) for row in grid]

    def clone(self):
        #Copy only the three state fields Skip setup for this trusted board
        copy = Model.__new__(Model)
        copy.n, copy.player = self.n, self.player
        copy.grid = [row[:] for row in self.grid]
        return copy

    def masks(self, player):
        #Return two 64-bit integers, own discs first
        if self.n != 8:
            raise ValueError("The fast search requires an 8 by 8 board")
        mine = theirs = 0
        for r, row in enumerate(self.grid):
            for c, disc in enumerate(row):
                if disc == player:
                    mine |= 1 << (8*r+c)
                elif disc:
                    theirs |= 1 << (8*r+c)
        return mine, theirs

    def get_flips(self, r, c, player):
        if not (0 <= r < self.n and 0 <= c < self.n) or self.grid[r][c]:
            return []
        if self.n == 8:
            return [divmod(i, 8) for i in squares(captures(*self.masks(player), 8*r+c))]
        flips = []
        for dy, dx in DIRECTIONS:
            line = []
            y, x = r+dy, c+dx
            while 0 <= y < self.n and 0 <= x < self.n and self.grid[y][x] == -player:
                line.append((y, x))
                y, x = y+dy, x+dx
            if 0 <= y < self.n and 0 <= x < self.n and self.grid[y][x] == player:
                flips.extend(line)
        return flips

    def get_valid_moves(self, player):
        if self.n == 8:
            return [[i//8, i%8] for i in squares(legal(*self.masks(player)))]
        return [[r, c] for r in range(self.n) for c in range(self.n)
                if self.get_flips(r, c, player)]

    def play(self, move):
        r, c = move
        flips = self.get_flips(r, c, self.player)
        if not flips:
            raise ValueError("A move must bracket at least one opposing disc.")
        self.grid[r][c] = self.player
        for rr, cc in flips:
            self.grid[rr][cc] = self.player
        self.player = -self.player

    def is_terminal(self):
        return not self.get_valid_moves(BLACK) and not self.get_valid_moves(WHITE)

    def pass_turn(self):
        if self.get_valid_moves(self.player) or not self.get_valid_moves(-self.player):
            raise ValueError("A pass requires only the other side to have moves.")
        self.player = -self.player

    def disc_difference(self, player):
        #Summing +1 and -1 gives Black's lead White sees the opposite sign
        return player * sum(sum(row) for row in self.grid)

    def winner(self):
        if not self.is_terminal():
            return None
        lead = self.disc_difference(BLACK)
        return BLACK if lead > 0 else WHITE if lead < 0 else EMPTY

    @classmethod
    def opening(cls, seed, plies=8):
        #A repeatable sequence of legal moves for lessons and paired matches
        rng = random.Random(seed)
        state = cls()
        for _ in range(plies):
            moves = state.get_valid_moves(state.player)
            if moves:
                state.play(rng.choice(moves))
            elif state.is_terminal():
                break
            else:
                state.pass_turn()
        return state

    def encode(self):
        #128 inputs in row-major order, friendly discs first, then enemy discs
        if self.n != 8:
            raise ValueError("The network expects an 8 by 8 board")
        return [int(piece == side) for side in (self.player, -self.player)
                for row in self.grid for piece in row]

    def symmetries(self):
        #The eight orientations of this position, with the same player to move
        grid = [row[:] for row in self.grid]
        for _ in range(4):
            yield Model(self.n, grid, self.player)
            yield Model(self.n, [row[::-1] for row in grid], self.player)
            grid = [list(row) for row in zip(*grid[::-1])]


class Game(Model):
    def count(self, color: int) -> int:
        total = 0
        for row in self.grid:
            for disc in row:
                if disc == color:
                    total += 1
        return total

    def clone(self):
        return Game(grid=self.grid, player=self.player)

    def moves(self) -> list[list[int]]:
        return self.get_valid_moves(self.player)
