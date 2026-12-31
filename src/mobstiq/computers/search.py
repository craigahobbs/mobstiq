# Licensed under the MIT License
# https://github.com/craigahobbs/mobstiq/blob/main/LICENSE

"""
How the computer players think - they look ahead
"""

import math


# The score of a game that's won. A win that's sooner is a little better.
WIN = 1000000


class OutOfNodes(Exception):
    """The search looked at as many positions as it's allowed to"""


class Position:
    """
    A position in a game that the computer looks ahead from. It never changes - playing a move makes a new one.

    A position is only what's needed to think fast. The rules are the game's own functions.
    """

    __slots__ = ('turn',)

    # The computer's levels, from easy to hard - each is how many moves it looks ahead, how many positions it looks at, at most, and
    # how often it slips, which is when it plays like the level below. Below easy, it's a random move.
    LEVELS = ()


    def __init__(self, turn):
        #: The seat of the player whose turn it is, or None if the game is over
        self.turn = turn


    @classmethod
    def start(cls, game):
        """Get a game's position"""


    @staticmethod
    def move_args(move):
        """Get the arguments of a move - see the game's "move" """


    def moves(self):
        """Get the moves that are worth a look, with the best-looking ones first"""


    def all_moves(self):
        """Get every move"""
        return self.moves()


    def play(self, move):
        """Get the position after a move"""


    def first_play(self, move):
        """Get the position after a move that the computer can make right now"""
        return self.play(move)


    def score(self, seat):
        """Get how good the position is for a player - if they've won it's at least WIN, and if they've lost it's at most -WIN"""


    def settle(self, unused_search, seat, unused_low, unused_high):
        """Get the score of a position where the search stops. The middle of an exchange is a bad place to stop."""
        return self.score(seat)


    def stuck(self, seat):
        """Get the score if it turns out that there are no moves"""


class Search:
    """A search for a player's best move. It assumes that the other players are all out to get them."""

    def __init__(self, seat, nodes):
        self.seat = seat
        self.nodes = nodes


    def count(self):
        """Count a position"""
        self.nodes -= 1
        if self.nodes < 0:
            raise OutOfNodes()


    def best_move(self, moves, depth):
        """Get the best of a list of tuples of move and the position after it - looking one move ahead, then two, and so on"""
        for ahead in range(depth):
            scores = []
            is_done = False
            try:
                for _, position in moves:
                    scores.append(self.search(position, ahead, max(scores, default=-math.inf), math.inf))
            except OutOfNodes:
                is_done = True

            # Look at the best moves first the next time. If time ran out, the moves that weren't looked at again are last.
            ranks = sorted(zip(scores, moves), key=lambda rank: -rank[0])
            moves = [*(move for _, move in ranks), *moves[len(scores):]]
            if is_done or max(scores) >= WIN:
                break
        return moves[0][0]


    def search(self, position, depth, low, high):
        """Get a position's score - if it isn't between low and high, it doesn't matter exactly what it is"""
        self.count()
        if position.turn is None:
            score = position.score(self.seat)
            return score + depth if score >= WIN else score - depth if score <= -WIN else score
        if depth == 0:
            return position.settle(self, self.seat, low, high)
        is_own = position.turn == self.seat
        best = None
        for move in position.moves():
            score = self.search(position.play(move), depth - 1, low, high)
            if best is None or (score > best if is_own else score < best):
                best = score
            if is_own:
                low = max(low, score)
            else:
                high = min(high, score)
            if low >= high:
                break
        if best is None:
            score = position.stuck(self.seat)
            return score + depth if score >= WIN else score - depth if score <= -WIN else score
        return best


def choose_move(position_class, game, seat, level, rand):
    """Choose a move for a player, at a level. If the level is None, it's the best move - the hard level's, without a slip."""
    position = position_class.start(game)
    if level is None:
        level = len(position.LEVELS) - 1
    else:
        while level >= 0 and rand.random() < position.LEVELS[level][2]:
            level -= 1
        if level < 0:
            return position.move_args(rand.choice(list(position.all_moves())))
    depth, nodes, _ = position.LEVELS[level]
    moves = [(move, position.first_play(move)) for move in position.moves()]
    rand.shuffle(moves)
    return position.move_args(moves[0][0] if len(moves) == 1 else Search(seat, nodes).best_move(moves, depth))
