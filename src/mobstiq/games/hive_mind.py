# Licensed under the MIT License
# https://github.com/craigahobbs/mobstiq/blob/main/LICENSE

"""
Hive Mind
"""

from ..game import TIMES, RoundGame, move_int


ROUNDS = 8
QUESTION_SECONDS = 20
REVEAL_SECONDS = 7

# The points for each other player that thinks like you
MATCH_POINTS = 100

# The last question's points are multiplied
LAST_MULTIPLE = 3

QUESTIONS = (
    ('The best pizza topping', 'Pepperoni', 'Mushrooms', 'Extra cheese', 'Pineapple'),
    ('The best superpower', 'Flying', 'Invisibility', 'Time travel', 'Mind reading'),
    ('The worst chore', 'Dishes', 'Laundry', 'Cleaning the bathroom', 'Taking out the trash'),
    ('The best season', 'Spring', 'Summer', 'Fall', 'Winter'),
    ('A robot takes over your job. Now what?', 'Nap', 'Fight the robot', 'Travel', 'Befriend the robot'),
    ('The best pet', 'Dog', 'Cat', 'Fish', 'Lizard'),
    ('The best time of day', 'Morning', 'Afternoon', 'Evening', 'Way past midnight'),
    ('The scariest thing', 'Spiders', 'Heights', 'Clowns', 'Public speaking'),
    ('The best breakfast', 'Pancakes', 'Eggs', 'Cereal', 'Leftover pizza'),
    ('Who here would survive a zombie apocalypse?', 'All of us', 'Only me', 'The quietest one', 'None of us'),
    ('The best movie snack', 'Popcorn', 'Candy', 'Nachos', 'Something snuck in'),
    ('The best vacation', 'Beach', 'Mountains', 'Big city', 'My couch'),
    ('The best ice cream', 'Chocolate', 'Vanilla', 'Strawberry', 'Mint chip'),
    ('A genie gives you one wish', 'Money', 'Health', 'More wishes', 'A dragon'),
    ('The best farm animal', 'Cow', 'Pig', 'Chicken', 'Goat'),
    ('The best way to travel', 'Plane', 'Train', 'Car', 'Boat'),
    ('The worst sound', 'Nails on a chalkboard', 'An alarm clock', 'Loud chewing', 'A mosquito'),
    ('The best potato', 'French fries', 'Mashed', 'Baked', 'Chips'),
    ('The best color', 'Blue', 'Red', 'Green', 'Purple'),
    ('The best cookie', 'Chocolate chip', 'Oatmeal raisin', 'Sugar', 'Peanut butter'),
    ("There's a noise downstairs at night", 'Investigate', 'Hide', 'Send someone else', "It's just the cat"),
    ('The best holiday', 'Christmas', 'Halloween', 'Thanksgiving', "New Year's Eve"),
    ('The best thing to bring to a party', 'Snacks', 'Drinks', 'Games', 'A guitar'),
    ('The best mythical creature', 'Dragon', 'Unicorn', 'Phoenix', 'Bigfoot'),
    ('The best sandwich', 'Grilled cheese', 'BLT', 'Peanut butter and jelly', 'Club'),
    ("You're on a deserted island with one thing", 'A knife', 'A boat', 'A good book', 'Sunscreen'),
    ('The best weather', 'Sunny', 'Rainy', 'Snowy', 'A thunderstorm'),
    ('The worst thing to forget', 'Your phone', 'Your keys', 'A birthday', 'Your pants'),
    ('The best thing at the playground', 'Swings', 'Slide', 'Monkey bars', 'Going home'),
    ('The best thing to do on a rainy day', 'Watch movies', 'Read', 'Play games', 'Jump in puddles'),
    ('The best instrument to play', 'Guitar', 'Piano', 'Drums', 'Kazoo'),
    ('The best ocean animal', 'Dolphin', 'Shark', 'Octopus', 'Sea turtle'),
    ('Aliens land. What do we show them first?', 'Pizza', 'Music', 'The internet', 'The exit'),
    ('The best fruit', 'Apple', 'Mango', 'Strawberry', 'Watermelon'),
    ('The best way to eat an egg', 'Scrambled', 'Fried', 'Boiled', 'In a cake')
)


class HiveMind(RoundGame):
    INFO = {
        'name': 'hiveMind',
        'title': 'Hive Mind',
        'emoji': '🐝',
        'color': '#f57f17',
        'group': 'Party',
        'minPlayers': 3,
        'maxPlayers': 20,
        'underdogs': True,
        'description': 'Don\'t say what you think. Say what everyone thinks.',
        'rules': [
            'There are no right answers. Pick the one that you think most people will pick.',
            f'You get {MATCH_POINTS} points for each other player that picks it too.',
            f'There are {ROUNDS} questions, and the last is worth {TIMES[LAST_MULTIPLE]}. The most points wins. '
            'No talking until everyone\'s answered!'
        ]
    }


    def __init__(self, names, now, rand):
        super().__init__(names, now, rand)
        self.questions = rand.sample(QUESTIONS, ROUNDS)
        self.picks = {}
        self.start_round()


    def start_round(self):
        """Ask the next question"""
        self.round += 1
        self.picks = {}
        self.start_phase('ask', QUESTION_SECONDS, self.seats())
        self.event('beep', self.questions[self.round - 1][0])


    def move(self, seat, move):
        self.answer(seat, move_int(move, 'choice', 4))


    def timeout(self):
        if self.phase == 'ask':
            self.picks = self.answers
            for seat in self.picks:
                self.scores[seat] += self.gain(seat)
            is_match = any(self.gain(seat) for seat in self.picks)
            self.start_phase('reveal', REVEAL_SECONDS)
            self.event('success' if is_match else 'powerdown', None if is_match else 'Not one match!')
        else:
            self.next_round(ROUNDS)


    def gain(self, seat):
        """Get a player's points for the last question"""
        if seat not in self.picks:
            return 0
        matches = list(self.picks.values()).count(self.picks[seat]) - 1
        return MATCH_POINTS * matches * self.multiple(ROUNDS, LAST_MULTIPLE)


    def status(self, seat):
        if self.phase == 'reveal':
            return 'Who picked what?' if seat is None else 'A match!' if self.gain(seat) else 'No match'
        return super().status(seat)


    def prompt(self, seat):
        if self.phase == 'ask':
            return 'Pick what you think most people will pick - not what you like best!'
        return f'It\'s {MATCH_POINTS} points for each other player that picked the same' if seat is None else None


    def view(self, seat):
        question, *choices = self.questions[self.round - 1]
        is_reveal = self.phase == 'reveal'
        view = {
            **self.view_round(ROUNDS, LAST_MULTIPLE),
            'question': question,
            'choices': choices,
            'reveal': is_reveal
        }
        if seat is None:
            view['picks'] = [[other for other, pick in self.picks.items() if pick == choice] for choice in range(4)]
        else:
            view['pick'] = self.picks.get(seat, self.answers.get(seat))
            view['gain'] = self.gain(seat) if is_reveal else None
        return view
