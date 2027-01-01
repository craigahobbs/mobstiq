# Licensed under the MIT License
# https://github.com/craigahobbs/mobstiq/blob/main/LICENSE

"""
Quick Draw
"""

from ..game import TIMES, InvalidMove, RoundGame


ROUNDS = 6

# What flashes on the screens before the draw, to fool the players
DECOYS = (
    'DRAIN!', 'DRAGON!', 'DRAMA!', 'DRUM!', 'DREAM!', 'DRESS!', 'DUCK!', 'DRIP!', 'DROP!', 'DRIVE!', 'DOUGHNUT!', 'WAIT!'
)

# How long the players have to draw, in seconds
DRAW_SECONDS = 4

# The points for the fastest player - each place after that is one less, but at least one - and the last round's multiple
POINTS = 5
LAST_MULTIPLE = 3

# The points for drawing faster than the player that's winning - they're wanted
BOUNTY = 3


class QuickDraw(RoundGame):
    INFO = {
        'name': 'quickDraw',
        'title': 'Quick Draw',
        'emoji': '🤠',
        'color': '#a65a2e',
        'group': 'Action',
        'minPlayers': 2,
        'maxPlayers': 12,
        'underdogs': True,
        'description': 'Wait for it... wait for it... DRAW! And don\'t shoot at a duck.',
        'rules': [
            'Watch your phone. When it says DRAW, tap it as fast as you can.',
            'It might say something else first. If you tap too early, you\'re out of the round.',
            f'Whoever\'s winning is wanted. Draw faster than they do for a bounty of {BOUNTY} points.',
            f'The faster you are, the more you score. There are {ROUNDS} rounds, and the last is worth {TIMES[LAST_MULTIPLE]}. '
            'The most points wins.'
        ]
    }
    POLL = 80


    def __init__(self, names, now, rand):
        super().__init__(names, now, rand)
        self.word = None
        self.decoys = []
        self.drawn = 0

        # The round's reaction times by seat, in milliseconds - None if the player tapped early
        self.times = {}
        self.gains = {}

        # The seat of the player that's winning, if there's just one
        self.wanted = None
        self.start_round()


    def start_round(self):
        """Start the next round"""
        self.round += 1
        self.word = None
        self.times = {}
        self.gains = {}
        best = max(self.scores[seat] for seat in self.seats())
        leaders = [seat for seat in self.seats() if self.scores[seat] == best]
        self.wanted = leaders[0] if len(leaders) == 1 else None
        self.decoys = self.rand.sample(DECOYS, self.rand.randrange(3))
        self.start_phase('steady', self.rand.uniform(2, 5), self.seats(), False)
        self.event('drumHihat', 'High noon! Last round.' if self.round == ROUNDS else 'Steady...')


    def timeout(self):
        if self.phase == 'steady' and self.waiting():
            # A decoy, a pause after a decoy, or the draw?
            waiting = self.waiting()
            if self.word is None and self.decoys:
                self.word = self.decoys.pop()
                self.start_timer(1.2, False)
                self.event('blip')
            elif self.word is not None:
                self.word = None
                self.start_timer(self.rand.uniform(1, 3.5), False)
            else:
                self.word = 'DRAW!'
                self.drawn = self.now
                self.start_phase('draw', DRAW_SECONDS, waiting, False)
                self.event('laser')
        elif self.phase in ('steady', 'draw'):
            self.end_round()
        else:
            self.next_round(ROUNDS)


    def end_round(self):
        """Show the round's times and score them"""
        fastest = sorted((ms, seat) for seat, ms in self.times.items() if ms is not None)
        multiple = self.multiple(ROUNDS, LAST_MULTIPLE)
        places = [seat for _, seat in fastest]
        self.gains = {seat: max(1, POINTS - place) * multiple for place, seat in enumerate(places)}
        if self.wanted is not None:
            for seat in places[:places.index(self.wanted) if self.wanted in places else None]:
                self.gains[seat] += BOUNTY
        for seat, points in self.gains.items():
            self.scores[seat] += points
        self.start_phase('reveal', 6)
        if fastest:
            self.event('hit', f'{self.names[fastest[0][1]]} is the fastest!')
        else:
            self.event('powerdown', 'Nobody? Really?')


    def move(self, seat, move):
        if seat not in self.waiting():
            raise InvalidMove('The player is not playing')
        if self.phase == 'steady':
            self.times[seat] = None
            self.event('error', f'Too early, {self.names[seat]}!')
        else:
            # The phone times its player, from when it said to draw, since it can hear about it a little late
            elapsed = round(1000 * (self.now - self.drawn))
            ms = move.get('ms')
            self.times[seat] = max(ms, 1) if isinstance(ms, int) and ms < elapsed else elapsed
        self.answer(seat, True)


    def status(self, seat):
        if seat in self.times:
            return 'Too early!' if self.times[seat] is None else 'Nice shot!'
        if self.phase == 'reveal':
            return 'Too slow!' if seat is not None else 'Who was fastest?'
        return 'Steady…' if self.phase == 'steady' else 'DRAW!'


    def prompt(self, seat):
        if self.phase == 'reveal':
            return None
        if self.times.get(seat, 0) is None:
            return 'You\'re out until the next round'
        return 'Tap your phone when it says DRAW! - not before'


    def view(self, seat):
        view = {'phase': self.phase, **self.view_round(ROUNDS, LAST_MULTIPLE), 'word': self.word, 'wanted': self.wanted}
        if seat is not None:
            view['tapped'] = seat in self.times
            view['ms'] = self.times.get(seat)
            view['gain'] = self.gains.get(seat, 0)
        else:
            view['times'] = [
                {'seat': time_seat, 'ms': ms, 'gain': self.gains.get(time_seat, 0)}
                for time_seat, ms in sorted(self.times.items(), key=lambda item: (item[1] is None, item[1]))
            ]
        return view
