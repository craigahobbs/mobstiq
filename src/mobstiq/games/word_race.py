# Licensed under the MIT License
# https://github.com/craigahobbs/mobstiq/blob/main/LICENSE

"""
Word Race
"""

from collections import Counter

from ..game import TIMES, InvalidMove, RoundGame, move_text


ROUNDS = 3
ROUND_SECONDS = 180

# The number of guesses, and the points for each guess that's left after the word is found
GUESSES = 6
GUESS_POINTS = 10

# The points for finding the word, and for finding it first
WORD_POINTS = 50
FIRST_POINTS = 20

# The last word's points are multiplied
LAST_MULTIPLE = 2

# The most time that's left once a player finds the word, in seconds
FOUND_SECONDS = 45

WORDS = (
    'ABOUT ACTOR ADULT ALARM ALBUM ALIEN ANGEL ANGRY ANKLE APPLE APRON ARENA ARROW BACON BADGE BAGEL BAKER BEACH BEARD BEAST '
    'BERRY BLACK BLANK BLAST BLAZE BLOCK BLOOM BOARD BRAIN BRAVE BREAD BRICK BRIDE BRING BROOM BROWN BRUSH BUNNY CABIN CAMEL '
    'CANDY CARGO CHAIN CHAIR CHALK CHARM CHASE CHEEK CHEER CHESS CHEST CHIEF CHILD CLAIM CLASS CLEAN CLIMB CLOCK CLOUD CLOWN '
    'COACH COAST COUCH CRANE CRASH CREAM CROWD CROWN DAISY DANCE DIARY DREAM DRESS DRINK DRIVE EAGLE EARTH ELBOW EMPTY ENJOY '
    'FAIRY FAITH FANCY FEAST FIELD FLAME FLASH FLOAT FLOOR FLOUR FLUTE FOCUS FRAME FRESH FROST FRUIT GHOST GIANT GLASS '
    'GLOBE GLOVE GRAPE GRASS GREEN GUARD GUEST GUIDE HAPPY HEART HEAVY HELLO HONEY HORSE HOTEL HOUSE HUMAN IGLOO IMAGE JELLY '
    'JEWEL JOKER JUICE KNIFE KOALA LAUGH LEMON LEVEL LIGHT LUNCH MAGIC MANGO MAPLE MARCH MEDAL METAL MODEL MONEY MONTH MOUSE '
    'MOUTH MOVIE MUSIC NIGHT NOISE NORTH NURSE OCEAN OLIVE ONION OPERA ORBIT OTHER PAINT PANDA PAPER PARTY PASTA PEACH PEARL '
    'PIANO PILOT PIZZA PLANE PLANT PLATE POINT POWER PRIZE PROUD PUPPY QUEEN QUICK QUIET RADIO RIVER ROBOT ROUND ROYAL '
    'SALAD SAUCE SCARF SHARK SHEEP SHELL SHINE SHIRT SKATE SLEEP SMILE SMOKE SNACK SNAKE SOLAR SOUND SOUTH SPACE SPICE SPOON '
    'SPORT STAGE STAIR STAMP STORM STORY SUGAR SUNNY SWEET SWING TABLE TASTE THING THUMB TIGER TOAST TOOTH TOWEL TOWER TRAIN '
    'TREAT TRUCK UNCLE VIDEO VOICE WAGON WATCH WATER WHALE WHEEL WHITE WITCH WORLD YOUNG ZEBRA'
).split()


def mark_guess(word, guess):
    """Mark a guess's letters - "g" is the right place, "y" is another place, and "x" isn't in the word"""
    others = Counter(letter for letter, guess_letter in zip(word, guess) if letter != guess_letter)
    marks = ''
    for letter, guess_letter in zip(word, guess):
        if letter == guess_letter:
            marks += 'g'
        elif others[guess_letter]:
            others[guess_letter] -= 1
            marks += 'y'
        else:
            marks += 'x'
    return marks


class WordRace(RoundGame):
    INFO = {
        'name': 'wordRace',
        'title': 'Word Race',
        'emoji': '🔤',
        'color': '#388e3c',
        'group': 'Puzzles',
        'minPlayers': 1,
        'maxPlayers': 8,
        'underdogs': True,
        'description': 'Everyone hunts the same five-letter word. Find it first.',
        'rules': [
            f'Guess the five-letter word. You have {GUESSES} guesses.',
            'A green square is the right letter in the right place. A yellow circle is a letter that belongs somewhere else.',
            f'Fewer guesses score more, and there\'s a bonus for finding it first. Then everyone else has {FOUND_SECONDS} seconds!',
            f'There are {ROUNDS} words, and the last is worth {TIMES[LAST_MULTIPLE]}. The most points wins.'
        ]
    }


    def __init__(self, names, now, rand):
        super().__init__(names, now, rand)
        self.words = rand.sample(WORDS, ROUNDS)
        self.guesses = []
        self.start_round()


    def start_round(self):
        """Start the next word"""
        self.round += 1
        self.guesses = [[] for _ in self.names]
        self.start_phase('guess', ROUND_SECONDS, self.seats())
        self.event('beep', f'Word {self.round}')


    def timeout(self):
        if self.phase == 'guess':
            self.start_look()
            self.event('success', f'The word was {self.words[self.round - 1].lower()}')
        else:
            self.next_round(ROUNDS)


    def move(self, seat, move):
        if self.phase == 'look':
            self.next(seat, move)
            return
        guess = move_text(move, 'word', 5).upper()
        if seat not in self.waiting() or len(guess) != 5 or not (guess.isascii() and guess.isalpha()):
            raise InvalidMove('Invalid guess')
        word = self.words[self.round - 1]
        self.guesses[seat].append(guess)
        if guess == word:
            points = WORD_POINTS + GUESS_POINTS * (GUESSES - len(self.guesses[seat]))
            if not any(self.answers.values()):
                points += FIRST_POINTS
            self.scores[seat] += points * self.multiple(ROUNDS, LAST_MULTIPLE)
            if self.deadline > self.now + FOUND_SECONDS:
                self.start_timer(FOUND_SECONDS)
            self.event('coin', f'{self.names[seat]} got it!')
            self.answer(seat, True)
        elif len(self.guesses[seat]) == GUESSES:
            self.event('powerdown')
            self.answer(seat, False)


    def status(self, seat):
        if self.phase == 'look':
            return super().status(seat)
        if seat in self.waiting():
            return f'Word {self.round} of {ROUNDS}'
        if seat in self.answers:
            return 'You got it!' if self.answers[seat] else 'Out of guesses!'
        return super().status(seat)


    def prompt(self, seat):
        if self.phase == 'look':
            return 'That was the word. Tap Next on your phone when you\'ve had a look.' if seat is None else None
        if seat is None:
            return 'What\'s the five-letter word? Guess it on your phone, before the others do.'
        if seat not in self.waiting():
            return None
        if not self.guesses[seat]:
            return 'Type any five-letter word, and then tap ✓'
        return 'A green square is right. A yellow circle is in the word, but somewhere else.'


    def view(self, seat):
        word = self.words[self.round - 1]
        view = {
            **self.view_round(ROUNDS, LAST_MULTIPLE),
            'guessing': self.phase == 'guess' and seat in self.waiting(),
            'word': word if self.phase == 'look' else None
        }
        if seat is None:
            view['marks'] = [[mark_guess(word, guess) for guess in guesses] for guesses in self.guesses]
        else:
            view['guesses'] = [{'word': guess, 'marks': mark_guess(word, guess)} for guess in self.guesses[seat]]
        return view
