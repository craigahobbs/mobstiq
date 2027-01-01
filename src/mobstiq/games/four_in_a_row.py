# Licensed under the MIT License
# https://github.com/craigahobbs/mobstiq/blob/main/LICENSE

"""
Four in a Row
"""

from ..game import COLORS, InvalidMove, TurnGame, move_int


COLUMNS = 7
ROWS = 6


class FourInARow(TurnGame):
    INFO = {
        'name': 'fourInARow',
        'title': 'Four in a Row',
        'emoji': '🔴',
        'color': '#1e5bd6',
        'group': 'Classics',
        'minPlayers': 2,
        'maxPlayers': 2,
        'computer': True,
        'description': 'Drop your discs and line up four before they do.',
        'rules': [
            'Take turns dropping a disc in a column - it falls to the bottom.',
            'Four of your discs in a row wins - across, down, or diagonally.'
        ]
    }
    SCORED = False


    def __init__(self, names, now, rand):
        super().__init__(names, now, rand)

        # The cells, by row, from the top
        self.cells = [None] * (COLUMNS * ROWS)
        self.last = None
        self.line = []


    def take_turn(self, move):
        column = move_int(move, 'column', COLUMNS)
        row = next((row for row in reversed(range(ROWS)) if self.cells[row * COLUMNS + column] is None), None)
        if row is None:
            raise InvalidMove('The column is full')
        self.last = row * COLUMNS + column
        self.cells[self.last] = self.turn
        self.event('drumTomLow')
        self.line = self.find_line(row, column)
        if self.line:
            self.finish([self.turn], 'Four in a row!')
        elif None not in self.cells:
            self.finish([0, 1], 'The board is full')
        else:
            self.turn = self.next_seat(self.turn)


    def find_line(self, row, column):
        """Get the cells of the line of four or more through a cell, if any"""
        seat = self.cells[row * COLUMNS + column]
        for row_step, column_step in ((0, 1), (1, 0), (1, 1), (1, -1)):
            line = [row * COLUMNS + column]
            for sign in (1, -1):
                line_row, line_column = row + sign * row_step, column + sign * column_step
                while 0 <= line_row < ROWS and 0 <= line_column < COLUMNS and self.cells[line_row * COLUMNS + line_column] == seat:
                    line.append(line_row * COLUMNS + line_column)
                    line_row, line_column = line_row + sign * row_step, line_column + sign * column_step
            if len(line) >= 4:
                return line
        return []


    def prompt(self, seat):
        if seat is None:
            return 'Four in a row wins - across, down, or diagonally'
        return f'You\'re {COLORS[seat]}.{" Tap a column to drop a disc. Get four in a row!" if seat == self.turn else ""}'


    def view(self, seat):
        return {'cells': self.cells, 'last': self.last, 'line': self.line}
