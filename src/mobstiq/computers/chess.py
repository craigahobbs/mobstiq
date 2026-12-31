# Licensed under the MIT License
# https://github.com/craigahobbs/mobstiq/blob/main/LICENSE

"""
The Chess computer player
"""

from ..games.chess import CASTLES, castle_targets, is_check, move_piece, piece_targets
from .search import WIN, Position, choose_move


# What the pieces are worth, in hundredths of a pawn
PIECES = {'p': 100, 'n': 320, 'b': 330, 'r': 500, 'q': 900, 'k': 0}

# What a pawn that's on each row is worth, from its player's side of the board
PAWN_ROWS = (0, 0, 4, 12, 25, 50, 90, 0)

# The pieces that are left, other than the pawns, in the endgame. A king hides until then.
ENDGAME = 2700

# A capture that can't make up for being this far behind isn't worth a look
HOPE = 150

# The computer agrees to a draw if it's this far behind
DRAW_SCORE = -100

CORNERS = {0, 4, 7, 56, 60, 63}


def get_value(piece, cell):
    """Get what a white piece on a cell is worth"""
    row, column = 7 - cell // 8, cell % 8
    middle = min(row, 7 - row) + min(column, 7 - column)
    if piece == 'p':
        value = PAWN_ROWS[row] + (4 * min(column, 7 - column) if row in (3, 4) else -12 if row == 1 and column in (3, 4) else 0)
    elif piece == 'n':
        value = 9 * middle - 30
    elif piece == 'b':
        value = 5 * middle - (15 if row == 0 else 5)
    elif piece == 'r':
        value = 3 * min(column, 7 - column) + (20 if row == 6 else 0)
    elif piece == 'q':
        value = 2 * middle
    else:
        value = (30 if column in (1, 2, 6) else 0) - (20 * row) - (15 if column in (3, 5) else 0)
    return PIECES[piece] + value


# What each piece on each cell is worth to white
VALUES = {
    '.': [0] * 64,
    **{piece.upper(): [get_value(piece, cell) for cell in range(64)] for piece in PIECES},
    **{piece: [-get_value(piece, cell ^ 56) for cell in range(64)] for piece in PIECES}
}

# What each piece is worth, for either player
WORTH = {'.': 0, **PIECES, **{piece.upper(): value for piece, value in PIECES.items()}}

# The pieces that aren't pawns
FORCE = {piece: 0 if piece in 'Pp' else value for piece, value in WORTH.items()}


class ChessPosition(Position):
    __slots__ = ('board', 'castling', 'en_passant', 'value', 'force', 'positions')

    LEVELS = ((1, 2000, 0.35), (2, 20000, 0.1), (8, 60000, 0))


    def __init__(self, turn, board, castling, en_passant, value, force, positions=None):
        super().__init__(turn)
        self.board = board
        self.castling = castling
        self.en_passant = en_passant

        #: What the board is worth to white, and what's left of the pieces that aren't pawns
        self.value = value
        self.force = force

        #: The positions that have been on the board, for the position that the computer looks ahead from
        self.positions = positions


    @classmethod
    def start(cls, game):
        value = sum(VALUES[piece][cell] for cell, piece in enumerate(game.board))
        return cls(
            game.turn, game.board, game.castling, game.en_passant, value, sum(FORCE[piece] for piece in game.board), game.positions
        )


    @staticmethod
    def move_args(move):
        return {'from': move[0], 'to': move[1]}


    def get_targets(self, is_capture=False):
        """
        Get the list of tuples of how good a move looks, and the move's cells - of every move, or only of the captures. A move may
        leave the king in check.
        """
        board = self.board
        is_white = self.turn == 0
        sign = 1 if is_white else -1
        moves = []
        for source, piece in enumerate(board):
            if piece != '.' and piece.isupper() == is_white:
                values = VALUES[piece]
                for target in piece_targets(board, source, self.en_passant):
                    if not is_capture or board[target] != '.':
                        worth = WORTH[board[target]]
                        look = sign * (values[target] - values[source]) + (1000 + 10 * worth - WORTH[piece] if worth else 0)
                        moves.append((look, source, target))
        return moves


    def moves(self):
        is_white = self.turn == 0
        moves = self.get_targets()
        if self.castling:
            king = self.board.index('K' if is_white else 'k')
            moves.extend((50, king, target) for target in castle_targets(self.board, self.castling, is_white))
        moves.sort(reverse=True)
        for _, source, target in moves:
            if not is_check(move_piece(self.board, source, target), is_white):
                yield source, target


    def play(self, move):
        source, target = move
        board = self.board
        piece, taken = board[source], board[target]
        after = move_piece(board, source, target)

        # A pawn may be promoted, or capture the pawn that it passes. A king may bring its rook with it.
        value = self.value + VALUES[after[target]][target] - VALUES[piece][source] - VALUES[taken][target]
        force = self.force + FORCE[after[target]] - FORCE[piece] - FORCE[taken]
        en_passant = None
        if piece in 'Pp':
            if abs(target - source) == 16:
                en_passant = (source + target) // 2
            elif target == self.en_passant:
                near = target + (8 if piece == 'P' else -8)
                value -= VALUES[board[near]][near]
        elif piece in 'Kk' and abs(target - source) == 2:
            rook_source, rook_target = next(castle[2:4] for castle in CASTLES.values() if castle[:2] == move)
            value += VALUES[after[rook_target]][rook_target] - VALUES[after[rook_target]][rook_source]

        # A king or rook that moved, or a rook that was captured, can't castle
        castling = self.castling
        if castling and (source in CORNERS or target in CORNERS):
            castling = ''.join(right for right in castling if not {source, target} & {CASTLES[right][0], CASTLES[right][2]})
        return ChessPosition(1 - self.turn, after, castling, en_passant, value, force)


    def first_play(self, move):
        # A position that's been on the board before is the start of a draw by repetition
        position = self.play(move)
        for board, turn, _, _ in self.positions:
            if turn == position.turn and board == ''.join(position.board):
                position.turn = None
        return position


    def score(self, seat):
        if self.turn is None:
            return 0
        value = self.value
        if self.force <= ENDGAME:
            # The kings come out, and the player that's ahead chases the other's into a corner
            white, black = self.board.index('K'), self.board.index('k')
            value += 10 * (get_middle(white) - get_middle(black)) - VALUES['K'][white] - VALUES['k'][black]
            if abs(value) > 300:
                loser = black if value > 0 else white
                distance = abs(white // 8 - black // 8) + abs(white % 8 - black % 8)
                chase = 12 * (6 - get_middle(loser)) - 5 * distance
                value += chase if value > 0 else -chase
        return value if seat == 0 else -value


    def settle(self, search, seat, low, high):
        # Look at the captures, until there are no more that are any good. The player can always do something else.
        best = self.score(seat)
        is_own = self.turn == seat
        if is_own:
            low = max(low, best)
        else:
            high = min(high, best)
        if low >= high:
            return best
        hope = (low - best if is_own else best - high) - HOPE
        for _, source, target in sorted(self.get_targets(is_capture=True), reverse=True):
            if self.board[target] in 'Kk':
                return WIN if is_own else -WIN
            if WORTH[self.board[target]] >= hope:
                search.count()
                score = self.play((source, target)).settle(search, seat, low, high)
                if is_own:
                    best = max(best, score)
                    low = max(low, best)
                else:
                    best = min(best, score)
                    high = min(high, best)
                if low >= high:
                    break
        return best


    def stuck(self, seat):
        # Checkmate, or a stalemate?
        if is_check(self.board, self.turn == 0):
            return -WIN if self.turn == seat else WIN
        return 0


def choose(game, seat, level, rand):
    """Choose a move for a player, at a level. If the level is None, it's the best move."""
    if game.draw_offer == 1 - seat and ChessPosition.start(game).score(seat) <= DRAW_SCORE:
        return {'draw': True}
    return choose_move(ChessPosition, game, seat, level, rand)


def get_middle(cell):
    """Get how close a cell is to the middle of the board - zero is a corner"""
    row, column = divmod(cell, 8)
    return min(row, 7 - row) + min(column, 7 - column)
