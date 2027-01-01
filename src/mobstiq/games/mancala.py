# Licensed under the MIT License
# https://github.com/craigahobbs/mobstiq/blob/main/LICENSE

"""
Mancala
"""

from ..game import InvalidMove, TurnGame, move_int


def sow_stones(pits, pit):
    """Get the pits after a player sows a pit's stones, whether the player goes again, and whether they captured stones"""
    pits = list(pits)
    start = pit // 7 * 7
    store, other_store = start + 6, (start + 13) % 14
    stones, pits[pit] = pits[pit], 0
    while stones:
        pit = (pit + 1) % 14
        if pit != other_store:
            pits[pit] += 1
            stones -= 1

    # Capture?
    is_capture = start <= pit < store and pits[pit] == 1 and pits[12 - pit] > 0
    if is_capture:
        pits[store] += 1 + pits[12 - pit]
        pits[pit] = pits[12 - pit] = 0

    # Game over? The stones that are left are the players' whose side they're on.
    sides = [sum(pits[0:6]), sum(pits[7:13])]
    if not all(sides):
        pits = [0] * 6 + [pits[6] + sides[0]] + [0] * 6 + [pits[13] + sides[1]]
    return pits, pit == store, is_capture


class Mancala(TurnGame):
    INFO = {
        'name': 'mancala',
        'title': 'Mancala',
        'emoji': '🫘',
        'color': '#8d5524',
        'group': 'Classics',
        'minPlayers': 2,
        'maxPlayers': 2,
        'computer': True,
        'description': 'Scoop up your stones and sow them around the board.',
        'rules': [
            'Pick one of your pits. Its stones are sown one by one around the board, including your store but not theirs.',
            'If your last stone lands in your store, go again.',
            'If it lands in an empty pit of yours, capture it and the stones across from it.',
            'The game ends when a player\'s pits are empty. The most stones wins.'
        ]
    }
    POINTS = ('stone', 'stones')


    def __init__(self, names, now, rand):
        super().__init__(names, now, rand)

        # The first player's six pits and store, then the second player's - stones are sown in this order
        self.pits = ([4] * 6 + [0]) * 2
        self.last = None

        # Did the last stone land in the current player's store, so that they go again?
        self.is_again = False


    def take_turn(self, move):
        pit = self.turn * 7 + move_int(move, 'pit', 6)
        if not self.pits[pit]:
            raise InvalidMove('The pit is empty')
        self.last = pit
        self.pits, self.is_again, is_capture = sow_stones(self.pits, pit)
        self.scores = [self.pits[6], self.pits[13]]
        if sum(self.scores) == 48:
            self.finish_scores()
        elif self.is_again:
            self.event('success', f'{self.names[self.turn]} goes again!')
        else:
            self.event('coin' if is_capture else 'drumTomLow')
            self.turn = self.next_seat(self.turn)


    def prompt(self, seat):
        if seat is None:
            return f'Get the most stones in your store. {self.names[0]} has the bottom row, and {self.names[1]} has the top.'
        if seat != self.turn:
            return None
        if self.is_again:
            return 'You ended in your store, so go again!'
        return 'Tap one of your pits. Its stones go around, one in each pit.'


    def view(self, seat):
        return {'pits': self.pits, 'last': self.last}
