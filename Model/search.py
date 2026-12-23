#Shared full-depth Othello search Each player supplies its own leaf evaluation

from abc import ABC, abstractmethod

from .model import Model, captures, legal, squares

DEPTH = 6  #Target placement depth Forced passes cost no ply
ENDGAME = 8  #Search to the end with at most eight vacant squares
WIN = 12345      #Keep every estimate strictly inside the true win range
INF = float("inf")  #A bound larger than any score -INF is the opposite


class Search(ABC):
    def __init__(self, depth=DEPTH):
        if type(depth) is not int or depth < 1:
            raise ValueError("Use a positive integer search depth")
        self.me = 1
        self.depth = depth
        self.visits = 0
        self.hints = {}
        self.killers = {}
        self.completed = 0
        self.last_score = None
        self.cache = {}

    @abstractmethod
    def _score(self, mine, theirs, side):
        #Return the leaf score from the root player's perspective
        ...

    def evaluate(self, state):
        return self._score(*state.masks(state.player), state.player)

    def outcome(self, state):
        return self._terminal(state.disc_difference(self.me))

    @staticmethod
    def _terminal(lead):
        return WIN+lead if lead > 0 else lead-WIN if lead < 0 else 0

    def _ordered(self, moves, preferred, depth, side):
        killer = self.killers.get((depth, side))
        return sorted(squares(moves), key=lambda i: (i == preferred, i == killer), reverse=True)

    def _search(self, mine, theirs, side, depth, alpha, beta, preferred=None):
        self.visits += 1  #Diagnostic only
        position = (mine, theirs, side)
        key = (position, depth)
        entry = self.cache.get(key)
        if entry:
            value, move, kind = entry
            if (kind == "exact" or (kind == "lower" and value >= beta)
                    or (kind == "upper" and value <= alpha)):
                return value, move

        moves = legal(mine, theirs)
        if not moves:
            if not legal(theirs, mine):
                lead = (mine.bit_count()-theirs.bit_count()) * side * self.me
                return self._terminal(lead), None
            #A pass charges a visit but consumes no placement depth
            value, _ = self._search(theirs, mine, -side, depth, alpha, beta)
            return value, None
        if depth == 0:
            value = self._score(mine, theirs, side)
            self.cache[key] = value, None, "exact"
            return value, None

        lo, hi = alpha, beta
        maximize = side == self.me
        best, choice = (-INF if maximize else INF), None
        #A different depth provides a move-ordering hint only
        if preferred is None:
            preferred = self.hints.get(position)
        for i in self._ordered(moves, preferred, depth, side):
            flips = captures(mine, theirs, i)
            #Each child starts from the original pair of immutable masks
            score, _ = self._search(theirs ^ flips, mine | flips | (1 << i),
                                    -side, depth-1, alpha, beta)
            if (maximize and score > best) or (not maximize and score < best):
                best, choice = score, i
            if maximize:
                alpha = max(alpha, best)
            else:
                beta = min(beta, best)
            #A sibling already guarantees a result at least this good
            if alpha >= beta:
                self.killers[depth, side] = i
                break
        self.hints[position] = choice
        kind = "lower" if best >= hi else "upper" if best <= lo else "exact"
        self.cache[key] = best, choice, kind
        return best, choice

    def get_move(self, model):
        #Return row, column or None on a pass No clock or visit budget
        #Earlier iterations improve move ordering The final one sets the result
        self.me = model.player
        self.cache.clear()
        self.hints.clear()
        self.killers.clear()
        self.visits = self.completed = 0
        self.last_score = None
        mine, theirs = model.masks(self.me)
        best = next(squares(legal(mine, theirs)), None)
        if best is None:
            return None
        holes = 64 - (mine | theirs).bit_count()
        target = holes if holes <= ENDGAME else min(self.depth, holes)
        for depth in range(1, target+1):
            value, move = self._search(mine, theirs, self.me, depth, -INF, INF, best)
            best, self.completed, self.last_score = move, depth, value
        return [best//8, best%8]


def paired_matches(challenger, opponent, seeds):
    #Return results from the challenger's side Use fresh seeds for final evaluation
    if challenger.depth != opponent.depth:
        raise ValueError("Use the same depth for both players")
    results = dict(wins=0, draws=0, losses=0)
    seen = set()
    for seed in seeds:
        start = Model.opening(seed)
        key = tuple(start.encode())
        if key in seen or start.is_terminal():
            raise ValueError("Choose distinct playable openings")
        seen.add(key)
        for color in (1, -1):
            state = start.clone()
            while not state.is_terminal():
                player = challenger if state.player == color else opponent
                move = player.get_move(state)
                if move is None:
                    state.pass_turn()
                else:
                    state.play(move)
            margin = state.disc_difference(color)
            results["wins" if margin > 0 else "losses" if margin < 0 else "draws"] += 1
    return results
