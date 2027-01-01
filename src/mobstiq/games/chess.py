# Licensed under the MIT License
# https://github.com/craigahobbs/mobstiq/blob/main/LICENSE

"""
Chess
"""

from collections import Counter

from ..game import InvalidMove, TurnGame, get_rays, move_choice, move_int


# The directions that the pieces move, as row and column steps
STRAIGHT = ((-1, 0), (0, -1), (0, 1), (1, 0))
DIAGONAL = ((-1, -1), (-1, 1), (1, -1), (1, 1))
STEPS = {
    'n': ((-2, -1), (-2, 1), (-1, -2), (-1, 2), (1, -2), (1, 2), (2, -1), (2, 1)),
    'b': DIAGONAL,
    'r': STRAIGHT,
    'q': STRAIGHT + DIAGONAL,
    'k': STRAIGHT + DIAGONAL
}

# The castling moves, by castling right - the king's cells, the rook's cells, and the cells that must be empty
CASTLES = {
    'K': (60, 62, 63, 61, (61, 62)),
    'Q': (60, 58, 56, 59, (57, 58, 59)),
    'k': (4, 6, 7, 5, (5, 6)),
    'q': (4, 2, 0, 3, (1, 2, 3))
}


# The lines of cells that each piece can move along, by piece and cell
RAYS = {
    piece: [get_rays(cell, steps, 1 if piece in 'nk' else 7) for cell in range(64)] for piece, steps in STEPS.items()
}

# The cells that a white, and a black, pawn captures a cell from
PAWN_CELLS = {
    is_white: [[near for (near,) in get_rays(cell, ((step, -1), (step, 1)), 1)] for cell in range(64)]
    for is_white, step in ((True, 1), (False, -1))
}


def piece_targets(board, cell, en_passant=None):
    """Yield the cells that a piece can move to, whether or not its king is then in check. Castling isn't included."""
    piece = board[cell]
    is_white = piece.isupper()
    row, column = divmod(cell, 8)
    if piece in 'Pp':
        step = -8 if is_white else 8
        if board[cell + step] == '.':
            yield cell + step
            if row == (6 if is_white else 1) and board[cell + 2 * step] == '.':
                yield cell + 2 * step
        for side in (-1, 1):
            if 0 <= column + side < 8:
                target = cell + step + side
                if target == en_passant or (board[target] != '.' and board[target].isupper() != is_white):
                    yield target
        return
    for ray in RAYS[piece.lower()][cell]:
        for target in ray:
            if board[target] == '.':
                yield target
            else:
                if board[target].isupper() != is_white:
                    yield target
                break


def is_attacked(board, cell, is_white):
    """Can a white (or black) piece capture on a cell?"""
    if ('P' if is_white else 'p') in [board[near] for near in PAWN_CELLS[is_white][cell]]:
        return True

    # Look out from the cell for a piece that moves the way that we're looking
    for kind, pieces in (('n', 'n'), ('b', 'bq'), ('r', 'rq'), ('k', 'k')):
        pieces = pieces.upper() if is_white else pieces
        for ray in RAYS[kind][cell]:
            for near in ray:
                if board[near] != '.':
                    if board[near] in pieces:
                        return True
                    break
    return False


def is_check(board, is_white):
    """Is the white (or black) king in check?"""
    return is_attacked(board, board.index('K' if is_white else 'k'), not is_white)


def castle_targets(board, castling, is_white):
    """Yield the cells that a king can castle to"""
    for right in castling:
        king_source, king_target, _, rook_target, empty = CASTLES[right]
        if right.isupper() == is_white and all(board[cell] == '.' for cell in empty):
            # The king can't castle out of, through, or into check
            if not any(is_attacked(board, cell, not is_white) for cell in (king_source, rook_target, king_target)):
                yield king_target


def move_piece(board, source, target, promote='q'):
    """Get the board after a piece moves"""
    board = list(board)
    piece = board[source]
    is_white = piece.isupper()
    if piece in 'Pp':
        # A pawn that moves diagonally to an empty cell captures the pawn it passes
        if (target - source) % 8 and board[target] == '.':
            board[target + (8 if is_white else -8)] = '.'
        if target // 8 in (0, 7):
            piece = promote.upper() if is_white else promote
    elif piece in 'Kk':
        # A king that moves two columns brings its rook with it
        for king_source, king_target, rook_source, rook_target, _ in CASTLES.values():
            if (source, target) == (king_source, king_target):
                board[rook_target] = board[rook_source]
                board[rook_source] = '.'
    board[target] = piece
    board[source] = '.'
    return board


class Chess(TurnGame):
    INFO = {
        'name': 'chess',
        'title': 'Chess',
        'emoji': '♞',
        'color': '#6d4c41',
        'group': 'Classics',
        'minPlayers': 2,
        'maxPlayers': 2,
        'computer': True,
        'description': 'The game of kings, with all of the rules.',
        'rules': [
            'White moves first. Tap a piece to see where it can move, then tap where it goes.',
            'Checkmate the king to win. Castling, en passant, and promotion are all here.',
            'It\'s a draw by stalemate, by threefold repetition, by fifty quiet moves, or if you both agree.'
        ]
    }
    SCORED = False


    def __init__(self, names, now, rand):
        super().__init__(names, now, rand)

        # The board, from white's far left - white's pieces are uppercase
        self.board = list('rnbqkbnrpppppppp' + '.' * 32 + 'PPPPPPPPRNBQKBNR')
        self.castling = 'KQkq'
        self.en_passant = None
        self.quiet = 0
        self.last = []
        self.taken = []
        self.draw_offer = None
        self.moves = self.legal_moves()

        # The number of times that each position has been on the board
        self.positions = Counter([self.position()])


    def legal_moves(self):
        """Get the map of the current player's cells that can move to the cells that they can move to"""
        is_white = self.turn == 0
        moves = {}
        for cell, piece in enumerate(self.board):
            if piece != '.' and piece.isupper() == is_white:
                targets = [
                    target for target in piece_targets(self.board, cell, self.en_passant)
                    if not is_check(move_piece(self.board, cell, target), is_white)
                ]
                if piece in 'Kk':
                    targets.extend(castle_targets(self.board, self.castling, is_white))
                if targets:
                    moves[cell] = targets
        return moves


    def take_turn(self, move):
        # Offer, or accept, a draw?
        if move.get('draw'):
            if self.draw_offer == self.next_seat(self.turn):
                self.finish([0, 1], 'Draw by agreement')
            else:
                self.draw_offer = self.turn
                self.event('blip', f'{self.names[self.turn]} offers a draw')
            return

        # Move the piece
        source, target = move_int(move, 'from', 64), move_int(move, 'to', 64)
        promote = move_choice(move, 'promote', ('q', 'r', 'b', 'n')) if 'promote' in move else 'q'
        if target not in self.moves.get(source, ()):
            raise InvalidMove("The piece can't move there")
        piece = self.board[source]
        pieces = Counter(self.board)
        self.board = move_piece(self.board, source, target, promote)
        taken = [taken for taken in pieces - Counter(self.board) if taken.isupper() != piece.isupper()]
        self.taken.extend(taken)
        self.last = [source, target]
        self.quiet = 0 if taken or piece in 'Pp' else self.quiet + 1
        if self.draw_offer != self.turn:
            self.draw_offer = None

        # A king or rook that moved, or a rook that was captured, can't castle
        self.castling = ''.join(
            right for right in self.castling if not {source, target} & {CASTLES[right][0], CASTLES[right][2]}
        )

        # A pawn that moved two rows can be captured by a pawn beside it, as if it had moved one row
        self.en_passant = None
        if piece in 'Pp' and abs(target - source) == 16:
            enemy = 'p' if piece == 'P' else 'P'
            if any(target // 8 == side // 8 and self.board[side] == enemy for side in (target - 1, target + 1)):
                self.en_passant = (source + target) // 2

        self.turn = self.next_seat(self.turn)
        self.moves = self.legal_moves()
        self.check_over(taken)


    def position(self):
        """Get the current position - it's not only the board, but everything that a player could do with it"""
        return (''.join(self.board), self.turn, self.castling, self.en_passant)


    def check_over(self, taken):
        """End the game if it's over"""
        position = self.position()
        self.positions[position] += 1
        is_checked = is_check(self.board, self.turn == 0)
        pieces = ''.join(self.board).replace('.', '').lower().replace('k', '')
        if not self.moves:
            if is_checked:
                self.finish([self.next_seat(self.turn)], 'Checkmate!')
            else:
                self.finish([0, 1], 'Draw by stalemate')
        elif pieces in ('', 'b', 'n'):
            self.finish([0, 1], 'Draw - not enough pieces to checkmate')
        elif self.positions[position] == 3:
            self.finish([0, 1], 'Draw by repetition')
        elif self.quiet == 100:
            self.finish([0, 1], 'Draw by the fifty-move rule')
        elif is_checked:
            self.event('warning', 'Check!')
        else:
            self.event('hit' if taken else 'drumTomMid')


    def prompt(self, seat):
        if seat is None:
            return f'{self.names[0]} is white, and {self.names[1]} is black. Trap the king to win.'
        color = 'black' if seat else 'white'
        if seat != self.turn:
            return f'You\'re {color}'
        if is_check(self.board, not seat):
            return 'You\'re in check! Get your king out of danger.'
        return f'You\'re {color}. Tap a piece to see where it can go.'


    def view(self, seat):
        is_white = self.turn == 0
        return {
            'board': ''.join(self.board),
            'last': self.last,
            'check': self.board.index('K' if is_white else 'k') if is_check(self.board, is_white) else None,
            'taken': ''.join(self.taken),
            'draw': self.draw_offer,
            'moves': {str(cell): targets for cell, targets in self.moves.items()} if seat == self.turn else {}
        }
