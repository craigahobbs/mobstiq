# Licensed under the MIT License
# https://github.com/craigahobbs/mobstiq/blob/main/LICENSE

"""
Memory Match
"""

from ..game import InvalidMove, TurnGame, move_int


# How long two cards that don't match are shown, in seconds
SHOW_SECONDS = 1.6

# The number of pairs
PAIRS = 15

FACES = '🐶🐱🦊🐼🐸🐵🦁🐷🐨🐙🦄🐝🦋🐢🦀🍎🍌🍇🍓🍕🍩🎈🎁🚀🚗⚽🎸👻🤖🌈🔥🌵'


class Memory(TurnGame):
    INFO = {
        'name': 'memory',
        'title': 'Memory Match',
        'emoji': '🃏',
        'color': '#ad1457',
        'group': 'Puzzles',
        'minPlayers': 1,
        'maxPlayers': 6,
        'underdogs': True,
        'description': 'Where was that penguin? Find the pairs before anyone else.',
        'rules': [
            'Flip two cards. If they match, you keep them - and go again.',
            'If they don\'t, everyone gets a quick look before they flip back.',
            'The most pairs wins. On your own, try to finish in the fewest turns.'
        ]
    }
    POINTS = ('pair', 'pairs')


    def __init__(self, names, now, rand):
        super().__init__(names, now, rand)
        faces = rand.sample(FACES, PAIRS) * 2
        rand.shuffle(faces)
        self.faces = faces

        # The seats of the players that found each card, and the cards that are flipped
        self.owners = [None] * len(faces)
        self.flipped = []
        self.player = 0
        self.turns = 0


    def take_turn(self, move):
        card = move_int(move, 'card', len(self.faces))
        if self.owners[card] is not None or card in self.flipped:
            raise InvalidMove('The card is flipped already')
        self.flipped.append(card)
        if len(self.flipped) == 1:
            self.event('blip')
            return

        # Two cards are flipped...
        self.turns += 1
        if self.faces[self.flipped[0]] == self.faces[card]:
            for flipped_card in self.flipped:
                self.owners[flipped_card] = self.turn
            self.flipped = []
            self.scores[self.turn] += 1
            if None not in self.owners:
                self.finish_scores(f'All {PAIRS} pairs in {self.turns} turns')
            else:
                self.event('coin')
        else:
            self.event('drumTomLow')
            self.player = self.turn
            self.turn = None
            self.start_timer(SHOW_SECONDS, False)


    def timeout(self):
        self.flipped = []
        self.turn = self.next_seat(self.player)


    def left(self, seat):
        # Flip back the player's card, if any
        if seat == self.turn:
            self.flipped = []
        super().left(seat)


    def status(self, seat):
        return 'Not a match' if self.turn is None else super().status(seat)


    def prompt(self, seat):
        if self.turn is None:
            return 'Remember them!'
        if seat is None:
            return 'Find the most pairs. If you find one, go again.' if len(self.names) > 1 else 'Find all of the pairs'
        if seat != self.turn:
            return 'Remember where they are!'
        return 'Now find its match' if self.flipped else 'Flip a card'


    def view(self, seat):
        return {
            'cards': [
                self.faces[card] if card in self.flipped or owner is not None else None
                for card, owner in enumerate(self.owners)
            ],
            'owners': self.owners
        }
