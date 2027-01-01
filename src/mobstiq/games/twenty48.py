# Licensed under the MIT License
# https://github.com/craigahobbs/mobstiq/blob/main/LICENSE

"""
2048
"""

from ..game import Game, InvalidMove, move_int


SIZE = 4

# The length of the game with more than one player, in seconds
RACE_SECONDS = 180


def slide_line(line):
    """Slide a line of tiles toward its start - returns the line and the points scored"""
    tiles = [tile for tile in line if tile]
    result = []
    points = 0
    while tiles:
        tile = tiles.pop(0)
        if tiles and tiles[0] == tile:
            tile += tiles.pop(0)
            points += tile
        result.append(tile)
    return result + [0] * (SIZE - len(result)), points


def slide_board(board, direction):
    """Slide a board's tiles up, right, down, or left (zero through three) - returns the board and the points scored"""
    result = [0] * (SIZE * SIZE)
    total = 0
    for index in range(SIZE):
        if direction in (1, 3):
            cells = [index * SIZE + column for column in range(SIZE)]
        else:
            cells = [row * SIZE + index for row in range(SIZE)]
        if direction in (1, 2):
            cells.reverse()
        line, points = slide_line([board[cell] for cell in cells])
        for cell, tile in zip(cells, line):
            result[cell] = tile
        total += points
    return result, total


class Twenty48(Game):
    INFO = {
        'name': 'twenty48',
        'title': '2048',
        'emoji': '🔢',
        'color': '#f9a825',
        'group': 'Puzzles',
        'minPlayers': 1,
        'maxPlayers': 6,
        'description': 'Slide, merge, double. Play solo, or race the room.',
        'rules': [
            'Slide all of your tiles with the arrows. Two tiles with the same number merge into one.',
            'A merge scores the new tile\'s number. When nothing can move, you\'re done.',
            f'On your own, take your time. Together, the most points in {RACE_SECONDS // 60} minutes wins.'
        ]
    }
    UNDERDOGS = True


    def __init__(self, names, now, rand):
        super().__init__(names, now, rand)
        self.boards = [[0] * (SIZE * SIZE) for _ in names]
        self.news = [None] * len(names)
        for seat in range(len(names)):
            self.add_tile(seat)
            self.add_tile(seat)
        if len(names) > 1:
            self.start_timer(RACE_SECONDS)


    def add_tile(self, seat):
        """Add a tile to a random empty cell of a player's board"""
        board = self.boards[seat]
        self.news[seat] = self.rand.choice([cell for cell, tile in enumerate(board) if not tile])
        board[self.news[seat]] = 4 if self.rand.random() < 0.1 else 2


    def is_stuck(self, seat):
        """Is there nothing that a player can slide?"""
        board = self.boards[seat]
        return all(slide_board(board, direction)[0] == board for direction in range(4))


    def move(self, seat, move):
        board, points = slide_board(self.boards[seat], move_int(move, 'slide', 4))
        if board == self.boards[seat]:
            raise InvalidMove('Nothing slides that way')
        best = max(self.boards[seat])
        self.boards[seat] = board
        self.scores[seat] += points
        self.add_tile(seat)
        if max(board) > max(best, 64):
            self.event('powerup', f'{self.names[seat]} made {max(board)}!')
        self.check_stuck()


    def check_stuck(self):
        """End the game if no one can move"""
        if all(self.is_stuck(seat) for seat in self.seats()):
            self.timeout()


    def timeout(self):
        self.finish_scores(f'The biggest tile is {max(max(self.boards[seat]) for seat in self.seats())}')


    def left(self, seat):
        self.check_stuck()


    def status(self, seat):
        if seat is None:
            return ''
        return 'No more moves!' if self.is_stuck(seat) else 'Slide!'


    def prompt(self, seat):
        if seat is None:
            return 'Slide the tiles on your phone. Two that are the same merge, for as many points.'
        return 'You\'re stuck!' if self.is_stuck(seat) else 'Swipe to slide all of the tiles. Two that are the same merge.'


    def view(self, seat):
        if seat is None:
            return {'boards': self.boards}
        return {'board': self.boards[seat], 'new': self.news[seat]}
