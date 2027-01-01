# Licensed under the MIT License
# https://github.com/craigahobbs/mobstiq/blob/main/LICENSE

"""
Tic Tac Toe
"""

from ..game import InvalidMove, TurnGame, move_int


# The number of wins to win the match, and the most games in a match
WINS = 2
GAMES = 5

# How long the end of a game is shown, in seconds
SHOW_SECONDS = 2.5

# The winning lines
LINES = ((0, 1, 2), (3, 4, 5), (6, 7, 8), (0, 3, 6), (1, 4, 7), (2, 5, 8), (0, 4, 8), (2, 4, 6))


class TicTacToe(TurnGame):
    INFO = {
        'name': 'ticTacToe',
        'title': 'Tic Tac Toe',
        'emoji': '⭕',
        'color': '#0097a7',
        'group': 'Classics',
        'minPlayers': 2,
        'maxPlayers': 2,
        'computer': True,
        'description': 'Three in a row. Quick, simple, and surprisingly tense.',
        'rules': [
            'Take turns marking a square. Three in a row wins - across, down, or diagonally.',
            f'The first to win {WINS} games wins the match. After {GAMES} games, it\'s whoever has won the most.',
            'If you lose a game, you go first in the next.'
        ]
    }
    POINTS = ('win', 'wins')


    def __init__(self, names, now, rand):
        super().__init__(names, now, rand)
        self.cells = [None] * 9
        self.line = []
        self.games = 1
        self.starter = 0


    def take_turn(self, move):
        cell = move_int(move, 'cell', 9)
        if self.cells[cell] is not None:
            raise InvalidMove('The square is taken')
        self.cells[cell] = self.turn
        self.line = next((line for line in LINES if all(self.cells[line_cell] == self.turn for line_cell in line)), [])
        if self.line:
            self.scores[self.turn] += 1
        if WINS in self.scores or (self.games == GAMES and (self.line or None not in self.cells)):
            self.finish_scores()
        elif self.line or None not in self.cells:
            self.event('coin' if self.line else 'powerdown')
            self.starter = 1 - (self.turn if self.line else self.starter)
            self.turn = None
            self.start_timer(SHOW_SECONDS, False)
        else:
            self.event('blip')
            self.turn = self.next_seat(self.turn)


    def timeout(self):
        self.turn = self.starter
        self.games += 1
        self.cells = [None] * 9
        self.line = []


    def status(self, seat):
        if self.turn is None:
            return f'{self.names[self.cells[self.line[0]]]} wins game {self.games}!' if self.line else f'Game {self.games} is a draw'
        return super().status(seat)


    def prompt(self, seat):
        if seat is not None and seat == self.turn:
            return f'You\'re {"O" if seat else "X"}. Get three in a row.'
        return f'The first to win {WINS} games wins'


    def view(self, seat):
        return {'cells': self.cells, 'line': self.line}
