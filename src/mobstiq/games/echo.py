# Licensed under the MIT License
# https://github.com/craigahobbs/mobstiq/blob/main/LICENSE

"""
Echo
"""

from ..game import InvalidMove, RoundGame, move_int


# The pads' sounds
SOUNDS = ('noteC4', 'noteE4', 'noteG4', 'noteC5')

# The longest pattern, and the length of the first
MAX_LENGTH = 25

# The number of misses that a player is out after, if there's more than one player
MISSES = 2
FIRST_LENGTH = 3


class Echo(RoundGame):
    INFO = {
        'name': 'echo',
        'title': 'Echo',
        'emoji': '🎵',
        'color': '#6a1b9a',
        'group': 'Action',
        'minPlayers': 1,
        'maxPlayers': 12,
        'quiet': True,
        'description': 'Watch the lights, then play them back. It only gets longer.',
        'rules': [
            'Watch the pattern on the big screen, then repeat it on your phone.',
            'The pattern gets longer, and faster, every round.',
            'You can miss once. Miss again and you\'re out. The last player standing wins.',
            'On your own, see how far you can get with no misses.'
        ]
    }
    POLL = 80


    def __init__(self, names, now, rand):
        super().__init__(names, now, rand)
        self.pattern = [rand.randrange(4) for _ in range(FIRST_LENGTH - 1)]
        self.alive = self.seats()
        self.misses = [MISSES - 1 if len(names) == 1 else 0] * len(names)

        # The number of pads shown so far, the pad that's lit, and the number of pads that each player has played
        self.shown = 0
        self.lit = None
        self.taps = {}
        self.start_round()


    def start_round(self):
        """Show the pattern with another pad"""
        self.pattern.append(self.rand.randrange(4))
        self.shown = 0
        self.lit = None
        self.taps = {seat: 0 for seat in self.alive}
        self.start_phase('watch', 1.5)


    def timeout(self):
        if self.phase == 'watch':
            # Turn off the pad, light the next pad, or start the echo?
            pace = max(0.5, 1 - 0.04 * len(self.pattern))
            if self.lit is not None:
                self.lit = None
                self.start_timer(0.2 * pace, False)
            elif self.shown < len(self.pattern):
                self.lit = self.pattern[self.shown]
                self.shown += 1
                self.event(SOUNDS[self.lit])
                self.start_timer(0.7 * pace, False)
            else:
                self.start_phase('repeat', 3 + 1.2 * len(self.pattern), self.alive)
                self.event('success', 'Your turn!')
        elif self.phase == 'repeat':
            self.end_round()
        else:
            self.start_round()


    def end_round(self):
        """See who's left"""
        for seat in self.alive:
            if self.answers.get(seat):
                self.scores[seat] += 1
            else:
                self.misses[seat] += 1
        alive = [seat for seat in self.alive if self.misses[seat] < MISSES]
        if len(self.names) == 1 and not alive:
            self.finish(self.alive, f'You remembered {len(self.pattern) - 1}!')
        elif len(alive) == 1 < len(self.names) or len(self.pattern) == MAX_LENGTH:
            # If the longest pattern is too much for everyone that's left, they all win
            alive = alive or self.alive
            self.finish(alive, 'Everyone else is out' if len(alive) == 1 else f'No pattern is longer than {MAX_LENGTH}!')
        else:
            # If everyone's out, no one is
            self.alive = alive or self.alive
            self.event('powerup' if alive else 'powerdown', None if alive else 'Everyone missed it! Try another.')
            self.start_phase('result', 2.5)


    def move(self, seat, move):
        pad = move_int(move, 'pad', 4)
        if seat not in self.waiting():
            raise InvalidMove('The player is not playing')
        if pad != self.pattern[self.taps[seat]]:
            self.event('error')
            self.answer(seat, False)
            return
        self.taps[seat] += 1
        if self.taps[seat] == len(self.pattern):
            self.answer(seat, True)


    def left(self, seat):
        if seat in self.alive:
            self.alive.remove(seat)
            if len(self.alive) == 1:
                self.finish(self.alive, 'Everyone else is out')
                return
        super().left(seat)


    def status(self, seat):
        if seat is not None and seat not in self.alive:
            return 'You\'re out!'
        if self.phase == 'watch':
            return 'Watch…'
        if seat in self.answers:
            return 'You got it!' if self.answers[seat] else 'Oops!'
        return 'Your turn!' if self.phase == 'repeat' else 'Get ready…'


    def prompt(self, seat):
        if seat is not None and seat not in self.alive:
            return None
        if self.phase == 'watch':
            return 'Remember the pattern...' if seat is None else 'Watch the big screen, and remember the pattern'
        if self.phase == 'repeat' and (seat is None or seat in self.waiting()):
            return 'Now tap the same pattern on your phone' if seat is None else 'Tap the same pattern'
        return None


    def view(self, seat):
        view = {'phase': self.phase, 'length': len(self.pattern)}
        if seat is None:
            view['lit'] = self.lit
            view['taps'] = [
                {'seat': tap_seat, 'taps': taps, 'right': self.answers.get(tap_seat)} for tap_seat, taps in self.taps.items()
                if tap_seat not in self.gone
            ]
        else:
            view['playing'] = seat in self.waiting()
            view['missed'] = self.misses[seat] and len(self.names) > 1
            view['taps'] = self.taps.get(seat, 0)
        return view
