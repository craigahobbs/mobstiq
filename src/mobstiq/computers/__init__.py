# Licensed under the MIT License
# https://github.com/craigahobbs/mobstiq/blob/main/LICENSE

"""
The computer players
"""

import copy
from functools import partial
import threading

from . import battleship, chess
from .checkers import CheckersPosition
from .dots import DotsPosition
from .four_in_a_row import FourInARowPosition
from .mancala import MancalaPosition
from .reversi import ReversiPosition
from .search import choose_move
from .tic_tac_toe import TicTacToePosition


# The computer players' levels - the "ComputerLevel" enum in mobstiq.smd
LEVELS = ('easy', 'medium', 'hard')

# How long a computer player takes to move, at least, in seconds - it's so that people can follow
THINK_SECONDS = (0.9, 1.6)

# The functions that choose a move, by game name. The arguments are the game, the player's seat, the index of the level - or None for
# the best move - and the random number generator.
COMPUTERS = {
    'battleship': battleship.choose,
    'checkers': partial(choose_move, CheckersPosition),
    'chess': chess.choose,
    'dots': partial(choose_move, DotsPosition),
    'fourInARow': partial(choose_move, FourInARowPosition),
    'mancala': partial(choose_move, MancalaPosition),
    'reversi': partial(choose_move, ReversiPosition),
    'ticTacToe': partial(choose_move, TicTacToePosition)
}


class Thought:
    """
    A move that a computer player is thinking of. It's thought of on a thread, with a copy of the game, so that no one waits for it.
    """

    def __init__(self, game, seat, level, rand):
        self.seat = seat

        #: The time when the move can be made
        self.time = game.now + rand.uniform(*THINK_SECONDS)

        #: The move, or None if it's still being thought of
        self.move = None

        self.thread = threading.Thread(target=self.think, args=(copy.deepcopy(game), level), daemon=True)
        self.thread.start()


    def think(self, game, level):
        """Think of the move"""
        self.move = COMPUTERS[game.INFO['name']](game, self.seat, level, game.rand)
