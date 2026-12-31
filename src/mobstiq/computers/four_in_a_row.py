# Licensed under the MIT License
# https://github.com/craigahobbs/mobstiq/blob/main/LICENSE

"""
The Four in a Row computer player
"""

from ..games.four_in_a_row import COLUMNS, ROWS
from .search import WIN, Position


# Each player's discs are the bits of a number, by column from the bottom. Each column has an extra bit, on top, that's always zero.
HEIGHT = ROWS + 1
BOTTOMS = [1 << column * HEIGHT for column in range(COLUMNS)]
TOPS = [1 << column * HEIGHT + ROWS - 1 for column in range(COLUMNS)]
CELLS = sum(((1 << ROWS) - 1) << column * HEIGHT for column in range(COLUMNS))

# The distance in bits to the next cell - up, across, and on both diagonals
STEPS = (1, HEIGHT, HEIGHT - 1, HEIGHT + 1)

# The columns, from the middle, and what a disc in the middle three is worth
ORDER = sorted(range(COLUMNS), key=lambda column: abs(column - COLUMNS // 2))
MIDDLES = [(sum(1 << column * HEIGHT + row for row in range(ROWS)), 4 - 2 * abs(column - COLUMNS // 2)) for column in ORDER[:3]]

# What a cell that would complete a line is worth
THREAT = 20


def is_four(discs):
    """Is there a line of four?"""
    for step in STEPS:
        pairs = discs & (discs >> step)
        if pairs & (pairs >> 2 * step):
            return True
    return False


def get_threats(discs, empty):
    """Get the empty cells that would complete a line of four"""
    threats = (discs << 1) & (discs << 2) & (discs << 3)
    for step in STEPS[1:]:
        up, down = discs << step & discs << 2 * step, discs >> step & discs >> 2 * step
        threats |= up & (discs << 3 * step | discs >> step) | down & (discs >> 3 * step | discs << step)
    return threats & empty


class FourInARowPosition(Position):
    __slots__ = ('discs', 'winner')

    LEVELS = ((1, 1000, 0.35), (3, 5000, 0.08), (12, 90000, 0))


    def __init__(self, turn, discs, winner=None):
        super().__init__(turn)
        self.discs = discs
        self.winner = winner


    @classmethod
    def start(cls, game):
        return cls(game.turn, tuple(
            sum(
                1 << cell % COLUMNS * HEIGHT + ROWS - 1 - cell // COLUMNS
                for cell, cell_seat in enumerate(game.cells) if cell_seat == seat
            )
            for seat in (0, 1)
        ))


    @staticmethod
    def move_args(move):
        return {'column': move}


    def moves(self):
        used = self.discs[0] | self.discs[1]
        return [column for column in ORDER if not used & TOPS[column]]


    def play(self, move):
        used = self.discs[0] | self.discs[1]
        column = ((1 << ROWS) - 1) * BOTTOMS[move]
        own = self.discs[self.turn] | (used & column) + BOTTOMS[move]
        discs = (own, self.discs[1]) if self.turn == 0 else (self.discs[0], own)
        if is_four(own):
            return FourInARowPosition(None, discs, self.turn)
        return FourInARowPosition(None if discs[0] | discs[1] == CELLS else 1 - self.turn, discs)


    def score(self, seat):
        if self.turn is None:
            return 0 if self.winner is None else WIN if self.winner == seat else -WIN
        own, other = self.discs[seat], self.discs[1 - seat]
        empty = CELLS & ~(own | other)
        score = THREAT * (get_threats(own, empty).bit_count() - get_threats(other, empty).bit_count())
        for cells, value in MIDDLES:
            score += value * ((own & cells).bit_count() - (other & cells).bit_count())
        return score
