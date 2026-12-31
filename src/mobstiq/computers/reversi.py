# Licensed under the MIT License
# https://github.com/craigahobbs/mobstiq/blob/main/LICENSE

"""
The Reversi computer player
"""

from ..games.reversi import get_flips
from .search import WIN, Position


# What a disc in each cell is worth, for a quarter of the board - the corners are best, and the cells beside them are the worst
QUARTER = (
    (100, -25, 10, 5),
    (-25, -50, -2, -2),
    (10, -2, 2, 1),
    (5, -2, 1, 0)
)
VALUES = [QUARTER[min(cell // 8, 7 - cell // 8)][min(cell % 8, 7 - cell % 8)] for cell in range(64)]
CORNERS = (0, 7, 56, 63)

# What each more cell to choose from is worth
CHOICE = 6


def get_options(cells, seat):
    """Get the map of the cells where a player can place a disc to the cells that it flips"""
    options = {}
    for cell, disc in enumerate(cells):
        if disc is None:
            flips = get_flips(cells, seat, cell)
            if flips:
                options[cell] = flips
    return options


class ReversiPosition(Position):
    __slots__ = ('cells', 'options')

    LEVELS = ((1, 1000, 0.4), (2, 2000, 0.1), (8, 25000, 0))


    def __init__(self, turn, cells, options):
        super().__init__(turn)
        self.cells = cells
        self.options = options


    @classmethod
    def start(cls, game):
        return cls(game.turn, game.cells, get_options(game.cells, game.turn))


    @staticmethod
    def move_args(move):
        return {'cell': move}


    def moves(self):
        return sorted(self.options, key=lambda cell: -VALUES[cell])


    def play(self, move):
        cells = list(self.cells)
        cells[move] = self.turn
        for cell in self.options[move]:
            cells[cell] = self.turn

        # It's the other player's turn, if they can move
        for turn in (1 - self.turn, self.turn):
            options = get_options(cells, turn)
            if options:
                return ReversiPosition(turn, cells, options)
        return ReversiPosition(None, cells, {})


    def score(self, seat):
        if self.turn is None:
            lead = self.cells.count(seat) - self.cells.count(1 - seat)
            return lead + (WIN if lead > 0 else -WIN if lead < 0 else 0)
        score = 0
        for value, cell_seat in zip(VALUES, self.cells):
            if cell_seat is not None:
                score += value if cell_seat == seat else -value

        # A cell beside a corner isn't bad once the corner is taken
        for corner in CORNERS:
            if self.cells[corner] is not None:
                row, column = 8 if corner < 8 else -8, 1 if corner % 8 == 0 else -1
                for near in (corner + row, corner + column, corner + row + column):
                    if self.cells[near] is not None:
                        score -= VALUES[near] if self.cells[near] == seat else -VALUES[near]
        choices = len(self.options)
        return score + CHOICE * (choices if self.turn == seat else -choices)
