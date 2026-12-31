# Licensed under the MIT License
# https://github.com/craigahobbs/mobstiq/blob/main/LICENSE

"""
The Checkers computer player
"""

from ..games.checkers import legal_moves, move_piece
from .search import WIN, Position


# What a piece and a king are worth
PIECE = 100
KING = 170

# What each row that a piece has advanced is worth, and a piece that guards its player's back row, and being near the middle
ROW = 3
GUARD = 12
MIDDLE = 2

# What each cell between a king and its prey is worth to the player that's behind, so that the one that's ahead gives chase
CHASE = 2


def get_values(piece):
    """Get what a piece is worth in each cell"""
    values = []
    for cell in range(64):
        row, column = divmod(cell, 8)
        middle = MIDDLE * (min(row, 7 - row) + min(column, 7 - column)) if piece >= 2 else MIDDLE * min(column, 7 - column)
        ahead = 7 - row if piece == 0 else row
        values.append(KING + middle if piece >= 2 else PIECE + middle + (ROW * ahead if ahead else GUARD))
    return values


VALUES = [get_values(piece) for piece in range(4)]


class CheckersPosition(Position):
    __slots__ = ('cells', 'jumper', 'options')

    LEVELS = ((1, 1000, 0.4), (3, 5000, 0.1), (12, 30000, 0))


    def __init__(self, turn, cells, jumper):
        super().__init__(turn)
        self.cells = cells
        self.jumper = jumper
        self.options = legal_moves(cells, turn, jumper)


    @classmethod
    def start(cls, game):
        return cls(game.turn, game.cells, game.jumper)


    @staticmethod
    def move_args(move):
        return {'from': move[0], 'to': move[1]}


    def moves(self):
        return [(source, target) for source, targets in self.options.items() for target in targets]


    def play(self, move):
        cells, jumper, _ = move_piece(self.cells, *move)
        return CheckersPosition(1 - self.turn if jumper is None else self.turn, cells, jumper)


    def score(self, seat):
        scores = [0, 0]
        cells = [[], []]
        for cell, piece in enumerate(self.cells):
            if piece is not None:
                scores[piece % 2] += VALUES[piece][cell]
                cells[piece % 2].append(cell)
        lead = scores[seat] - scores[1 - seat]
        if len(cells[0]) + len(cells[1]) <= 8 and abs(lead) >= PIECE / 2:
            distance = sum(max(abs(one // 8 - two // 8), abs(one % 8 - two % 8)) for one in cells[0] for two in cells[1])
            distance = CHASE * distance / max(1, len(cells[0]) * len(cells[1]))
            lead += -distance if lead > 0 else distance

        # It's best to trade pieces when you're ahead
        return round(lead * (1 + 0.5 / max(1, len(cells[0]) + len(cells[1]))) * 10)


    def settle(self, search, seat, low, high):
        # A player that can jump must, so there's no stopping here
        source, targets = next(iter(self.options.items()), (None, ()))
        if targets and abs(source // 8 - targets[0] // 8) == 2:
            return search.search(self, 1, low, high)
        return self.score(seat) if targets else self.stuck(seat)


    def stuck(self, seat):
        # A player that can't move loses
        return -WIN if self.turn == seat else WIN
