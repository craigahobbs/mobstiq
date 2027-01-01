# Licensed under the MIT License
# https://github.com/craigahobbs/mobstiq/blob/main/LICENSE

"""
Reversi
"""

from ..game import COLORS, InvalidMove, TurnGame, get_rays, move_int


# The eight directions, as row and column steps
STEPS = ((-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1))

# The lines of cells from each cell, in each direction. A line of one cell can't trap anything.
RAYS = [[ray for ray in get_rays(cell, STEPS, 7) if len(ray) > 1] for cell in range(64)]


def get_flips(cells, seat, cell):
    """Get the cells that a player's disc flips"""
    result = []
    if cells[cell] is None:
        for ray in RAYS[cell]:
            for index, near in enumerate(ray):
                if cells[near] is None:
                    break
                if cells[near] == seat:
                    result.extend(ray[:index])
                    break
    return result


class Reversi(TurnGame):
    INFO = {
        'name': 'reversi',
        'title': 'Reversi',
        'emoji': '⚫',
        'color': '#1b8a4b',
        'group': 'Classics',
        'minPlayers': 2,
        'maxPlayers': 2,
        'computer': True,
        'description': 'Trap a line of discs to flip them all to your color.',
        'rules': [
            'Place a disc so that a line of their discs is trapped between two of yours - the trapped discs become yours.',
            'If you can\'t trap any, your turn is skipped.',
            'When no one can move, the most discs wins. The corners can never be flipped!'
        ]
    }
    POINTS = ('disc', 'discs')


    def __init__(self, names, now, rand):
        super().__init__(names, now, rand)
        self.cells = [None] * 64
        self.cells[27] = self.cells[36] = 1
        self.cells[28] = self.cells[35] = 0
        self.scores = [2, 2]
        self.last = None
        self.flipped = []

        # Is it the same player's turn again, since the other can't move?
        self.is_again = False


    def moves(self, seat):
        """Get the cells where a player can place a disc"""
        return [cell for cell in range(64) if get_flips(self.cells, seat, cell)]


    def take_turn(self, move):
        cell = move_int(move, 'cell', 64)
        flips = get_flips(self.cells, self.turn, cell)
        if not flips:
            raise InvalidMove('The disc flips nothing')
        for flip_cell in (cell, *flips):
            self.cells[flip_cell] = self.turn
        self.last = cell
        self.flipped = flips
        self.scores = [self.cells.count(0), self.cells.count(1)]
        other = self.next_seat(self.turn)
        self.is_again = not self.moves(other)
        if not self.is_again:
            self.turn = other
            self.event('drumTomHigh')
        elif self.moves(self.turn):
            self.event('warning', f'{self.names[other]} can\'t move. {self.names[self.turn]} goes again!')
        else:
            self.finish_scores()


    def prompt(self, seat):
        if seat is None:
            return 'Trap their discs between two of yours to flip them. The most discs wins.'
        if seat != self.turn:
            return 'You can\'t move, so you\'re skipped' if self.is_again else f'You\'re {COLORS[seat]}'
        if self.is_again:
            return f'{self.names[1 - seat]} can\'t move. Go again!'
        return f'You\'re {COLORS[seat]}. Tap a dot, and their discs between it and yours will flip.'


    def view(self, seat):
        return {
            'cells': self.cells,
            'last': self.last,
            'flipped': self.flipped,
            'moves': self.moves(self.turn) if self.winners is None and seat in (None, self.turn) else []
        }
