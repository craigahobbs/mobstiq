# Licensed under the MIT License
# https://github.com/craigahobbs/mobstiq/blob/main/LICENSE

"""
Doodle Dash
"""

from ..game import InvalidMove, RoundGame, move_text, text_key


DRAW_SECONDS = 75
REVEAL_SECONDS = 7

# The points for a right guess, the most points for a fast one, and the drawer's points for each
GUESS_POINTS = 100
FAST_POINTS = 200
DRAWER_POINTS = 100

# The most time that's left once a player gets it, in seconds
FOUND_SECONDS = 20

# The drawing's size, and its limits - the front-end's points are scaled to the size
SIZE = 1000
MAX_STROKES = 300
MAX_STROKE = 2000

# The letters of the word that are shown as the time runs out, as the part of the time that's left
HINTS = (0.5, 0.25)

WORDS = (
    'airplane', 'alligator', 'anchor', 'apple', 'astronaut', 'backpack', 'balloon', 'banana', 'bathtub', 'beach', 'beard',
    'bee', 'bicycle', 'birthday cake', 'boat', 'book', 'bridge', 'broom', 'bus', 'butterfly', 'cactus', 'camel', 'campfire',
    'candle', 'castle', 'cat', 'chair', 'cheese', 'cloud', 'clown', 'coffee', 'computer', 'cookie', 'cow', 'crab', 'crown',
    'dinosaur', 'dog', 'dolphin', 'donut', 'dragon', 'drum', 'duck', 'ear', 'elephant', 'eye', 'feather', 'fire truck', 'fish',
    'flag', 'flower', 'fork', 'frog', 'ghost', 'giraffe', 'glasses', 'guitar', 'hamburger', 'hammer', 'hat', 'heart',
    'helicopter', 'horse', 'hot dog', 'house', 'ice cream', 'igloo', 'island', 'jellyfish', 'kangaroo', 'key', 'king', 'kite',
    'ladder', 'lamp', 'leaf', 'light bulb', 'lighthouse', 'lightning', 'lion', 'lobster', 'mermaid', 'monkey', 'moon',
    'mountain', 'mouse', 'mushroom', 'mustache', 'ninja', 'nose', 'octopus', 'owl', 'palm tree', 'panda', 'pencil', 'penguin',
    'piano', 'pig', 'pineapple', 'pirate', 'pizza', 'popcorn', 'pumpkin', 'rabbit', 'rain', 'rainbow', 'robot', 'rocket',
    'roller coaster', 'sailboat', 'sandwich', 'saxophone', 'scarecrow', 'scissors', 'shark', 'shoe', 'skateboard', 'skeleton',
    'snail', 'snake', 'snowman', 'spider', 'spoon', 'stairs', 'star', 'strawberry', 'submarine', 'sun', 'sunflower', 'sword',
    'table', 'taco', 'telescope', 'tent', 'tiger', 'toilet', 'toothbrush', 'tornado', 'tractor', 'traffic light', 'train',
    'treasure', 'tree', 'turtle', 'umbrella', 'unicorn', 'vampire', 'volcano', 'waterfall', 'watermelon', 'whale', 'windmill',
    'witch', 'wizard', 'zebra', 'zombie'
)


class Doodle(RoundGame):
    INFO = {
        'name': 'doodle',
        'title': 'Doodle Dash',
        'emoji': '🎨',
        'color': '#e64a19',
        'group': 'Party',
        'minPlayers': 3,
        'maxPlayers': 10,
        'underdogs': True,
        'description': 'Draw it with your finger. Hope that someone knows what it is.',
        'rules': [
            'One player gets a secret word and draws it on their phone. It shows up on the big screen.',
            f'Everyone else types guesses - the faster, the more points. Once someone gets it, there are {FOUND_SECONDS} seconds left.',
            'The artist scores for each right guess. No letters or numbers! Everyone draws once, and the most points wins.'
        ]
    }


    def __init__(self, names, now, rand):
        super().__init__(names, now, rand)
        self.words = rand.sample(WORDS, len(names))
        self.order = self.seats()
        self.drawer = None

        # The drawing's strokes - each has a color, and a list of x and y values
        self.strokes = []

        # The last wrong guesses, and the points for the last drawing, by seat
        self.guesses = []
        self.gains = {}
        self.start_round()


    def start_round(self):
        """Start the next player's drawing"""
        self.round += 1
        self.drawer = self.order.pop(0)
        self.strokes = []
        self.guesses = []
        self.gains = {}
        self.start_phase('draw', DRAW_SECONDS, [seat for seat in self.seats() if seat != self.drawer])
        self.event('beep', f'{self.names[self.drawer]} is drawing')


    def timeout(self):
        if self.phase == 'draw':
            self.start_phase('reveal', REVEAL_SECONDS)
            self.event('success' if self.gains else 'powerdown', f'It was {self.words[self.drawer]}')
        elif not self.order:
            self.finish_scores()
        else:
            self.start_round()


    def move(self, seat, move):
        if self.phase != 'draw':
            raise InvalidMove('The drawing is over')
        if seat == self.drawer:
            self.draw(move)
        else:
            self.guess(seat, move_text(move, 'guess', 30))


    def draw(self, move):
        """The drawer draws a stroke, or removes the last one or all of them"""
        if move.get('undo'):
            self.strokes = self.strokes[:-1]
        elif move.get('clear'):
            self.strokes = []
        else:
            points = move.get('points')
            color = move_text(move, 'color', 7)
            if len(self.strokes) == MAX_STROKES or not isinstance(points, list) or not 2 <= len(points) <= MAX_STROKE or \
               len(points) % 2 or not all(isinstance(value, int) and 0 <= value <= SIZE for value in points):
                raise InvalidMove('Invalid stroke')
            self.strokes = [*self.strokes, {'color': color, 'points': points}]


    def guess(self, seat, guess):
        """A player guesses"""
        if seat not in self.waiting():
            raise InvalidMove('The player got it already')
        if text_key(guess) != text_key(self.words[self.drawer]):
            self.guesses = [*self.guesses[-5:], {'seat': seat, 'guess': guess}]
            self.event('blip')
            return
        gain = GUESS_POINTS + round(FAST_POINTS * (self.deadline - self.now) / DRAW_SECONDS)
        if self.deadline > self.now + FOUND_SECONDS:
            self.start_timer(FOUND_SECONDS)
        self.gains[seat] = gain
        self.gains[self.drawer] = self.gains.get(self.drawer, 0) + DRAWER_POINTS
        self.scores[seat] += gain
        self.scores[self.drawer] += DRAWER_POINTS
        self.event('coin', f'{self.names[seat]} got it!')
        self.answer(seat, True)


    def left(self, seat):
        if seat in self.order:
            self.order.remove(seat)
        if seat == self.drawer and self.phase == 'draw':
            self.stop_timer()
            self.timeout()
        else:
            super().left(seat)


    def hint(self):
        """Get the word with its letters hidden - some are shown as the time runs out"""
        word = self.words[self.drawer]
        if self.phase != 'draw' or self.winners is not None:
            return word
        left = (self.deadline - self.now) / DRAW_SECONDS
        shown = [0, len(word) - 1][:sum(left < hint for hint in HINTS)]
        return ''.join(letter if letter == ' ' or index in shown else '_' for index, letter in enumerate(word))


    def status(self, seat):
        if self.phase == 'reveal':
            return f'It was {self.words[self.drawer]}!'
        if seat == self.drawer:
            return f'Draw: {self.words[self.drawer]}'
        if seat in self.answers:
            return 'You got it!'
        return 'What is it?' if seat is not None else f'{self.names[self.drawer]} is drawing'


    def prompt(self, seat):
        if self.phase == 'reveal':
            return None
        if seat == self.drawer:
            return 'Draw it with your finger. No letters or numbers!'
        if seat in self.answers:
            return f'That\'s {self.gains[seat]} points for you'
        if seat is not None:
            return f'What is {self.names[self.drawer]} drawing? Type your guess, and then tap ✓'
        return 'What is it? Guess on your phone - the faster you get it, the more points you get'


    def view(self, seat):
        view = {'phase': self.phase, 'drawer': self.drawer, **self.view_round(self.round + len(self.order))}
        if seat is None or seat == self.drawer:
            view['strokes'] = self.strokes
        if seat is None:
            view['hint'] = self.hint()
            view['guesses'] = self.guesses
            view['gains'] = [{'seat': gain_seat, 'gain': gain} for gain_seat, gain in self.gains.items()]
        else:
            # A guesser's screen only changes when they guess, so that it doesn't interrupt their typing
            view['guessing'] = seat in self.waiting()
            view['letters'] = [len(word) for word in self.words[self.drawer].split()]
            view['last'] = next((guess['guess'] for guess in reversed(self.guesses) if guess['seat'] == seat), None)
            view['gain'] = self.gains.get(seat, 0) if self.phase == 'reveal' else None
        return view
