# Licensed under the MIT License
# https://github.com/craigahobbs/mobstiq/blob/main/LICENSE

"""
Mine Field
"""

from ..game import InvalidMove, RoundGame, move_int


COLUMNS = 9
ROWS = 12
MINES = 17

# The number of mines that a player on their own can dig up
LIVES = 3

# With more players, the points that a mine costs, and how long the player that dug it up sits out, in seconds
MINE_POINTS = 5
STUN_SECONDS = 6

# The number of fields to clear, by the number of players - with more, there are 3
FIELDS = {1: 1, 2: 2}

# The most points for clearing squares with one dig
MAX_POINTS = 5

# With more players, the last field's points are multiplied
LAST_MULTIPLE = 3


def near_cells(cell):
    """Get the cells around a cell, and the cell"""
    row, column = divmod(cell, COLUMNS)
    return [
        near_row * COLUMNS + near_column
        for near_row in range(max(row - 1, 0), min(row + 2, ROWS))
        for near_column in range(max(column - 1, 0), min(column + 2, COLUMNS))
    ]


class Mines(RoundGame):
    INFO = {
        'name': 'mines',
        'title': 'Mine Field',
        'emoji': '💣',
        'color': '#546e7a',
        'group': 'Puzzles',
        'minPlayers': 1,
        'maxPlayers': 8,
        'description': 'Clear the field together, all at once. What could go wrong?',
        'rules': [
            'Everyone digs in the same field at the same time. A number is how many mines are around it.',
            'Know where a mine is? Switch to flags and mark it.',
            f'Each square you clear is a point, up to {MAX_POINTS} at a time. A mine costs you {MINE_POINTS} - and a little rest.',
            f'There are two or three fields, and the last one\'s squares are worth {LAST_MULTIPLE} times as much. '
            f'On your own, there\'s one, and you have {LIVES} lives.'
        ]
    }
    UNDERDOGS = True


    def __init__(self, names, now, rand):
        super().__init__(names, now, rand)

        # The number of fields - each is a round
        self.fields = FIELDS.get(len(names), 3)

        # The mines are placed by the first dig, away from it
        self.mines = set()
        self.opened = set()
        self.flags = set()

        # The lives that are left, if there's one player, and the times that each player's rest is over
        self.lives = LIVES if len(names) == 1 else None
        self.stuns = [now] * len(names)
        self.start_round()


    def start_round(self):
        """Start the next field"""
        self.round += 1
        self.phase = 'dig'
        self.asked = []
        self.mines = set()
        self.opened = set()
        self.flags = set()


    def timeout(self):
        self.start_round()
        self.event('beep', f'Field {self.round}')


    def move(self, seat, move):
        if self.phase == 'look':
            self.next(seat, move)
            return
        if self.now < self.stuns[seat]:
            raise InvalidMove('The player is resting')

        # Place or remove a flag?
        if 'flag' in move:
            cell = move_int(move, 'flag', COLUMNS * ROWS)
            if cell in self.opened:
                raise InvalidMove('The square is clear')
            self.flags ^= {cell}
            return

        cell = move_int(move, 'dig', COLUMNS * ROWS)
        if cell in self.opened or cell in self.flags:
            raise InvalidMove('The square is clear or flagged')
        if not self.mines:
            safe = near_cells(cell)
            self.mines = set(self.rand.sample([other for other in range(COLUMNS * ROWS) if other not in safe], MINES))
        if cell in self.mines:
            self.dig_mine(seat, cell)
        else:
            self.dig_clear(seat, cell)


    def dig_mine(self, seat, cell):
        """A player digs up a mine"""
        self.opened.add(cell)
        if self.lives is None:
            self.scores[seat] -= MINE_POINTS
            self.stuns[seat] = self.now + STUN_SECONDS
        else:
            self.lives -= 1
        if self.lives == 0:
            self.finish([], 'Boom! Out of lives.')
        else:
            self.event('explosion', f'Boom! Careful, {self.names[seat]}.')


    def dig_clear(self, seat, cell):
        """A player clears a cell - and those around it, if there are no mines around it"""
        opened = len(self.opened)
        cells = [cell]
        while cells:
            cell = cells.pop()
            if cell not in self.opened:
                self.opened.add(cell)
                self.flags.discard(cell)
                if not self.count_mines(cell):
                    cells.extend(near_cells(cell))
        multiple = LAST_MULTIPLE if self.round == self.fields > 1 else 1
        self.scores[seat] += multiple * min(MAX_POINTS, len(self.opened) - opened)
        if len(self.opened - self.mines) == COLUMNS * ROWS - MINES:
            if self.round == self.fields:
                self.finish_scores('All clear!')
            else:
                self.start_look()
                self.event('success', 'All clear!')
        else:
            self.event('blip')


    def count_mines(self, cell):
        """Get the number of mines around a cell"""
        return sum(near in self.mines for near in near_cells(cell))


    def status(self, seat):
        if self.phase == 'look':
            return super().status(seat)
        if seat is not None and self.now < self.stuns[seat]:
            return 'Boom! Take a rest…'
        field = f'Field {self.round} of {self.fields} - ' if self.fields > 1 else ''
        return f'{field}{MINES - len(self.flags) - len(self.mines & self.opened)} mines left'


    def prompt(self, seat):
        if self.phase == 'look':
            return 'All clear! Tap Next on your phone when you\'ve had a look.' if seat is None else None
        if not self.mines:
            return 'Dig anywhere to start. A number is how many mines are touching it.'
        if seat is None:
            return 'Dig up everything but the mines. A number is how many mines are touching it.'
        return 'Dig where it\'s safe. If you\'re sure that it\'s a mine, flag it.'


    def view(self, seat):
        # The cells are the number of mines around them, "mine", "flag", or None
        cells = []
        for cell in range(COLUMNS * ROWS):
            if cell in self.mines and (cell in self.opened or self.winners is not None or self.phase == 'look'):
                cells.append('mine')
            elif cell in self.opened:
                cells.append(self.count_mines(cell))
            else:
                cells.append('flag' if cell in self.flags else None)
        return {
            'columns': COLUMNS,
            'rows': ROWS,
            'cells': cells,
            'lives': self.lives,
            'looking': self.phase == 'look',
            'resting': seat is not None and self.now < self.stuns[seat]
        }
