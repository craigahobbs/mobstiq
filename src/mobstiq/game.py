# Licensed under the MIT License
# https://github.com/craigahobbs/mobstiq/blob/main/LICENSE

"""
The mobstiq game base classes

A game's rules run here, on the back-end. The front-end renders a game's views and sends its players' moves. A game knows
its players by their seat - their index, in turn order.
"""

import copy
import re


# The underdog bonus, for each game in a row without a win after the first, and the most that it can be, in percent
UNDERDOG_BONUS = 25
UNDERDOG_MAX = 100

# How much more the last round is worth, in words
TIMES = {2: 'double', 3: 'triple'}

# The colors of the first two players' pieces, in words - see "uiColors" in ui.bare
COLORS = ('red', 'blue')

# How long the players look at the solution of a puzzle, if someone doesn't say that they're done, in seconds
LOOK_SECONDS = 30


class InvalidMove(Exception):
    """A move that isn't allowed. The game ignores it - it's usually a tap on a screen that's just changed."""


class Game:
    """
    The game base class. A game overrides "move" and "view", "timeout" if it has a timer, and "left" if it waits on players.
    """

    # The game's information - the "GameInfo" struct in mobstiq.smd
    INFO = {}

    # How often the screens ask for the game's state, in milliseconds
    POLL = 250

    # True if the players' scores are shown
    SCORED = True

    #: What one point is called, and more than one
    POINTS = ('point', 'points')


    def __init__(self, names, now, rand):
        #: The players' names, by seat
        self.names = names

        #: The current time, in seconds
        self.now = now

        #: The random number generator
        self.rand = rand

        #: The seats of the players that left the game
        self.gone = set()

        #: The scores, by seat
        self.scores = [0] * len(names)

        #: The underdog bonuses, by seat, in percent
        self.bonuses = [0] * len(names)

        #: The winning seats - None if the game isn't over
        self.winners = None

        #: What happened, once the game is over
        self.summary = None

        #: True once the winners' wins are counted
        self.counted = False

        #: The time that "timeout" is called, if any
        self.alarm = None

        #: The time shown to the players that they have left, if any, and what they started with, in seconds
        self.deadline = None
        self.duration = None

        #: The last sounds and spoken lines of the main screen
        self.events = []
        self.event_count = 0


    #
    # The game's rules, overridden by each game
    #

    def move(self, seat, move):
        """A player's move. An invalid move raises InvalidMove, and must not change the game."""


    def timeout(self):
        """The timer ran out"""


    def left(self, seat):
        """A player left the game, and there are enough players to continue"""


    def view(self, seat):
        """Get what a player's screen shows - or, if seat is None, what the main screen shows"""


    def waiting(self):
        """Get the seats of the players that the game is waiting on"""
        return []


    def status(self, seat):
        """Get the one-line message at the top of a player's screen or the main screen"""
        waiting = self.waiting()
        if seat in waiting:
            return 'Your turn!'
        elif len(waiting) == 1:
            return f'{self.names[waiting[0]]}\'s turn'
        return ''


    def prompt(self, seat):
        """
        Get the line that tells a player what to do now, or the main screen's players what the game is about. It's for someone that's
        never played it. It's None if the screen says it already, or if there's nothing to say.
        """


    #
    # A game whose INFO has "saves" is saved for the player that set it up, so that they can leave it and come back
    #

    #: The version of what's saved, and the names of the attributes that are. Change the version if the saves that players have can't be
    #: loaded anymore, and they're forgotten.
    SAVE_VERSION = 1
    SAVED = ()


    def save(self):
        """Get everything that it takes to come back to the game, as JSON"""
        return {'version': self.SAVE_VERSION, **{name: copy.deepcopy(getattr(self, name)) for name in self.SAVED}}


    def load(self, save):
        """Come back to a saved game"""
        for name in self.SAVED:
            setattr(self, name, copy.deepcopy(save[name]))


    @staticmethod
    def describe(save):
        """Get where the player is in a saved game, or None if it can't be loaded"""


    #
    # Helpers for the game's rules
    #

    def seats(self):
        """Get the seats of the players that are still in the game"""
        return [seat for seat in range(len(self.names)) if seat not in self.gone]


    def start_timer(self, seconds, show=True):
        """Call "timeout" after a time - it replaces the last timer, if any"""
        self.alarm = self.now + seconds
        if show:
            self.deadline = self.alarm
            self.duration = seconds
        else:
            self.deadline = None


    def stop_timer(self):
        """Stop the timer"""
        self.alarm = None
        self.deadline = None


    def event(self, sound=None, say=None, voice=None):
        """
        Play a sound, and say something, on the main screen. If there's a voice, it's someone in the game's story, and they interrupt
        whoever is talking.
        """
        self.event_count += 1
        event = {'id': self.event_count, 'sound': sound, 'say': say}
        if voice is not None:
            event['voice'] = voice
        self.events = [*self.events[-3:], event]


    def finish(self, winners, summary=None):
        """End the game"""
        self.stop_timer()
        self.winners = winners
        self.summary = summary
        names = [self.names[seat] for seat in winners]
        if len(self.names) == 1:
            self.event('success' if winners else 'gameover', summary)
        elif not names:
            self.event('gameover', summary or 'Game over!')
        elif self.INFO.get('together'):
            self.event('success', summary)
        elif len(names) == len(self.names):
            self.event('gameover', "It's a tie!")
        elif len(names) == 1:
            self.event('powerup', f'{names[0]} wins!')
        else:
            self.event('powerup', f'{", ".join(names[:-1])} and {names[-1]} win!')


    def finish_scores(self, summary=None):
        """
        End the game - the highest score, with the underdog bonuses, wins. The summary is for a player that plays alone. Otherwise, it's
        the winners' score.
        """
        seats = self.seats()
        for seat in seats:
            self.scores[seat] += max(0, self.scores[seat]) * self.bonuses[seat] // 100
        best = max((self.scores[seat] for seat in seats), default=0)
        winners = [seat for seat in seats if self.scores[seat] == best]
        if self.SCORED and (summary is None or len(self.names) > 1):
            summary = f'With {best} {self.POINTS[best != 1]}{" each" if len(winners) > 1 else ""}'
        self.finish(winners, summary)


    #
    # The party's interface to the game
    #

    def set_underdogs(self, droughts):
        """Set the underdog bonuses, if the game has them, from the number of games in a row that each player hasn't won"""
        if self.INFO.get('underdogs') and len(self.names) > 1:
            self.bonuses = [min(UNDERDOG_MAX, UNDERDOG_BONUS * max(0, drought - 1)) for drought in droughts]


    def advance(self, now):
        """Advance the game's time, calling "timeout" for each timer that ran out on the way"""
        while self.winners is None and self.alarm is not None and self.alarm <= now:
            self.now = self.alarm
            self.stop_timer()
            self.timeout()
        self.now = now


    def play(self, seat, move):
        """Make a player's move"""
        if self.winners is not None or seat in self.gone:
            raise InvalidMove('The player is not playing')
        self.move(seat, move)


    def leave(self, seat):
        """Remove a player from the game"""
        self.gone.add(seat)
        if self.winners is None:
            if len(self.seats()) < self.INFO['minPlayers']:
                self.finish_scores()
                self.summary = "There aren't enough players left"
            else:
                self.left(seat)


    def state(self, seat):
        """Get the state of the game for a player's screen or the main screen"""
        state = {
            'poll': self.POLL,
            'view': self.view(seat),
            'waiting': self.waiting() if self.winners is None else [],
            'status': self.status(seat) if self.winners is None else ''
        }
        prompt = self.prompt(None if seat in self.gone else seat) if self.winners is None else None
        if prompt is not None:
            state['prompt'] = prompt
        if self.SCORED:
            state['scores'] = self.scores
        if any(self.bonuses):
            state['bonuses'] = self.bonuses
        if self.winners is not None:
            state['winners'] = self.winners
            state['summary'] = self.summary
        if self.deadline is not None:
            state['deadline'] = round(1000 * self.deadline)
            state['duration'] = round(1000 * self.duration)
        if seat is None:
            state['events'] = self.events
        return state


class TurnGame(Game):
    """A game where players take turns. A game overrides "take_turn", the current player's move."""

    def __init__(self, names, now, rand):
        super().__init__(names, now, rand)

        #: The current player's seat - None if no one can move right now
        self.turn = 0


    def move(self, seat, move):
        if seat != self.turn:
            raise InvalidMove("It's not the player's turn")
        self.take_turn(move)


    def take_turn(self, move):
        """The current player's move"""


    def next_seat(self, seat, step=1):
        """Get the next player's seat"""
        while True:
            seat = (seat + step) % len(self.names)
            if seat not in self.gone:
                return seat


    def left(self, seat):
        if seat == self.turn:
            self.turn = self.next_seat(seat)


    def waiting(self):
        return [] if self.turn is None else [self.turn]


class RoundGame(Game):
    """
    A game where players answer at the same time. Each phase of the game ends, with a call to "timeout", when its timer runs
    out or when everyone that was asked has answered.
    """

    def __init__(self, names, now, rand):
        super().__init__(names, now, rand)

        #: The name of the current phase
        self.phase = None

        #: The number of the current round, for a game with rounds - "start_round" adds one
        self.round = 0

        #: The seats that are asked for an answer in this phase, and their answers
        self.asked = []
        self.answers = {}


    def start_round(self):
        """Start the next round"""


    def next_round(self, rounds):
        """Start the next round, or end the game if that was the last"""
        if self.round == rounds:
            self.finish_scores()
        else:
            self.start_round()


    def multiple(self, rounds, last):
        """Get what the round's points are multiplied by - the last one is worth more, unless it's the only one"""
        return last if self.round == rounds > 1 else 1


    def view_round(self, rounds, last=1):
        """Get the number of the round, and what its points are multiplied by, for the view - see "uiRound" in ui.bare"""
        return {'round': self.round, 'rounds': rounds, 'multiple': self.multiple(rounds, last)}


    def start_phase(self, phase, seconds, asked=(), show=None):
        """Start a phase of the game - the timer is shown if players are asked for an answer"""
        self.phase = phase
        self.asked = list(asked)
        self.answers = {}
        self.start_timer(seconds, bool(asked) if show is None else show)


    def start_look(self):
        """
        Let the players look at a puzzle that's solved, until they've all tapped "Next" (see "next"). A player that's alone can look
        for as long as they like.
        """
        self.start_phase('look', LOOK_SECONDS, self.seats())
        if len(self.seats()) == 1:
            self.stop_timer()


    def next(self, seat, move):
        """A player is done looking"""
        if not move.get('next'):
            raise InvalidMove('The puzzle is solved')
        self.answer(seat, True)


    def answer(self, seat, answer):
        """Record a player's answer"""
        if seat not in self.waiting():
            raise InvalidMove('The player is not asked')
        self.answers[seat] = answer
        self.check_answers()


    def check_answers(self):
        """End the phase if everyone has answered"""
        if self.asked and not self.waiting():
            self.stop_timer()
            self.timeout()


    def left(self, seat):
        if seat in self.asked:
            self.asked.remove(seat)
            self.answers.pop(seat, None)
            if self.asked:
                self.check_answers()
            else:
                self.stop_timer()
                self.timeout()


    def waiting(self):
        return [seat for seat in self.asked if seat not in self.answers]


    def status(self, seat):
        waiting = self.waiting()
        if seat in waiting:
            return 'Take a look!' if self.phase == 'look' else 'Your answer?'
        elif waiting:
            return f'Waiting for {len(waiting)}…'
        return ''


#
# Board helpers
#


def get_rays(cell, steps, length):
    """Get the lines of cells from a cell of an eight by eight board, for each direction - a row and column step"""
    rays = []
    for row_step, column_step in steps:
        row, column = divmod(cell, 8)
        ray = []
        while len(ray) < length and 0 <= row + row_step < 8 and 0 <= column + column_step < 8:
            row, column = row + row_step, column + column_step
            ray.append(row * 8 + column)
        if ray:
            rays.append(ray)
    return rays


#
# Move argument helpers
#


def move_int(move, name, count):
    """Get a move's integer argument, at least zero and less than the count"""
    value = move.get(name)
    if not isinstance(value, int) or not 0 <= value < count:
        raise InvalidMove(f'Invalid "{name}"')
    return value


def move_choice(move, name, choices):
    """Get a move's argument, one of the choices"""
    value = move.get(name)
    if value not in list(choices):
        raise InvalidMove(f'Invalid "{name}"')
    return value


def move_text(move, name, length):
    """Get a move's text argument, trimmed, up to a length"""
    value = move.get(name)
    if isinstance(value, str):
        value = ' '.join(value.split())[:length]
    if not value or not isinstance(value, str):
        raise InvalidMove(f'Invalid "{name}"')
    return value


def text_key(text):
    """Get the key to compare typed text with - only its letters and digits, and not a leading article"""
    words = re.sub(r"[^\w\s]", '', text.lower().replace('-', ' ')).split()
    if len(words) > 1 and words[0] in ('a', 'an', 'the'):
        words = words[1:]
    return ''.join(words)
