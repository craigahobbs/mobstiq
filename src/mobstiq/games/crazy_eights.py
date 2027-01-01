# Licensed under the MIT License
# https://github.com/craigahobbs/mobstiq/blob/main/LICENSE

"""
Crazy Eights
"""

from ..game import InvalidMove, TurnGame, move_choice


SUITS = 'SHDC'
RANKS = ('A', '2', '3', '4', '5', '6', '7', '8', '9', '10', 'J', 'Q', 'K')

# The cards that do something when they're played
ACTIONS = ('A', '2', '8', 'Q')


class CrazyEights(TurnGame):
    INFO = {
        'name': 'crazyEights',
        'title': 'Crazy Eights',
        'emoji': '🎴',
        'color': '#c62828',
        'group': 'Table',
        'minPlayers': 2,
        'maxPlayers': 6,
        'description': 'Match the card, hoard your eights, and empty your hand first.',
        'rules': [
            'Play a card with the same suit or rank as the top card. If you can\'t, draw one.',
            'An 8 is wild - play it on anything and choose the suit.',
            'A 2 makes the next player draw two. A queen skips them. An ace turns the game around.',
            'The first player with no cards wins.'
        ]
    }
    SCORED = False


    def __init__(self, names, now, rand):
        super().__init__(names, now, rand)
        self.deck = [rank + suit for suit in SUITS for rank in RANKS]
        rand.shuffle(self.deck)
        self.hands = [[] for _ in names]
        for seat in range(len(names)):
            self.draw_cards(seat, 7 if len(names) <= 3 else 5)

        # The played cards - the first isn't an action card
        first = next(card for card in self.deck if card[:-1] not in ACTIONS)
        self.deck.remove(first)
        self.pile = [first]
        self.suit = first[-1]
        self.step = 1
        self.drew = False
        self.note = None


    def draw_cards(self, seat, count):
        """Draw cards, if there are any, and return them"""
        cards = []
        for _ in range(count):
            if not self.deck:
                self.deck, self.pile = self.pile[:-1], self.pile[-1:]
                self.rand.shuffle(self.deck)
            if self.deck:
                cards.append(self.deck.pop())
        self.hands[seat].extend(cards)
        self.hands[seat].sort(key=lambda card: (SUITS.index(card[-1]), RANKS.index(card[:-1])))
        return cards


    def can_play(self, card):
        """Can the card be played on the top card?"""
        return card[:-1] == '8' or card[-1] == self.suit or card[:-1] == self.pile[-1][:-1]


    def take_turn(self, move):
        name = self.names[self.turn]
        hand = self.hands[self.turn]

        # Draw a card, or pass after drawing one?
        if move.get('draw'):
            if self.drew:
                raise InvalidMove('The player drew already')
            cards = self.draw_cards(self.turn, 1)
            self.event('drumHihat')
            self.note = f'{name} drew a card'
            self.drew = True
            if not any(self.can_play(card) for card in cards):
                self.pass_turn()
            return
        if move.get('pass'):
            if not self.drew:
                raise InvalidMove('The player must draw first')
            self.pass_turn()
            return

        # Play a card
        card = move_choice(move, 'card', hand)
        if not self.can_play(card):
            raise InvalidMove("The card doesn't match")
        rank = card[:-1]
        self.suit = move_choice(move, 'suit', SUITS) if rank == '8' else card[-1]
        hand.remove(card)
        self.pile.append(card)
        self.note = None
        if not hand:
            self.finish([self.turn], f'{name} is out of cards!')
            return
        self.play_action(rank)
        if len(hand) == 1:
            self.event('warning', f'{name} has one card left!')


    def play_action(self, rank):
        """Do what a played card does, and go to the next player"""
        other = self.next_seat(self.turn, self.step)
        sound = 'hit'
        if rank == '2':
            self.draw_cards(other, 2)
            self.note = f'{self.names[other]} draws two!'
        elif rank == 'Q':
            self.note = f'{self.names[other]} is skipped!'
        elif rank == 'A':
            self.step = -self.step
            self.note = 'Turn around!'
            other = self.next_seat(self.turn, self.step)
        elif rank == '8':
            self.note = 'Crazy eight!'
        else:
            sound = 'drumTomMid'
        self.event(sound)
        self.turn = other
        if rank in ('2', 'Q'):
            self.pass_turn()
        self.drew = False


    def pass_turn(self):
        """Go to the next player"""
        self.turn = self.next_seat(self.turn, self.step)
        self.drew = False


    def left(self, seat):
        # The player's cards go under the deck
        self.deck = self.hands[seat] + self.deck
        self.hands[seat] = []
        if seat == self.turn:
            self.pass_turn()


    def prompt(self, seat):
        if seat is None:
            return 'Get rid of all of your cards to win. 2 - draw two, Q - skip, A - turn around, 8 - wild'
        if seat != self.turn:
            return 'Get rid of all of your cards to win'
        if self.drew:
            return 'You can play that one, or pass'
        if any(self.can_play(card) for card in self.hands[seat]):
            top = self.pile[-1][:-1]
            suit = {'S': 'spade', 'H': 'heart', 'D': 'diamond', 'C': 'club'}[self.suit]
            return f'Play a {suit}, or an 8' if top == '8' else f'Play a {suit}, another {top}, or an 8'
        return 'Nothing matches. Draw a card.'


    def view(self, seat):
        view = {
            'top': self.pile[-1],
            'suit': self.suit,
            'step': self.step,
            'note': self.note,
            'counts': [len(hand) for hand in self.hands]
        }
        if seat is not None:
            is_turn = seat == self.turn and self.winners is None
            view['hand'] = self.hands[seat]
            view['plays'] = [card for card in self.hands[seat] if is_turn and self.can_play(card)]
            view['drew'] = is_turn and self.drew
        return view
