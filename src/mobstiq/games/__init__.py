# Licensed under the MIT License
# https://github.com/craigahobbs/mobstiq/blob/main/LICENSE

"""
The mobstiq games
"""

from .adventure import Adventure
from .backgammon import Backgammon
from .battleship import Battleship
from .bingo import Bingo
from .checkers import Checkers
from .chess import Chess
from .conquest import Conquest
from .contraption import Contraption
from .crazy_eights import CrazyEights
from .derby import Derby
from .dots import Dots
from .doodle import Doodle
from .echo import Echo
from .fibs import Fibs
from .four_in_a_row import FourInARow
from .hive_mind import HiveMind
from .hot_potato import HotPotato
from .impostor import Impostor
from .liars_dice import LiarsDice
from .mancala import Mancala
from .memory import Memory
from .mines import Mines
from .mystery import Mystery
from .quick_draw import QuickDraw
from .reversi import Reversi
from .snakes import Snakes
from .tic_tac_toe import TicTacToe
from .trivia import Trivia
from .twenty48 import Twenty48
from .word_race import WordRace
from .yacht import Yacht


# The games, in the order that they're shown
GAMES = (
    Doodle, Fibs, Trivia, Impostor, HiveMind, Bingo,
    Snakes, Derby, HotPotato, QuickDraw, Echo,
    Adventure,
    CrazyEights, LiarsDice, Yacht, Dots, Conquest, Mystery,
    Chess, Checkers, Backgammon, FourInARow, Battleship, Reversi, Mancala, TicTacToe,
    Contraption, WordRace, Memory, Mines, Twenty48
)
