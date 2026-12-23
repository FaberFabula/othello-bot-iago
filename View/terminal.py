from ..Model import BLACK, WHITE

COLORS = {BLACK: "Black", WHITE: "White"}
COLUMNS = "ABCDEFGH"


class View:
    def square_name(self, move: list[int]) -> str:
        row, column = move
        return COLUMNS[column] + str(row + 1)

    def draw(self, game):
        symbols = {BLACK: "B", WHITE: "W", 0: "."}
        legal = game.moves()
        print(f"\n  Black {game.count(BLACK):2}     White {game.count(WHITE):2}")
        print("    " + " ".join(COLUMNS))
        for row, discs in enumerate(game.grid):
            cells = []
            for column, disc in enumerate(discs):
                cells.append("+" if [row, column] in legal else symbols[disc])
            print(f" {row + 1}  " + " ".join(cells))

    def ask(self, prompt):
        answer = input(prompt).strip().upper()
        if answer in ("Q", "QUIT"):
            raise EOFError
        return answer

    def select_player(self, color, default):
        while True:
            choice = self.ask(f"{COLORS[color]}  Human / Iago  [{default}] > ")
            if not choice:
                return default
            if choice in ("I", "IAGO"):
                return "Iago"
            if choice in ("H", "HUMAN"):
                return "Human"
            print("Choose Human or Iago.")

    def human_move(self, game):
        options = {self.square_name(move): move for move in game.moves()}
        while True:
            answer = self.ask(f"{COLORS[game.player]}  {' '.join(options)} > ")
            if answer in options:
                return options[answer]
            print("Choose a square marked +.")

    def announce(self, color, move):
        action = "passes" if move is None else "plays " + self.square_name(move)
        print(COLORS[color], action)

    def result(self, game):
        winner = game.winner()
        print("Draw" if winner == 0 else COLORS[winner] + " wins")
