# Licensed under the MIT License
# https://github.com/craigahobbs/mobstiq/blob/main/LICENSE

"""
Fib Factory
"""

from ..game import TIMES, InvalidMove, RoundGame, move_int, move_text, text_key


ROUNDS = 5
WRITE_SECONDS = 75
VOTE_SECONDS = 40

# The longest fib
FIB_LENGTH = 32

# The points for finding the truth, and for each player that falls for your fib
TRUTH_POINTS = 1000
FOOL_POINTS = 500

# The last fact's points are multiplied
LAST_MULTIPLE = 2

# The strange-but-true facts, each with a blank, and the truth
FACTS = (
    ('The national animal of Scotland is the ____.', 'unicorn'),
    ('A group of flamingos is called a ____.', 'flamboyance'),
    ('In 2014, the town of Cormorant, Minnesota, elected a ____ as its mayor.', 'dog'),
    ('A group of hippos is called a ____.', 'bloat'),
    ('Wombats are famous for poop that\'s shaped like ____.', 'cubes'),
    ('The first thing sold by scanning its barcode, in 1974, was a pack of ____.', 'chewing gum'),
    ('Long before video games, Nintendo was founded in 1889 to make ____.', 'playing cards'),
    ('When the designer of the Pringles can died, some of his ashes were buried in ____.', 'a Pringles can'),
    ('In Switzerland, it\'s against the law to own just one ____.', 'guinea pig'),
    ('Arachibutyrophobia is the fear of ____ sticking to the roof of your mouth.', 'peanut butter'),
    ('The dot over a lowercase "i" is called a ____.', 'tittle'),
    ('In the 1830s, ketchup was sold as ____.', 'medicine'),
    ('In 1932, the Australian army went to war with ____, and lost.', 'emus'),
    ('Bubble Wrap was first invented to be ____.', 'wallpaper'),
    ('The first thing sold on eBay was a broken ____.', 'laser pointer'),
    ('In 1386, a ____ was put on trial and executed for murder in France.', 'pig'),
    ('Until 1948, you could win an Olympic medal for ____.', 'art'),
    ('A group of owls is called a ____.', 'parliament'),
    ('A group of porcupines is called a ____.', 'prickle'),
    ('Before it was named Google, the search engine was called ____.', 'BackRub'),
    ('Sea otters are known to ____ while they sleep, so that they don\'t drift apart.', 'hold hands'),
    ('Tourists visit Cawker City, Kansas, to see a gigantic ball of ____.', 'twine'),
    ('The longest recorded flight of a ____ is 13 seconds.', 'chicken'),
    ('The town of Boring, Oregon, is paired with a village in Scotland called ____.', 'Dull'),
    ('At a festival in Japan, sumo wrestlers compete to make ____ cry.', 'babies'),
    ('The bird in the old Twitter logo was named ____.', 'Larry'),
    ('When the inventor of the modern Frisbee died, his ashes were made into ____.', 'Frisbees'),
    ('For twenty years, the honorary mayor of Talkeetna, Alaska, was a ____.', 'cat'),
    ('In 1923, a jockey named Frank Hayes won a horse race even though he was ____.', 'dead'),
    ('A cash machine in Vatican City gives its instructions in ____.', 'Latin'),
    ('Astronauts have said that space smells like ____.', 'seared steak'),
    ('In 1947, engineers found a computer bug. It was a real ____.', 'moth'),
    ('Before orange ones took over, most carrots were ____.', 'purple'),
    ('When they came back from the Moon, the Apollo 11 astronauts had to sign a ____.', 'customs form'),
    ('In 2008, Norway knighted a ____.', 'penguin'),
    ('The folds in a chef\'s hat are said to stand for the number of ways to cook ____.', 'an egg')
)


class Fibs(RoundGame):
    INFO = {
        'name': 'fibs',
        'title': 'Fib Factory',
        'emoji': '🤫',
        'color': '#00695c',
        'group': 'Party',
        'minPlayers': 3,
        'maxPlayers': 10,
        'underdogs': True,
        'description': 'The truth is strange. Your fib should be stranger.',
        'rules': [
            'There\'s a strange but true fact on the big screen, and it\'s missing something. Make up a fib to fill it in.',
            f'Then find the truth among the fibs - for {TRUTH_POINTS} points.',
            f'You get {FOOL_POINTS} points for each player that falls for your fib.',
            f'There are {ROUNDS} facts, and the last is worth {TIMES[LAST_MULTIPLE]}. The most points wins.'
        ]
    }


    def __init__(self, names, now, rand):
        super().__init__(names, now, rand)
        self.facts = rand.sample(FACTS, ROUNDS)

        # The answers to choose from - each has its text, the seats of the players that wrote it, and those that chose it
        self.options = []

        # The players that wrote the truth, and must write something else
        self.truths = set()
        self.start_round()


    def start_round(self):
        """Show the next fact"""
        self.round += 1
        self.options = []
        self.truths = set()
        self.start_phase('write', WRITE_SECONDS, self.seats())
        self.event('beep', self.facts[self.round - 1][0].replace('____', 'blank'))


    def move(self, seat, move):
        if self.phase == 'vote':
            option = move_int(move, 'option', len(self.options))
            if seat in self.options[option]['authors']:
                raise InvalidMove("It's the player's own fib")
            self.answer(seat, option)
            return
        fib = move_text(move, 'fib', FIB_LENGTH)
        if not text_key(fib):
            raise InvalidMove('The fib has no letters')
        if text_key(fib) == text_key(self.facts[self.round - 1][1]):
            self.truths.add(seat)
        else:
            self.answer(seat, fib)


    def timeout(self):
        if self.phase == 'write':
            self.start_vote()
        elif self.phase == 'vote':
            self.end_round()
        else:
            self.next_round(ROUNDS)


    def start_vote(self):
        """Mix up the truth and the fibs - players that wrote the same fib share it"""
        options = {text_key(self.facts[self.round - 1][1]): {'text': self.facts[self.round - 1][1], 'authors': [], 'voters': []}}
        for seat, fib in self.answers.items():
            options.setdefault(text_key(fib), {'text': fib, 'authors': [], 'voters': []})['authors'].append(seat)
        self.options = self.rand.sample(list(options.values()), len(options))
        self.start_phase('vote', VOTE_SECONDS, self.seats())
        self.event('beep', 'Which one is true?')


    def end_round(self):
        """Show who wrote what and score the votes"""
        multiple = self.multiple(ROUNDS, LAST_MULTIPLE)
        for seat, option in self.answers.items():
            self.options[option]['voters'].append(seat)
            for author in self.options[option]['authors']:
                self.scores[author] += FOOL_POINTS * multiple
            if not self.options[option]['authors']:
                self.scores[seat] += TRUTH_POINTS * multiple
        self.start_phase('reveal', 9 + len(self.options))
        self.event('success', f'The truth is: {self.facts[self.round - 1][1]}')


    def status(self, seat):
        if seat in self.waiting():
            return 'Write a fib!' if self.phase == 'write' else 'Find the truth!'
        if self.phase == 'reveal':
            return f'It was {self.facts[self.round - 1][1]}!'
        return super().status(seat)


    def prompt(self, seat):
        if self.phase == 'write':
            if seat is None or seat in self.waiting():
                return f'Fill in the blank with a fib - it\'s {FOOL_POINTS} points for each player that believes it'
            return 'Good one. Now wait for the others\' fibs...'
        if self.phase == 'vote':
            return f'One of these is true, and the rest are fibs. Find the truth for {TRUTH_POINTS} points!'
        return None


    def view(self, seat):
        is_reveal = self.phase == 'reveal'
        view = {
            'phase': self.phase,
            **self.view_round(ROUNDS, LAST_MULTIPLE),
            'fact': self.facts[self.round - 1][0],
            'options': [
                {'text': option['text'], **({key: option[key] for key in ('authors', 'voters')} if is_reveal else {})}
                for option in self.options
            ]
        }
        if seat is not None:
            view['answering'] = seat in self.waiting()
            view['truth'] = seat in self.truths
            view['mine'] = next((index for index, option in enumerate(self.options) if seat in option['authors']), None)
        return view
