# Licensed under the MIT License
# https://github.com/craigahobbs/mobstiq/blob/main/LICENSE

"""
Impostor
"""

from ..game import InvalidMove, RoundGame, move_int


ROUNDS = 3
READ_SECONDS = 12
CLUE_SECONDS = 30
VOTE_SECONDS = 60
GUESS_SECONDS = 25
REVEAL_SECONDS = 12

# The points for voting for the impostor, for the crew if the impostor loses, and for the impostor if they win
VOTE_POINTS = 1
CREW_POINTS = 1
IMPOSTOR_POINTS = 3

# The secret words, by category
WORDS = {
    'Animals': ('Penguin', 'Elephant', 'Shark', 'Kangaroo', 'Owl', 'Octopus', 'Giraffe', 'Snake'),
    'Food': ('Pizza', 'Sushi', 'Pancakes', 'Taco', 'Ice cream', 'Popcorn', 'Salad', 'Spaghetti'),
    'Places': ('Beach', 'Airport', 'Library', 'Hospital', 'Zoo', 'Casino', 'School', 'Gym'),
    'Jobs': ('Dentist', 'Pilot', 'Chef', 'Firefighter', 'Teacher', 'Magician', 'Farmer', 'Lifeguard'),
    'Sports': ('Bowling', 'Surfing', 'Golf', 'Boxing', 'Basketball', 'Skiing', 'Archery', 'Swimming'),
    'Around the House': ('Toaster', 'Mirror', 'Couch', 'Vacuum', 'Fridge', 'Shower', 'Pillow', 'Doorbell'),
    'Fairy Tales': ('Dragon', 'Witch', 'Castle', 'Giant', 'Mermaid', 'Unicorn', 'Frog prince', 'Genie'),
    'Vehicles': ('Submarine', 'Helicopter', 'Bicycle', 'School bus', 'Rocket', 'Canoe', 'Tractor', 'Motorcycle'),
    'Holidays': ('Halloween', 'Christmas', 'Thanksgiving', 'Birthday', "New Year's Eve", 'Easter', "Valentine's Day", 'Wedding'),
    'Weather': ('Tornado', 'Rainbow', 'Blizzard', 'Lightning', 'Fog', 'Heat wave', 'Hail', 'Drizzle'),
    'Music': ('Karaoke', 'Drums', 'Violin', 'Opera', 'Headphones', 'Orchestra', 'Rap', 'Jukebox'),
    'Outdoors': ('Campfire', 'Volcano', 'Waterfall', 'Desert', 'Cave', 'Island', 'Jungle', 'Glacier')
}


class Impostor(RoundGame):
    INFO = {
        'name': 'impostor',
        'title': 'Impostor',
        'emoji': '🕵️',
        'color': '#37474f',
        'group': 'Party',
        'minPlayers': 3,
        'maxPlayers': 12,
        'underdogs': True,
        'description': 'Everyone knows the secret word. Except one of you.',
        'rules': [
            'Everyone\'s phone shows the same secret word - except the impostor\'s. Keep yours hidden!',
            'Take turns saying a one-word clue out loud. Too obvious, and the impostor will work out the word.',
            'Then vote for who you think the impostor is. If they\'re caught, they get one guess at the word to steal the win.',
            f'The impostor gets {IMPOSTOR_POINTS} points for a win. The others get {CREW_POINTS}, and {VOTE_POINTS} more for a right vote. '
            f'The most points after {ROUNDS} rounds wins.'
        ]
    }


    def __init__(self, names, now, rand):
        super().__init__(names, now, rand)
        self.categories = rand.sample(list(WORDS), ROUNDS)
        self.impostors = []
        self.impostor = None
        self.word = None

        # The seats of the players that are yet to say a clue, and the last votes, by seat
        self.speakers = []
        self.votes = {}

        # How the round ended
        self.result = None
        self.start_round()


    def start_round(self):
        """Deal the next secret word"""
        self.round += 1

        # Everyone's the impostor once before anyone's the impostor twice
        seats = self.seats()
        others = [seat for seat in seats if seat not in self.impostors] or seats
        self.impostor = self.rand.choice(others)
        self.impostors.append(self.impostor)
        self.word = self.rand.choice(WORDS[self.categories[self.round - 1]])
        self.speakers = self.rand.sample(seats, len(seats))
        self.votes = {}
        self.result = None
        self.start_phase('read', READ_SECONDS, show=True)
        self.event('beep', 'Look at your phone, and keep it a secret')


    def timeout(self):
        if self.phase in ('read', 'clue') and self.speakers:
            speaker = self.speakers.pop(0)
            self.start_phase('clue', CLUE_SECONDS, [speaker])
            self.event('blip', f'{self.names[speaker]}, say your clue')
        elif self.phase in ('read', 'clue'):
            self.start_phase('vote', VOTE_SECONDS, self.seats())
            self.event('warning', 'Who is the impostor?')
        elif self.phase == 'vote':
            self.count_votes()
        elif self.phase == 'guess':
            self.end_round(self.answers.get(self.impostor))
        else:
            self.next_round(ROUNDS)


    def count_votes(self):
        """Is the impostor caught? They are if they have the most votes, and no one's tied with them."""
        self.votes = self.answers
        for seat, vote in self.votes.items():
            if vote == self.impostor:
                self.scores[seat] += VOTE_POINTS
        votes = list(self.votes.values())
        if all(votes.count(self.impostor) > votes.count(seat) for seat in range(len(self.names)) if seat != self.impostor):
            self.start_phase('guess', GUESS_SECONDS, [self.impostor])
            self.event('success', f'You caught {self.names[self.impostor]}! But can they guess the word?')
        else:
            self.end_round(None, True)


    def end_round(self, guess, is_escape=False):
        """Show the word and the impostor, and score the round"""
        if is_escape or (guess is not None and WORDS[self.categories[self.round - 1]][guess] == self.word):
            self.result = 'escaped' if is_escape else 'guessed'
            self.scores[self.impostor] += IMPOSTOR_POINTS
            say = f'The impostor {"was" if is_escape else "wins! It was"} {self.names[self.impostor]}!'
            self.event('gameover', say)
        else:
            self.result = 'caught'
            for seat in self.seats():
                if seat != self.impostor:
                    self.scores[seat] += CREW_POINTS
            self.event('powerup', f'The crew wins! The word was {self.word}.')
        self.start_phase('reveal', REVEAL_SECONDS)


    def move(self, seat, move):
        if self.phase == 'clue':
            self.answer(seat, True)
        elif self.phase == 'vote':
            vote = move_int(move, 'vote', len(self.names))
            if vote == seat or vote in self.gone:
                raise InvalidMove("The player can't be voted for")
            self.answer(seat, vote)
        else:
            self.answer(seat, move_int(move, 'guess', len(WORDS[self.categories[self.round - 1]])))


    def left(self, seat):
        if seat in self.speakers:
            self.speakers.remove(seat)
        if seat == self.impostor and self.phase != 'reveal':
            self.stop_timer()
            self.end_round(None)
        else:
            super().left(seat)


    def status(self, seat):
        if self.phase == 'read':
            return 'Look at your phone' if seat is None else 'Keep this secret!'
        if self.phase == 'clue':
            speaker = self.asked[0]
            return 'Say a one-word clue out loud!' if seat == speaker else f'{self.names[speaker]}\'s clue…'
        if self.phase == 'vote':
            return 'Who is the impostor?' if seat is None or seat in self.waiting() else super().status(seat)
        if self.phase == 'guess':
            return 'Guess the word!' if seat == self.impostor else f'{self.names[self.impostor]} is guessing the word…'
        return 'It was you!' if seat == self.impostor else f'It was {self.names[self.impostor]}!'


    def prompt(self, seat):
        is_impostor = seat == self.impostor
        if self.phase == 'read':
            if seat is None:
                return 'Everyone knows the secret word - except for one of you, the impostor'
            return 'Listen to the clues, and act like you know' if is_impostor else 'You\'ll each say a clue. One of you is faking it!'
        if self.phase == 'clue':
            if seat == self.asked[0]:
                return 'Bluff! Say a word that might fit.' if is_impostor else 'Show that you know the word, but don\'t give it away'
            return 'Listen closely. Who doesn\'t know the word?'
        if self.phase == 'vote':
            return 'Vote on your phone for who you think didn\'t know the word' if seat is None else 'Who didn\'t know the word?'
        return None


    def view(self, seat):
        is_reveal = self.phase == 'reveal'
        is_shown = self.phase in ('guess', 'reveal')
        category = self.categories[self.round - 1]
        view = {
            'phase': self.phase,
            **self.view_round(ROUNDS),
            'category': category,
            'speaker': self.asked[0] if self.phase == 'clue' else None,
            'impostor': self.impostor if is_shown else None,
            'votes': [{'seat': voter, 'vote': vote} for voter, vote in self.votes.items()] if is_shown else [],
            'result': self.result,
            'word': self.word if is_reveal or (seat is not None and seat != self.impostor) else None
        }
        if seat is not None:
            view['answering'] = seat in self.waiting()
            view['secret'] = seat == self.impostor
            view['choices'] = WORDS[category] if self.phase == 'guess' and seat == self.impostor else []
        return view
