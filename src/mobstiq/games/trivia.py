# Licensed under the MIT License
# https://github.com/craigahobbs/mobstiq/blob/main/LICENSE

"""
Trivia Blitz
"""

from ..game import TIMES, RoundGame, move_int
from .trivia_questions import QUESTIONS


ROUNDS = 10
QUESTION_SECONDS = 18
REVEAL_SECONDS = 6

# The points for a right answer, and the most points for a fast one
RIGHT_POINTS = 500
FAST_POINTS = 500

# The last question's points are multiplied
LAST_MULTIPLE = 3


class Trivia(RoundGame):
    INFO = {
        'name': 'trivia',
        'title': 'Trivia Blitz',
        'emoji': '🧠',
        'color': '#4527a0',
        'group': 'Party',
        'minPlayers': 1,
        'maxPlayers': 20,
        'underdogs': True,
        'description': 'Ten questions. Know it, or guess fast and look confident.',
        'rules': [
            'The question is on the big screen. Tap your answer on your phone.',
            'Right answers score more the faster you are. Wrong answers score nothing, so guess!',
            f'There are {ROUNDS} questions, and the last is worth {TIMES[LAST_MULTIPLE]}. The most points wins.'
        ]
    }


    def __init__(self, names, now, rand):
        super().__init__(names, now, rand)

        # Each question is from a different category, until they're all used
        categories = rand.sample(list(QUESTIONS), len(QUESTIONS))
        self.questions = []
        while len(self.questions) < ROUNDS:
            category = categories[len(self.questions) % len(categories)]
            question = (category, *rand.choice(QUESTIONS[category]))
            if question not in self.questions:
                self.questions.append(question)

        self.choices = []
        self.right = None

        # The points for the last question, by seat
        self.gains = {}
        self.picks = {}
        self.start_round()


    def start_round(self):
        """Ask the next question"""
        _, question, *choices = self.questions[self.round]
        self.round += 1
        self.choices = self.rand.sample(choices, len(choices))
        self.right = self.choices.index(choices[0])
        self.gains = {}
        self.picks = {}
        self.start_phase('ask', QUESTION_SECONDS, self.seats())
        self.event('beep', question)


    def move(self, seat, move):
        choice = move_int(move, 'choice', len(self.choices))
        gain = 0
        if choice == self.right and self.phase == 'ask':
            gain = RIGHT_POINTS + round(FAST_POINTS * (self.deadline - self.now) / QUESTION_SECONDS)
            gain *= self.multiple(ROUNDS, LAST_MULTIPLE)
        if seat in self.waiting():
            self.gains[seat] = gain
            self.picks[seat] = choice
        self.answer(seat, choice)


    def timeout(self):
        if self.phase == 'ask':
            for seat, gain in self.gains.items():
                self.scores[seat] += gain
            self.start_phase('reveal', REVEAL_SECONDS)
            self.event('success' if any(self.gains.values()) else 'powerdown', self.choices[self.right])
        else:
            self.next_round(ROUNDS)


    def status(self, seat):
        if self.phase == 'reveal':
            return 'You got it!' if self.gains.get(seat) else f'It\'s {self.choices[self.right]}!'
        return super().status(seat)


    def prompt(self, seat):
        if self.phase == 'ask' and (seat is None or seat in self.waiting()):
            return 'Tap the right answer on your phone - the faster you are, the more points you get' if seat is None else 'Be quick!'
        return None


    def view(self, seat):
        category, question, *_ = self.questions[self.round - 1]
        is_reveal = self.phase == 'reveal'
        view = {
            **self.view_round(ROUNDS, LAST_MULTIPLE),
            'category': category,
            'question': question,
            'choices': self.choices,
            'right': self.right if is_reveal else None
        }
        if seat is None:
            view['picks'] = [[other for other, pick in self.picks.items() if pick == choice] for choice in range(4)] if is_reveal else []
        else:
            view['pick'] = self.picks.get(seat)
            view['gain'] = self.gains.get(seat, 0) if is_reveal else None
        return view
