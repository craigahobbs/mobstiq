# Licensed under the MIT License
# https://github.com/craigahobbs/mobstiq/blob/main/LICENSE

"""
The Tic Tac Toe computer player
"""

from ..games.tic_tac_toe import LINES
from .search import WIN, Position


class TicTacToePosition(Position):
    __slots__ = ('cells', 'winner')

    # A perfect player never loses, and that's no fun
    LEVELS = ((1, 1000, 0.5), (2, 1000, 0.2), (9, 50000, 0.2))


    def __init__(self, turn, cells, winner=None):
        super().__init__(turn)
        self.cells = cells
        self.winner = winner


    @classmethod
    def start(cls, game):
        return cls(game.turn, game.cells)


    @staticmethod
    def move_args(move):
        return {'cell': move}


    def moves(self):
        return [cell for cell in range(9) if self.cells[cell] is None]


    def play(self, move):
        cells = list(self.cells)
        cells[move] = self.turn
        if any(cells[one] == cells[two] == cells[three] == self.turn for one, two, three in LINES):
            return TicTacToePosition(None, cells, self.turn)
        return TicTacToePosition(1 - self.turn if None in cells else None, cells)


    def score(self, seat):
        return 0 if self.winner is None else WIN if self.winner == seat else -WIN
