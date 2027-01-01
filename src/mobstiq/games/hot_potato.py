# Licensed under the MIT License
# https://github.com/craigahobbs/mobstiq/blob/main/LICENSE

"""
Hot Potato
"""

from ..game import Game, InvalidMove, move_int


# The number of players for each potato, and the number of times that each blows up
POTATO_PLAYERS = 4
POTATO_BOOMS = 6

# The least and most that a potato's fuse burns, and the time after it blows up, in seconds
FUSE_SECONDS = (9, 22)
BOOM_SECONDS = 3.5

# The points for throwing a potato, and for holding one when it blows up
THROW_POINTS = 1
BOOM_POINTS = -5

FACES = '😀😎🥳🤪😴🤠👽🤖👻🎃🐶🐱🦊🐸🐵🦄🐔🐙🍕🍔🍩🍉🌵🌈⚽🎸🚀🚗🎁💎'


def count_potatoes(count):
    """Get the number of potatoes for a number of players - there's always someone to throw one to"""
    return (count + POTATO_PLAYERS - 1) // POTATO_PLAYERS


class HotPotato(Game):
    INFO = {
        'name': 'hotPotato',
        'title': 'Hot Potato',
        'emoji': '🥔',
        'color': '#d84315',
        'group': 'Action',
        'minPlayers': 2,
        'maxPlayers': 12,
        'underdogs': True,
        'description': 'It\'s ticking. Find the match and throw it at someone. Anyone!',
        'rules': [
            'If you\'re holding a hot potato, find the matching picture on your phone.',
            f'Then choose who to throw it to - that\'s {THROW_POINTS} point. No one knows when it will blow!',
            f'If it blows up in your hands, you lose {-BOOM_POINTS} points. The big screen counts the blasts that are left. '
            'After the last one, the most points wins.'
        ]
    }
    POLL = 120


    def __init__(self, names, now, rand):
        super().__init__(names, now, rand)

        # The potatoes - each has the seat of its holder, the time when it blows up, and, for a while after, who it blew up on
        self.potatoes = [
            {'holder': None, 'boom': None, 'time': now + 3 + 2 * index} for index in range(count_potatoes(len(names)))
        ]
        self.booms = POTATO_BOOMS * len(self.potatoes)

        # The holders' puzzles, by seat - each has the picture to find, the choices, and whether it's found
        self.puzzles = {}
        self.next_potato()


    def next_potato(self):
        """Start the timer for the next potato to blow up or to be thrown in"""
        self.start_timer(min(potato['time'] for potato in self.potatoes) - self.now, False)


    def free_seats(self):
        """Get the seats of the players that aren't holding a potato"""
        return [seat for seat in self.seats() if seat not in self.puzzles]


    def held_potato(self, seat):
        """Get the potato that a player is holding, if any"""
        return next((potato for potato in self.potatoes if potato['holder'] == seat), None)


    def new_puzzle(self, seat):
        """Give a player a new puzzle"""
        choices = self.rand.sample(FACES, 9)
        self.puzzles[seat] = {'find': self.rand.choice(choices), 'choices': choices, 'found': False}


    def catch(self, potato, seat):
        """A player catches a potato"""
        potato['holder'] = seat
        self.new_puzzle(seat)


    def timeout(self):
        potato = min(self.potatoes, key=lambda potato: potato['time'])
        holder = potato['holder']
        if holder is not None:
            # The potato blows up
            potato.update({'holder': None, 'boom': holder, 'time': self.now + BOOM_SECONDS})
            del self.puzzles[holder]
            self.scores[holder] += BOOM_POINTS
            self.booms -= 1
            self.event('explosion', f'Boom! Sorry, {self.names[holder]}.')
        elif self.booms <= 0:
            self.finish_scores()
            return
        else:
            # Throw in a new potato
            potato.update({'boom': None, 'time': self.now + self.rand.uniform(*FUSE_SECONDS)})
            self.catch(potato, self.rand.choice(self.free_seats()))
            self.event('warning', f'{self.names[potato["holder"]]} has a hot potato!')
        self.next_potato()


    def move(self, seat, move):
        if seat not in self.puzzles:
            raise InvalidMove('The player has no potato')
        puzzle = self.puzzles[seat]
        if not puzzle['found']:
            if puzzle['choices'][move_int(move, 'choice', len(puzzle['choices']))] == puzzle['find']:
                puzzle['found'] = True
            else:
                self.new_puzzle(seat)
                self.event('error')
            return
        target = move_int(move, 'throw', len(self.names))
        if target not in self.free_seats():
            raise InvalidMove("The player can't catch it")
        del self.puzzles[seat]
        self.scores[seat] += THROW_POINTS
        self.catch(self.held_potato(seat), target)
        self.event('jump')


    def left(self, seat):
        # Too many potatoes for the players that are left? If so, one leaves with the player. If not, someone else gets theirs.
        held = self.held_potato(seat)
        if len(self.potatoes) > count_potatoes(len(self.seats())):
            potato = held or self.potatoes[-1]
            self.potatoes = [other for other in self.potatoes if other is not potato]
            self.puzzles.pop(potato['holder'], None)
            self.next_potato()
        elif held is not None:
            del self.puzzles[seat]
            self.catch(held, self.rand.choice(self.free_seats()))


    def waiting(self):
        return sorted(self.puzzles)


    def status(self, seat):
        if seat in self.puzzles:
            return 'Throw it!' if self.puzzles[seat]['found'] else 'Find the match!'
        return 'Look innocent…' if seat is not None else 'It\'s ticking…'


    def prompt(self, seat):
        if seat in self.puzzles:
            return 'Tap who to throw it to' if self.puzzles[seat]['found'] else 'Quick! Find the picture that matches, to throw it.'
        if seat is None:
            return f'Is it yours? Throw it from your phone, before it blows! That\'s {BOOM_POINTS} points.'
        return 'If you get a potato, get rid of it before it blows!'


    def view(self, seat):
        view = {'potatoes': [{'holder': potato['holder'], 'boom': potato['boom']} for potato in self.potatoes]}
        if seat is None:
            view['booms'] = max(0, self.booms)
        elif seat in self.puzzles:
            puzzle = self.puzzles[seat]
            if puzzle['found']:
                view['targets'] = self.free_seats()
            else:
                view['find'] = puzzle['find']
                view['choices'] = puzzle['choices']
        return view
