# Licensed under the MIT License
# https://github.com/craigahobbs/mobstiq/blob/main/LICENSE

"""
Yacht
"""

from ..game import Game, InvalidMove, move_choice, move_int


UPPER = ('ones', 'twos', 'threes', 'fours', 'fives', 'sixes')
CATEGORIES = UPPER + ('threeKind', 'fourKind', 'fullHouse', 'smallStraight', 'largeStraight', 'yacht', 'chance')

# The number of rolls each round
ROLLS = 3

# The bonus, and the total of the upper categories to get it
BONUS = 35
BONUS_TOTAL = 63


def score_dice(category, dice):
    """Get the score for the dice in a category"""
    counts = sorted(dice.count(face) for face in set(dice))
    faces = ''.join(str(face) for face in sorted(set(dice)))
    if category in UPPER:
        face = UPPER.index(category) + 1
        return face * dice.count(face)
    elif category == 'fullHouse':
        return 25 if counts == [2, 3] else 0
    elif category == 'smallStraight':
        return 30 if any(straight in faces for straight in ('1234', '2345', '3456')) else 0
    elif category == 'largeStraight':
        return 40 if faces in ('12345', '23456') else 0
    elif category == 'yacht':
        return 50 if counts == [5] else 0
    return sum(dice) if counts[-1] >= {'threeKind': 3, 'fourKind': 4, 'chance': 1}[category] else 0


def get_bonus(card):
    """Get a scorecard's bonus"""
    return BONUS if sum(card.get(category, 0) for category in UPPER) >= BONUS_TOTAL else 0


class Yacht(Game):
    INFO = {
        'name': 'yacht',
        'title': 'Yacht',
        'emoji': '🎲',
        'color': '#00796b',
        'group': 'Table',
        'minPlayers': 1,
        'maxPlayers': 8,
        'description': 'Five dice, three rolls, and thirteen ways to regret your choices.',
        'rules': [
            f'Everyone rolls their own dice at the same time, up to {ROLLS} times each round. Tap the dice you want to keep.',
            'Then score them in one of your thirteen categories. Each can only be used once.',
            'A full house is three of one number and two of another. A small straight is four numbers in a row, and a large one is five.',
            f'Score {BONUS_TOTAL} in ones through sixes for {BONUS} bonus points. The highest total wins.'
        ]
    }


    def __init__(self, names, now, rand):
        super().__init__(names, now, rand)
        self.round = 1

        # Each player's dice, the dice they're keeping, and the number of times they've rolled
        self.dice = [[] for _ in names]
        self.held = [[] for _ in names]
        self.rolls = [0] * len(names)

        # Each player's map of category to score, and the last category they scored
        self.cards = [{} for _ in names]
        self.last = [None] * len(names)


    def waiting(self):
        return [seat for seat in self.seats() if len(self.cards[seat]) < self.round]


    def move(self, seat, move):
        if seat not in self.waiting():
            raise InvalidMove('The player is done with the round')
        dice, held = self.dice[seat], self.held[seat]
        if move.get('roll'):
            if self.rolls[seat] == ROLLS:
                raise InvalidMove('There are no rolls left')
            self.rolls[seat] += 1
            self.dice[seat] = [dice[die] if die in held else self.rand.randint(1, 6) for die in range(5)]
            if score_dice('yacht', self.dice[seat]):
                self.event('powerup', f'{self.names[seat]} has a yacht!')
            else:
                self.event('drumSnare')
            return

        # Keep dice or score them
        if not dice:
            raise InvalidMove('The player must roll first')
        if 'hold' in move:
            die = move_int(move, 'hold', 5)
            self.held[seat] = [other for other in held if other != die] if die in held else [*held, die]
            return
        category = move_choice(move, 'score', CATEGORIES)
        card = self.cards[seat]
        if category in card:
            raise InvalidMove('The category is used')
        card[category] = score_dice(category, dice)
        self.scores[seat] = sum(card.values()) + get_bonus(card)
        self.last[seat] = category
        self.dice[seat] = []
        self.held[seat] = []
        self.rolls[seat] = 0
        self.event('coin' if card[category] else 'powerdown')
        self.check_round()


    def check_round(self):
        """Start the next round if everyone's done with this one"""
        if not self.waiting():
            if self.round == len(CATEGORIES):
                self.finish_scores()
            else:
                self.round += 1


    def left(self, seat):
        self.check_round()


    def status(self, seat):
        if seat is None:
            return f'Round {self.round} of {len(CATEGORIES)}'
        if seat not in self.waiting():
            return 'Waiting for the others…'
        rolls = ROLLS - self.rolls[seat]
        return f'{rolls} roll{"" if rolls == 1 else "s"} left' if rolls else 'Choose a category'


    def prompt(self, seat):
        if seat is None:
            return 'Score your dice in a different category each round. The highest total wins.'
        if seat not in self.waiting():
            return None
        if not self.rolls[seat]:
            return 'Roll the dice!'
        if self.rolls[seat] < ROLLS:
            return 'Tap the dice to keep, and roll the rest - or score them now'
        return 'Tap where to score your dice. You can only use each one once.'


    def view(self, seat):
        if seat is None:
            return {'round': self.round, 'dice': self.dice, 'held': self.held, 'last': [
                {'category': last, 'score': card[last]} if last is not None else None for card, last in zip(self.cards, self.last)
            ]}
        card = self.cards[seat]
        return {
            'dice': self.dice[seat],
            'held': self.held[seat],
            'rolls': ROLLS - self.rolls[seat],
            'rolling': seat in self.waiting(),
            'card': card,
            'bonus': get_bonus(card),
            'options': {
                category: score_dice(category, self.dice[seat]) for category in CATEGORIES
                if self.dice[seat] and category not in card
            }
        }
