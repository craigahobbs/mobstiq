# Licensed under the MIT License
# https://github.com/craigahobbs/mobstiq/blob/main/LICENSE

"""
Bingo
"""

from ..game import Game, InvalidMove, move_int


# The time between calls, in seconds
CALL_SECONDS = 5

# The number of calls that a player sits out after a false bingo
PENALTY_CALLS = 3

# The number of numbers, and the number of numbers in each column
NUMBERS = 75
COLUMN_NUMBERS = 15

# The free cell
FREE = 12

LINES = (
    *(tuple(range(row * 5, row * 5 + 5)) for row in range(5)),
    *(tuple(range(column, 25, 5)) for column in range(5)),
    (0, 6, 12, 18, 24),
    (4, 8, 12, 16, 20)
)


class Bingo(Game):
    INFO = {
        'name': 'bingo',
        'title': 'Bingo',
        'emoji': '🎱',
        'color': '#d81b60',
        'group': 'Party',
        'minPlayers': 2,
        'maxPlayers': 30,
        'description': 'Listen for your numbers. Be the first to shout it!',
        'rules': [
            'The big screen calls a number every few seconds. If it\'s on your card, tap it.',
            'Five in a row - across, down, or diagonally - is a bingo. Hit the BINGO button before anyone else to win!',
            f'A false bingo? You sit out for {PENALTY_CALLS} calls.'
        ]
    }
    SCORED = False


    def __init__(self, names, now, rand):
        super().__init__(names, now, rand)
        self.balls = rand.sample(range(1, NUMBERS + 1), NUMBERS)

        # The number of balls called
        self.calls = 0

        # The players' cards, by row, and the cells they've marked
        self.cards = []
        for _ in names:
            columns = [rand.sample(range(column * COLUMN_NUMBERS + 1, (column + 1) * COLUMN_NUMBERS + 1), 5) for column in range(5)]
            self.cards.append([columns[cell % 5][cell // 5] for cell in range(25)])
        self.marks = [[FREE] for _ in names]

        # The number of calls at which each player can bingo again
        self.penalties = [0] * len(names)
        self.line = []
        self.start_timer(CALL_SECONDS)


    def timeout(self):
        if self.calls == NUMBERS:
            self.finish([], 'No one called bingo!')
            return
        ball = self.balls[self.calls]
        self.calls += 1
        self.event('blip', f'{"BINGO"[(ball - 1) // COLUMN_NUMBERS]} {ball}')
        self.start_timer(CALL_SECONDS)


    def move(self, seat, move):
        marks = self.marks[seat]
        if move.get('bingo'):
            if self.calls < self.penalties[seat]:
                raise InvalidMove('The player is sitting out')
            line = next((line for line in LINES if all(cell in marks for cell in line)), None)
            if line is not None:
                self.line = line
                self.finish([seat], f'{self.names[seat]} called bingo after {self.calls} numbers')
            else:
                self.penalties[seat] = self.calls + PENALTY_CALLS
                self.event('error', f'False bingo, {self.names[seat]}!')
            return
        cell = move_int(move, 'cell', 25)
        if cell in marks or self.cards[seat][cell] not in self.balls[:self.calls]:
            raise InvalidMove("The number isn't called")
        marks.append(cell)


    def status(self, seat):
        if seat is not None and self.calls < self.penalties[seat]:
            return f'False bingo! Wait {self.penalties[seat] - self.calls} calls'
        return 'Tap your numbers' if seat is not None else 'Listen for your numbers!'


    def prompt(self, seat):
        if seat is None:
            return 'Is it on your card? Tap it on your phone. Five in a row wins!'
        return 'Five in a row? Hit BINGO before anyone else does!'


    def view(self, seat):
        if seat is None:
            return {'balls': self.balls[:self.calls], 'marks': [len(marks) for marks in self.marks]}
        return {
            'card': [None if cell == FREE else number for cell, number in enumerate(self.cards[seat])],
            'marks': self.marks[seat],
            'line': self.line if self.winners == [seat] else [],
            'ball': self.balls[self.calls - 1] if self.calls else None,
            'penalty': self.calls < self.penalties[seat]
        }
