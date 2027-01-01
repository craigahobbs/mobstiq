# Licensed under the MIT License
# https://github.com/craigahobbs/mobstiq/blob/main/LICENSE

"""
Murder at the Manor
"""

from ..game import InvalidMove, TurnGame, move_int


# The cards. Each game has some of them - these are the kinds, how many of each are in a game, and what they could be.
SUSPECTS = (
    ('🤵', 'Baron von Crumb'), ('🧑‍🍳', 'Chef Flambé'), ('🧙', 'Professor Fizzwick'), ('💂', 'Sergeant Snooze'), ('🧛', 'Count Backwards'),
    ('🤡', 'Giggles'), ('🥷', 'The Quiet Cousin'), ('🤠', 'Tex Mustang'), ('👵', 'Granny Knuckles'), ('👸', 'Lady Lah-di-dah')
)
WEAPONS = (
    ('🐟', 'Frozen Trout'), ('🌵', 'Angry Cactus'), ('🧀', 'Ancient Cheese'), ('🎺', 'Loud Trumpet'), ('🧦', 'Unwashed Sock'),
    ('🥖', 'Stale Baguette'), ('🪀', 'Runaway Yo-Yo'), ('🫖', 'Boiling Teapot'), ('🦆', 'Rubber Duck'), ('🎻', 'Squeaky Violin')
)
ROOMS = (
    ('🛁', 'Bathroom'), ('🎱', 'Game Room'), ('🌿', 'Greenhouse'), ('🍷', 'Wine Cellar'), ('🔭', 'Observatory'), ('🎹', 'Music Room'),
    ('🍰', 'Pantry'), ('🛏️', 'Guest Room'), ('🐴', 'Stables'), ('🏊', 'Swimming Pool'), ('🕰️', 'Clock Tower'), ('📚', 'Library')
)
KINDS = ((SUSPECTS, 6), (WEAPONS, 6), (ROOMS, 8))

# The first card of each kind, and the number of cards
STARTS = (0, 6, 12)
CARDS = 20

# Who's dead, and why
VICTIMS = ('Lord Mumbleton', 'Sir Loin', 'Lady Dreadful', 'The Duke of Dull', 'Colonel Kernel', 'Dame Drama')
MOTIVES = (
    'who never returned the lawnmower', 'who cheated at bingo', 'who ate the last slice of cake', 'who snored', 'who told the same joke '
    'every night', 'who changed the wifi password', 'who spoiled the ending', 'who put pineapple on everything'
)

# A detective's marks for who has a card - they aren't sure, they don't, or they do. They can only change those that they aren't sure of.
UNSURE = 0
NO = 1
YES = 2

# A detective that's wrong misses this many turns
WRONG_TURNS = 2

# How long a detective has to choose a card to show, and to accuse someone once they've seen it, in seconds
SHOW_SECONDS = 25
THINK_SECONDS = 20

# The number of questions that everyone can look back at
MAX_LOG = 12


class Mystery(TurnGame):
    INFO = {
        'name': 'mystery',
        'title': 'Murder at the Manor',
        'emoji': '🔎',
        'color': '#5a2a6e',
        'group': 'Table',
        'minPlayers': 3,
        'maxPlayers': 6,
        'computer': True,
        'fill': True,
        'description': 'Who did it, with what, and where? Ask the right questions, and be the first to solve the murder.',
        'rules': [
            'There\'s a card for each suspect, weapon, and room. Three are a secret - the killer, their weapon, and the scene of the '
            'crime. The rest are clues that the detectives have.',
            'In your turn, ask about one of each. The next detective that has any of them shows you one. The others only see who did, '
            'and who couldn\'t.',
            'Your phone is your notebook. It writes down what you know for sure, and you can add your own guesses.',
            f'Got it? Accuse! If you\'re right, you win. If you\'re wrong, you miss {WRONG_TURNS} turns.',
            'Computer detectives take the case if there are only one or two of you.'
        ]
    }
    SCORED = False


    def __init__(self, names, now, rand):
        super().__init__(names, now, rand)

        #: The cards, by kind - each is its emoji and its name
        self.cards = [card for cards, count in KINDS for card in rand.sample(cards, count)]
        self.victim = rand.choice(VICTIMS)
        self.motive = rand.choice(MOTIVES)

        #: The secret - a card of each kind
        self.secret = [start + rand.randrange(count) for start, (_, count) in zip(STARTS, KINDS)]

        #: The cards that each detective has, by seat, and the ones that everyone can see so that it's fair
        deck = [card for card in range(CARDS) if card not in self.secret]
        rand.shuffle(deck)
        size = len(deck) // len(names)
        self.hands = [sorted(deck[seat * size:(seat + 1) * size]) for seat in range(len(names))]
        self.public = sorted(deck[len(names) * size:])

        #: What each detective knows for sure, and what they think - the marks of who has each card, by seat and card
        self.known = [[self.get_first_marks(seat, card) for card in range(CARDS)] for seat in range(len(names))]
        self.notes = [{} for _ in names]

        #: What the detective is doing in their turn - "ask", wait for someone to "show" a card, or "think" about it
        self.phase = 'ask'

        #: The questions so far. The last is the one that's being answered.
        self.log = []

        #: The number of turns that each detective misses, and the last accusation
        self.misses = [0] * len(names)
        self.accusation = None
        self.event('gameover', f'{self.victim} is dead! Who did it?')


    def get_first_marks(self, seat, card):
        """Get what a detective knows about who has a card when the game starts"""
        if card in self.public:
            return [NO] * len(self.names)
        if card in self.hands[seat]:
            return [YES if other == seat else NO for other in range(len(self.names))]
        return [NO if other == seat else UNSURE for other in range(len(self.names))]


    def get_case(self, cards):
        """Get what someone would have done, in words"""
        suspect, weapon, room = (self.cards[card][1] for card in cards)
        return f'{suspect}, in the {room}, with the {weapon}'


    #
    # Moves
    #

    def move(self, seat, move):
        if 'note' in move:
            self.write_note(seat, move)
        elif self.phase != 'show':
            super().move(seat, move)
        else:
            card = move_int(move, 'show', CARDS)
            if seat != self.log[-1]['shower'] or card not in self.get_shows():
                raise InvalidMove("The card can't be shown")
            self.show(card)


    def take_turn(self, move):
        if 'accuse' in move:
            self.accuse(self.move_cards(move, 'accuse'))
        elif self.phase == 'ask':
            self.ask(self.move_cards(move, 'ask'))
        elif move.get('done') is True:
            self.end_turn()
        else:
            raise InvalidMove('The player has already asked')


    def move_cards(self, move, name):
        """Get a move's cards - one of each kind"""
        cards = move.get(name)
        if not isinstance(cards, list) or len(cards) != len(KINDS) or not all(
                isinstance(card, int) and start <= card < start + count for card, start, (_, count) in zip(cards, STARTS, KINDS)
        ):
            raise InvalidMove('There must be a card of each kind')
        return cards


    def write_note(self, seat, move):
        """Change a detective's guess about who has a card"""
        card, other = move_int(move, 'note', CARDS), move_int(move, 'seat', len(self.names))
        if self.known[seat][card][other] != UNSURE:
            raise InvalidMove('The player already knows')
        notes = self.notes[seat]
        notes[card, other] = (notes.get((card, other), UNSURE) + 1) % 3


    def ask(self, cards):
        """Ask about a card of each kind. The next detective that has any of them shows one."""
        question = {'asker': self.turn, 'cards': cards, 'cannot': [], 'shower': None, 'card': None}
        self.log.append(question)
        self.event('blip', f'Was it {self.get_case(cards)}?')
        for step in range(1, len(self.names)):
            other = (self.turn + step) % len(self.names)
            if set(cards) & set(self.hands[other]):
                question['shower'] = other
                break

            # Everyone knows that they don't have them
            question['cannot'].append(other)
            for known in self.known:
                for card in cards:
                    known[card][other] = NO

        # There may be nothing to choose
        if question['shower'] is None:
            self.phase = 'think'
            self.start_timer(THINK_SECONDS)
        elif len(self.get_shows()) == 1 or question['shower'] in self.gone:
            self.show(self.get_shows()[0])
        else:
            self.phase = 'show'
            self.start_timer(SHOW_SECONDS)


    def get_shows(self):
        """Get the cards that answer the last question"""
        question = self.log[-1]
        return [card for card in question['cards'] if card in self.hands[question['shower']]]


    def show(self, card):
        """Show a card to the detective that asked"""
        question = self.log[-1]
        question['card'] = card
        self.known[question['asker']][card] = [YES if other == question['shower'] else NO for other in range(len(self.names))]
        self.event('coin')
        self.phase = 'think'
        self.start_timer(THINK_SECONDS)


    def accuse(self, cards):
        """Accuse someone"""
        if cards == self.secret:
            self.finish([self.turn], f'It was {self.get_case(cards)} - all because of {self.victim}, {self.motive}.')
            return
        self.log.append({'asker': self.turn, 'cards': cards, 'wrong': True})
        self.misses[self.turn] = WRONG_TURNS
        self.event('powerdown', f'{self.names[self.turn]} says that it was {self.get_case(cards)}. Wrong!')
        self.end_turn()


    def end_turn(self):
        """It's the next detective's turn, if they aren't missing it"""
        self.stop_timer()
        self.phase = 'ask'
        self.turn = self.next_seat(self.turn)
        while self.misses[self.turn]:
            self.misses[self.turn] -= 1
            self.turn = self.next_seat(self.turn)


    def timeout(self):
        if self.phase == 'show':
            self.show(self.rand.choice(self.get_shows()))
        else:
            self.end_turn()


    def leave(self, seat):
        # A detective that leaves is still a witness, so it's not over until there's only one
        self.gone.add(seat)
        if len(self.seats()) == 1:
            self.finish(self.seats(), f'It was {self.get_case(self.secret)}.')
        elif seat == self.turn:
            self.end_turn()
        elif self.phase == 'show' and seat == self.log[-1]['shower']:
            self.show(self.get_shows()[0])


    #
    # State
    #

    def waiting(self):
        return [self.log[-1]['shower'] if self.phase == 'show' else self.turn]


    def prompt(self, seat):
        if seat is not None:
            return 'A ✓ is who has it. The killer, the weapon, and the room are what no one has.'
        name = self.names[self.turn]
        last = self.log[-1] if self.log else {}
        shower = last.get('shower')
        if self.phase == 'ask':
            wrong = f'{self.names[last["asker"]]} was wrong! ' if 'wrong' in last else ''
            return f'{wrong}{name} is choosing what to ask about'
        if self.phase == 'show':
            return f'{self.names[shower]} has at least one of these, and is choosing which one to show {name}'
        return f'No one can show {name} any of these!' if shower is None else f'{self.names[shower]} showed {name} one of these, in secret'


    def view(self, seat):
        view = {
            'victim': self.victim,
            'cards': self.cards,
            'starts': STARTS,
            'public': self.public,
            'phase': self.phase,
            'turn': self.turn,
            'misses': self.misses,

            # Only two detectives see the card
            'log': [
                question if seat in (question['asker'], question.get('shower')) else {**question, 'card': None}
                for question in self.log[-MAX_LOG:]
            ]
        }
        if self.winners is not None:
            view['secret'] = self.secret
        if seat is not None:
            view['hand'] = self.hands[seat]
            view['known'] = self.known[seat]
            view['notes'] = [
                [self.notes[seat].get((card, other), UNSURE) for other in range(len(self.names))] for card in range(CARDS)
            ]
            if self.phase == 'show' and seat == self.log[-1]['shower']:
                view['shows'] = self.get_shows()
        return view
