# Licensed under the MIT License
# https://github.com/craigahobbs/mobstiq/blob/main/LICENSE

"""
The Contraption game

The machines' parts are in contraption_parts.py.
"""

from ..game import Game, InvalidMove, move_int
from .contraption_parts import PARTS


# The sizes of machines - a name, the number of parts besides the lock, how hard they are, and the stars that it's worth
SIZES = (('Small', 2, 1, 1), ('Medium', 3, 3, 2), ('Big', 4, 5, 3), ('Ridiculous', 5, 7, 4))

# The stars that it takes to win the fair
STARS = 10

# What the machines do. No one knows until they work.
INVENTIONS = (
    ('🍞', 'It butters toast, on both sides, and then drops it.'),
    ('🦆', 'It asks a duck for its opinion.'),
    ('🧦', 'It finds the other sock. Not yours, though.'),
    ('🥚', 'It boils an egg in only three hours.'),
    ('🐈', 'It pets the cat. The cat has mixed feelings.'),
    ('☂️', 'It opens an umbrella indoors.'),
    ('🎺', 'It wakes up the neighbors.'),
    ('🫖', 'It makes tea, and then drinks it.'),
    ('🧀', 'It turns big cheese into small cheese.'),
    ('🎈', 'It pops balloons, politely.'),
    ('🪴', 'It tells your plants that they look nice.'),
    ('🥁', 'It does a drum roll, but only after the joke.'),
    ('🐌', 'It walks a snail around the block.'),
    ('🍝', 'It untangles spaghetti.'),
    ('🎩', 'It tips a hat to everyone that goes by.'),
    ('🧻', 'It hangs the toilet paper the wrong way.'),
    ('🦷', 'It brushes one tooth, very well.'),
    ('🍌', 'It peels a banana, and keeps the banana.'),
    ('📎', 'It bends paper clips back.'),
    ('🐟', 'It teaches a fish to swim.'),
    ('🛎️', 'It rings a bell when it rings a bell.'),
    ('🧊', 'It melts ice, given time.'),
    ('🪶', 'It tickles whoever is standing behind it.'),
    ('🥧', "It throws a pie. You'll want to move.")
)


class Contraption(Game):
    INFO = {
        'name': 'contraption',
        'title': 'The Contraption',
        'emoji': '⚙️',
        'color': '#b4551d',
        'group': 'Puzzles',
        'minPlayers': 1,
        'maxPlayers': 4,
        'saves': True,
        'together': True,
        'description': 'Get a ridiculous machine to work, one part at a time.',
        'rules': [
            "Choose how big a machine you want. It's a new one every time, and no one knows what it does.",
            'Each of its parts is a puzzle. Do them in any order - or split them up, if there are more of you.',
            "A part that works has a clue on it. You'll need them all for the lock, which starts the machine.",
            f'Bigger machines are worth more stars. Get {STARS} stars to win the Inventors\' Fair.',
            "Stuck? Take a hint. It's saved for you as you go, so there's no hurry."
        ]
    }
    SAVE_VERSION = 1
    SAVED = ('phase', 'stars', 'shelf', 'machine', 'hint_count')
    SCORED = False
    POLL = 400


    def __init__(self, names, now, rand):
        super().__init__(names, now, rand)

        #: What's going on - "workshop" (choosing a machine), "build", or "done" (the machine works)
        self.phase = 'workshop'

        #: The stars so far, and the inventions that were built, in order
        self.stars = 0
        self.shelf = []

        #: The machine - its size, invention, and parts, each of which is a kind and a state
        self.machine = None

        #: The machine's parts, and the number of machines that were started
        self.parts = []
        self.number = 0

        #: The number of hints taken, and the step that a hint says to take, for each part with one
        self.hint_count = 0
        self.steps = {}

        #: Who did something last with each part, and the part that each player did something with last
        self.workers = {}
        self.places = {}


    def move(self, seat, move):
        if self.phase == 'workshop':
            self.start_machine(move_int(move, 'size', len(SIZES)))
        elif self.phase == 'done':
            if not move.get('next'):
                raise InvalidMove('The machine works')
            self.phase = 'workshop'
        elif move.get('scrap'):
            self.phase = 'workshop'
        else:
            self.move_part(seat, move_int(move, 'part', len(self.parts)), move)


    def start_machine(self, size):
        """Make up a machine"""
        _, count, level, _ = SIZES[size]

        # The kinds of parts that weren't in the last one are first
        last = [part.KIND for part in self.parts]
        *kinds, lock = PARTS
        kinds = sorted(self.rand.sample(kinds, len(kinds)), key=last.__contains__)[:count]
        self.machine = {
            'size': size,
            'invention': self.rand.choice([index for index in range(len(INVENTIONS)) if index not in self.shelf]),
            'parts': [
                *([kind, PARTS[kind].create(level + self.rand.randrange(2), self.rand)] for kind in kinds),
                [lock, PARTS[lock].create(level, self.rand, count)]
            ]
        }
        self.phase = 'build'
        self.number += 1
        self.set_parts()
        self.event('powerup')


    def set_parts(self):
        """Set the parts from the machine, whose states they share"""
        self.parts = [PARTS[kind](state) for kind, state in self.machine['parts']] if self.machine is not None else []
        self.steps = {}
        self.workers = {}
        self.places = {}


    def is_open(self, index):
        """Can the players do something with a part? The lock is last."""
        return not self.parts[index].is_solved() and (
            index < len(self.parts) - 1 or all(part.is_solved() for part in self.parts[:-1])
        )


    def move_part(self, seat, index, move):
        """A player does something with a part, or takes a hint"""
        if not self.is_open(index):
            raise InvalidMove("The part can't be changed")
        part = self.parts[index]
        if move.get('hint'):
            if index in self.steps:
                raise InvalidMove('There already is a hint')
            self.steps[index] = part.get_step()
            self.hint_count += 1
            return
        part.move(move)
        self.steps.pop(index, None)
        self.workers[index] = seat
        self.places[seat] = index
        if not part.is_solved():
            self.event('click')
        elif index < len(self.parts) - 1:
            self.event('success', 'That works!')
        else:
            self.finish_machine()


    def finish_machine(self):
        """The machine works"""
        _, _, _, stars = SIZES[self.machine['size']]
        self.stars += stars
        self.shelf.append(self.machine['invention'])
        self.phase = 'done'
        _, what = INVENTIONS[self.machine['invention']]
        if self.stars < STARS:
            self.event('coin', what)
        else:
            count = len(self.shelf)
            hints = f'{self.hint_count} hint{"" if self.hint_count == 1 else "s"}' if self.hint_count else 'no hints at all'
            self.finish(self.seats(), f'{what} You won the Inventors\' Fair with {count} machine{"" if count == 1 else "s"} and {hints}!')


    def waiting(self):
        return self.seats()


    def status(self, seat):
        if self.phase == 'build':
            count = sum(part.is_solved() for part in self.parts)
            return f'{count} of {len(self.parts)} parts work'
        return f'⭐ {self.stars} of {STARS}'


    def prompt(self, seat):
        if seat is None and self.phase == 'build':
            return 'Every part is a puzzle. Choose one on your phone.'
        return None


    def view(self, seat):
        view = {
            'phase': self.phase,
            'stars': self.stars,
            'goal': STARS,
            'shelf': [INVENTIONS[invention][0] for invention in self.shelf]
        }
        if self.phase == 'workshop':
            view['sizes'] = [{'name': name, 'parts': count + 1, 'stars': stars} for name, count, _, stars in SIZES]
            return view
        if self.phase == 'done':
            view['invention'] = INVENTIONS[self.machine['invention']]
        view['number'] = self.number
        view['place'] = self.places.get(seat)
        clues = self.parts[-1].state['clues']
        view['parts'] = [
            {
                'kind': part.KIND,
                'works': part.is_solved(),
                'open': self.is_open(index),
                'clue': clues[index] if index < len(clues) and part.is_solved() else None,
                'step': self.steps.get(index),
                'worker': self.workers.get(index),
                'view': part.view()
            }
            for index, part in enumerate(self.parts)
        ]
        return view


    #
    # Saving
    #

    def load(self, save):
        super().load(save)
        self.set_parts()


    @staticmethod
    def describe(save):
        if save['version'] != Contraption.SAVE_VERSION:
            return None
        doing = f', and a {SIZES[save["machine"]["size"]][0].lower()} machine to finish' if save['phase'] == 'build' else ''
        return f'{save["stars"]} of {STARS} stars{doing}'
