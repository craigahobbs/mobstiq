# Licensed under the MIT License
# https://github.com/craigahobbs/mobstiq/blob/main/LICENSE

"""
Checkers
"""

from ..game import COLORS, InvalidMove, TurnGame, move_int


# The number of moves with no capture, and no man moved, that ends the game in a draw
QUIET_MOVES = 80


def piece_targets(cells, cell):
    """Get the cells that a piece can step to, and the cells that it can jump to"""
    piece = cells[cell]
    row, column = divmod(cell, 8)
    steps, jumps = [], []
    for row_step in (-1, 1) if piece >= 2 else (-1,) if piece == 0 else (1,):
        for column_step in (-1, 1):
            if 0 <= row + row_step < 8 and 0 <= column + column_step < 8:
                near = (row + row_step) * 8 + column + column_step
                if cells[near] is None:
                    steps.append(near)
                elif cells[near] % 2 != piece % 2 and 0 <= row + 2 * row_step < 8 and 0 <= column + 2 * column_step < 8:
                    far = (row + 2 * row_step) * 8 + column + 2 * column_step
                    if cells[far] is None:
                        jumps.append(far)
    return steps, jumps


def legal_moves(cells, seat, jumper):
    """Get the map of a player's cells that can move to the cells that they can move to - only the jumper can move, if there is one"""
    sources = [cell for cell in range(64) if cells[cell] is not None and cells[cell] % 2 == seat] if jumper is None else [jumper]
    targets = {cell: piece_targets(cells, cell) for cell in sources}
    jumps = {cell: jumps for cell, (_, jumps) in targets.items() if jumps}
    return jumps or {cell: steps for cell, (steps, _) in targets.items() if steps}


def move_piece(cells, source, target):
    """Get the cells after a piece moves, the piece if it must keep jumping, and whether it was kinged"""
    cells = list(cells)
    piece = cells[source]
    is_king = piece < 2 and target // 8 == (0 if piece == 0 else 7)
    cells[source] = None
    cells[target] = piece + 2 if is_king else piece

    # A piece that jumps must keep jumping if it can - unless it was just kinged
    jumper = None
    if abs(source // 8 - target // 8) == 2:
        cells[(source + target) // 2] = None
        if not is_king and piece_targets(cells, target)[1]:
            jumper = target
    return cells, jumper, is_king


class Checkers(TurnGame):
    INFO = {
        'name': 'checkers',
        'title': 'Checkers',
        'emoji': '👑',
        'color': '#b3261e',
        'group': 'Classics',
        'minPlayers': 2,
        'maxPlayers': 2,
        'computer': True,
        'description': 'Jump, jump again, and get kinged.',
        'rules': [
            'Move diagonally forward, on the dark squares. Jump over their pieces to capture them.',
            'If you can jump, you must - and you keep jumping with that piece while you can.',
            'Reach the far side to become a king, which moves backward too.',
            'You win when they have no pieces left, or can\'t move.'
        ]
    }
    SCORED = False


    def __init__(self, names, now, rand):
        super().__init__(names, now, rand)

        # A piece is its player's seat - plus two, if it's a king. The first player starts at the bottom and moves up.
        self.cells = [None] * 64
        for cell in range(64):
            row, column = divmod(cell, 8)
            if (row + column) % 2 and row not in (3, 4):
                self.cells[cell] = 1 if row < 3 else 0
        self.last = []
        self.quiet = 0

        # The piece that must keep jumping, if any
        self.jumper = None
        self.moves = legal_moves(self.cells, self.turn, self.jumper)


    def take_turn(self, move):
        source, target = move_int(move, 'from', 64), move_int(move, 'to', 64)
        if target not in self.moves.get(source, ()):
            raise InvalidMove("The piece can't move there")

        # Move the piece
        is_jump = abs(source // 8 - target // 8) == 2
        self.quiet = self.quiet + 1 if self.cells[source] >= 2 and not is_jump else 0
        self.cells, self.jumper, is_king = move_piece(self.cells, source, target)
        self.last = [source, target]
        self.event('powerup' if is_king else 'hit' if is_jump else 'drumTomMid')

        # Next player, if they can move
        if self.jumper is None:
            self.turn = self.next_seat(self.turn)
        self.moves = legal_moves(self.cells, self.turn, self.jumper)
        if not self.moves:
            name = self.names[self.turn]
            is_out = not any(cell is not None and cell % 2 == self.turn for cell in self.cells)
            self.finish([self.next_seat(self.turn)], f'{name} has no pieces left' if is_out else f'{name} has nowhere to go')
        elif self.quiet >= QUIET_MOVES:
            self.finish([0, 1], 'No captures in a long time')


    def prompt(self, seat):
        if seat is None:
            return 'Take all of their pieces, or leave them with nowhere to go'
        if seat != self.turn:
            return f'You\'re {COLORS[seat]}'
        if self.jumper is not None:
            return 'Keep jumping!'
        if any(abs(source // 8 - target // 8) == 2 for source, targets in self.moves.items() for target in targets):
            return 'You can jump, so you have to'
        return f'You\'re {COLORS[seat]}. Tap a piece, and then where it goes.'


    def view(self, seat):
        return {
            'cells': self.cells,
            'last': self.last,
            'jumper': self.jumper,
            'moves': {str(cell): targets for cell, targets in self.moves.items()} if seat == self.turn else {}
        }
