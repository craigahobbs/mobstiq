# Licensed under the MIT License
# https://github.com/craigahobbs/mobstiq/blob/main/LICENSE

"""
Thumb Derby
"""

from ..game import TIMES, Game, InvalidMove, move_int


HEATS = 3

# The last heat's points are multiplied
LAST_MULTIPLE = 2

# The length of the track, in steps
TRACK = 120

# The player in last place takes longer steps - this much longer if they're a whole track behind
BOOST = 2

# Each time the light turns green, one in this many players - never the leader - gets a turbo, and takes this many more steps
TURBO_PLAYERS = 4
TURBO_STEPS = 1

# How long the light is green and red, in seconds, and how long the players have to notice that it's red
GREEN_SECONDS = (3, 6)
RED_SECONDS = (1.5, 2.5)
GRACE_SECONDS = 0.5

# How far a player that runs a red light goes back, in steps
RED_STEPS = 8

# The points for each place - the last heat's are doubled
POINTS = (5, 3, 2, 1)


class Derby(Game):
    INFO = {
        'name': 'derby',
        'title': 'Thumb Derby',
        'emoji': '🏁',
        'color': '#ef6c00',
        'group': 'Action',
        'minPlayers': 2,
        'maxPlayers': 12,
        'underdogs': True,
        'description': 'Left, right, left, right... RED LIGHT! Fast thumbs, quick brakes.',
        'rules': [
            'When the light is green, tap the left foot, then the right foot, then the left foot...',
            'When it turns red, stop! Anyone that\'s still running goes back a few steps.',
            'Behind? You take longer steps. And at every green light, someone who isn\'t winning gets a turbo!',
            f'There are {HEATS} heats, and the last is worth {TIMES[LAST_MULTIPLE]}. The most points wins.'
        ]
    }
    POLL = 100


    def __init__(self, names, now, rand):
        super().__init__(names, now, rand)
        self.heat = 0
        self.phase = None

        # The distance that each player has run, and the last foot that each tapped
        self.steps = []
        self.feet = []

        # The time that the light last turned red, and the players that ran it
        self.red_time = None
        self.runners = set()
        self.turbos = []
        self.gains = {}
        self.start_heat()


    def start_heat(self):
        """Line up for the next heat"""
        self.heat += 1
        self.phase = 'ready'
        self.steps = [0] * len(self.names)
        self.feet = [None] * len(self.names)
        self.gains = {}
        self.start_timer(4)
        self.event('beep', 'Last heat. Double points!' if self.heat == HEATS else 'On your marks!')


    def timeout(self):
        if self.phase in ('ready', 'red'):
            self.event('laser', 'Go!')
            self.phase = 'green'
            places = {seat: (self.steps[seat], self.scores[seat]) for seat in self.seats()}
            others = [seat for seat, place in places.items() if place < max(places.values())]
            count = (len(self.names) + TURBO_PLAYERS - 1) // TURBO_PLAYERS
            self.turbos = self.rand.sample(others, min(count, len(others)))
            self.start_timer(self.rand.uniform(*GREEN_SECONDS), False)
        elif self.phase == 'green':
            self.event('error', 'Stop!')
            self.phase = 'red'
            self.turbos = []
            self.red_time = self.now
            self.runners = set()
            self.start_timer(self.rand.uniform(*RED_SECONDS), False)
        elif self.heat == HEATS:
            self.finish_scores()
        else:
            self.start_heat()


    def move(self, seat, move):
        foot = move_int(move, 'foot', 2)
        if self.phase == 'red' and self.now - self.red_time > GRACE_SECONDS and seat not in self.runners:
            self.runners.add(seat)
            self.steps[seat] = max(0, self.steps[seat] - RED_STEPS)
            self.event('hit')
            return
        if self.phase != 'green' or foot == self.feet[seat]:
            raise InvalidMove('Wrong foot')
        self.feet[seat] = foot
        self.steps[seat] += 1 + BOOST * (max(self.steps) - self.steps[seat]) / TRACK + (TURBO_STEPS if seat in self.turbos else 0)
        if self.steps[seat] >= TRACK:
            self.end_heat(seat)


    def end_heat(self, winner):
        """Score the heat"""
        self.phase = 'result'
        self.turbos = []
        order = sorted(self.seats(), key=lambda seat: -self.steps[seat])
        for seat, points in zip(order, POINTS):
            self.gains[seat] = points * self.multiple()
            self.scores[seat] += self.gains[seat]
        self.event('powerup', f'{self.names[winner]} takes the heat!')
        self.start_timer(6, False)


    def multiple(self):
        """Get what the heat's points are multiplied by"""
        return LAST_MULTIPLE if self.heat == HEATS else 1


    def status(self, seat):
        if seat in self.turbos:
            return 'TURBO!'
        return {'ready': 'On your marks…', 'green': 'Go!', 'red': 'STOP!', 'result': f'Heat {self.heat} of {HEATS}'}[self.phase]


    def prompt(self, seat):
        if self.phase == 'red':
            return 'Don\'t move! You\'ll go back if you do.'
        return 'Tap left, right, left, right... But stop when it\'s red!'


    def view(self, seat):
        view = {'phase': self.phase, 'round': self.heat, 'rounds': HEATS, 'multiple': self.multiple()}
        if seat is None:
            view['turbos'] = self.turbos
            view['steps'] = [min(100, round(100 * steps / TRACK)) for steps in self.steps]
        else:
            view['turbo'] = seat in self.turbos
        if self.phase == 'result':
            view['gains'] = [self.gains.get(other, 0) for other in range(len(self.names))]
        return view
