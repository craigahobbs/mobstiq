# Licensed under the MIT License
# https://github.com/craigahobbs/mobstiq/blob/main/LICENSE

"""
Snake Pit
"""

from ..game import Game, InvalidMove, move_int


COLUMNS = 36
ROWS = 20

# The time between the snakes' steps, the length of the game, and how long a player waits after a crash, in seconds
STEP_SECONDS = 0.14
GAME_SECONDS = 120
CRASH_SECONDS = 2.5

# The directions, clockwise from up, as column and row steps
STEPS = ((0, -1), (1, 0), (0, 1), (-1, 0))

# The points for eating an apple and for making another snake crash into you
APPLE_POINTS = 1
CRASH_POINTS = 5

# The length of the feeding frenzy at the end, in seconds, and its apples' points
FRENZY_SECONDS = 30
FRENZY_POINTS = 3


class Snakes(Game):
    INFO = {
        'name': 'snakes',
        'title': 'Snake Pit',
        'emoji': '🐍',
        'color': '#2e7d32',
        'group': 'Action',
        'minPlayers': 1,
        'maxPlayers': 8,
        'underdogs': True,
        'description': 'Everyone\'s a snake. Eat apples, grow long, and cut each other off.',
        'rules': [
            'Watch the big screen and steer with your phone.',
            f'An apple is {APPLE_POINTS} point. If another snake crashes into you, that\'s {CRASH_POINTS}.',
            'When you crash, you turn into apples, and lose half of your points. You\'re back a moment later.',
            f'The most points in {GAME_SECONDS // 60} minutes wins. The last {FRENZY_SECONDS} seconds are a feeding frenzy - '
            f'apples are {FRENZY_POINTS} points!'
        ]
    }
    POLL = 80


    def __init__(self, names, now, rand):
        super().__init__(names, now, rand)
        self.ends = now + GAME_SECONDS
        self.is_frenzy = False

        # The snakes, by seat - the cells of each, from its head, or an empty list if it crashed
        self.snakes = [[] for _ in names]
        self.directions = [0] * len(names)
        self.turns = [None] * len(names)
        self.returns = [now] * len(names)
        self.apples = []
        for seat in range(len(names)):
            self.add_snake(seat)
        self.add_apples()
        self.next_step()


    def next_step(self):
        """Start the timer for the next step - the time shown is the time left in the game"""
        self.start_timer(STEP_SECONDS, False)
        self.deadline = self.ends
        self.duration = GAME_SECONDS


    def is_free(self, column, row):
        """Is a cell in the pit, with no snake in it?"""
        return 0 <= column < COLUMNS and 0 <= row < ROWS and not any([column, row] in snake for snake in self.snakes)


    def add_snake(self, seat):
        """Add a player's snake, heading for the far side of the pit - if there's room"""
        column, row = self.rand.randrange(5, COLUMNS - 5), self.rand.randrange(2, ROWS - 2)
        direction = 1 if column < COLUMNS // 2 else 3
        step = STEPS[direction][0]
        if all(self.is_free(column + offset, row) for offset in range(-3, 4)):
            self.snakes[seat] = [[column - offset * step, row] for offset in range(3)]
            self.directions[seat] = direction
            self.turns[seat] = None


    def add_apples(self):
        """Add apples until there are enough of them"""
        while len(self.apples) < (2 + len(self.names)) * (2 if self.is_frenzy else 1):
            apple = [self.rand.randrange(COLUMNS), self.rand.randrange(ROWS)]
            if apple not in self.apples and self.is_free(*apple):
                self.apples.append(apple)


    def timeout(self):
        if self.now >= self.ends:
            self.finish_scores()
            return
        if not self.is_frenzy and self.now >= self.ends - FRENZY_SECONDS:
            self.is_frenzy = True
            self.event('powerup', 'Feeding frenzy!')

        # Move the snakes. A snake that eats an apple doesn't move its tail.
        for seat, snake in enumerate(self.snakes):
            if snake:
                if self.turns[seat] is not None:
                    self.directions[seat] = self.turns[seat]
                    self.turns[seat] = None
                step = STEPS[self.directions[seat]]
                snake.insert(0, [snake[0][0] + step[0], snake[0][1] + step[1]])
                if snake[0] in self.apples:
                    self.apples.remove(snake[0])
                    self.scores[seat] += FRENZY_POINTS if self.is_frenzy else APPLE_POINTS
                    self.event('coin')
                else:
                    snake.pop()

        # Find the snakes that crashed, and then remove them
        crashes = [(seat, self.find_crash(seat)) for seat, snake in enumerate(self.snakes) if snake]
        for seat, crash in crashes:
            if crash is not None:
                self.crash(seat, crash)

        # Add the snakes that are back
        for seat in self.seats():
            if not self.snakes[seat] and self.returns[seat] <= self.now:
                self.add_snake(seat)
        self.add_apples()
        self.next_step()


    def find_crash(self, seat):
        """
        Get the seat of the snake that a snake crashed into, or None if it didn't crash. It's the snake's own seat if no
        other snake gets the points - it crashed into the wall, itself, or another snake's head.
        """
        head = self.snakes[seat][0]
        if not (0 <= head[0] < COLUMNS and 0 <= head[1] < ROWS) or head in self.snakes[seat][1:]:
            return seat
        other = next((other for other, snake in enumerate(self.snakes) if other != seat and head in snake), None)
        return seat if other is not None and self.snakes[other][0] == head else other


    def crash(self, seat, other):
        """Turn a snake into apples"""
        self.apples.extend(
            cell for cell in self.snakes[seat][1::2] if cell not in self.apples
        )
        self.snakes[seat] = []
        self.returns[seat] = self.now + CRASH_SECONDS
        self.scores[seat] -= self.scores[seat] // 2
        if other != seat:
            self.scores[other] += CRASH_POINTS
        self.event('explosion')


    def left(self, seat):
        self.snakes[seat] = []


    def move(self, seat, move):
        turn = move_int(move, 'turn', 4)
        if not self.snakes[seat] or turn % 2 == self.directions[seat] % 2:
            raise InvalidMove("The snake can't turn that way")
        self.turns[seat] = turn


    def status(self, seat):
        if seat is not None and not self.snakes[seat]:
            return 'You crashed!'
        return 'Feeding frenzy!' if self.is_frenzy else 'Eat the apples!'


    def prompt(self, seat):
        if seat is None:
            if self.is_frenzy:
                return f'Apples are {FRENZY_POINTS} points now!'
            return 'If you crash, you lose half of your points.'
        if not self.snakes[seat]:
            return 'You\'ll be back in a moment.'
        return 'Watch the big screen. Tap an arrow to turn, or swipe.'


    def view(self, seat):
        if seat is None:
            return {'columns': COLUMNS, 'rows': ROWS, 'snakes': self.snakes, 'apples': self.apples, 'frenzy': self.is_frenzy}
        return {'alive': bool(self.snakes[seat])}
