# Licensed under the MIT License
# https://github.com/craigahobbs/mobstiq/blob/main/LICENSE

"""
The Mancala computer player
"""

from ..games.mancala import sow_stones
from .search import WIN, Position


class MancalaPosition(Position):
    __slots__ = ('pits',)

    LEVELS = ((1, 1000, 0.4), (3, 5000, 0.1), (14, 90000, 0))


    def __init__(self, turn, pits):
        super().__init__(turn)
        self.pits = pits


    @classmethod
    def start(cls, game):
        return cls(game.turn, game.pits)


    @staticmethod
    def move_args(move):
        return {'pit': move % 7}


    def moves(self):
        # The pits nearest to the store are first
        start = self.turn * 7
        return [pit for pit in range(start + 5, start - 1, -1) if self.pits[pit]]


    def play(self, move):
        pits, is_again, _ = sow_stones(self.pits, move)
        if pits[6] + pits[13] == 48:
            return MancalaPosition(None, pits)
        return MancalaPosition(self.turn if is_again else 1 - self.turn, pits)


    def score(self, seat):
        lead = self.pits[seat * 7 + 6] - self.pits[13 - seat * 7]
        if self.turn is None or abs(lead) > 48 - 2 * min(self.pits[6], self.pits[13]) - abs(lead):
            return lead + (WIN if lead > 0 else -WIN if lead < 0 else 0)
        return lead
