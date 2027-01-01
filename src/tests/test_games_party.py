# Licensed under the MIT License
# https://github.com/craigahobbs/mobstiq/blob/main/LICENSE

from mobstiq.games.bingo import CALL_SECONDS, FREE, NUMBERS, PENALTY_CALLS, Bingo
from mobstiq.games.doodle import (
    DRAW_SECONDS, DRAWER_POINTS, FAST_POINTS, FOUND_SECONDS, GUESS_POINTS, MAX_STROKE, MAX_STROKES, REVEAL_SECONDS, Doodle
)
from mobstiq.games.fibs import (
    FACTS, FOOL_POINTS, LAST_MULTIPLE as FIBS_MULTIPLE, ROUNDS as FIBS_ROUNDS, TRUTH_POINTS, VOTE_SECONDS, WRITE_SECONDS, Fibs
)
from mobstiq.games.hive_mind import (
    LAST_MULTIPLE as HIVE_MULTIPLE, MATCH_POINTS, QUESTION_SECONDS as HIVE_SECONDS, QUESTIONS as HIVE_QUESTIONS, ROUNDS as HIVE_ROUNDS,
    HiveMind
)
from mobstiq.games.impostor import (
    CLUE_SECONDS, CREW_POINTS, GUESS_SECONDS, IMPOSTOR_POINTS, READ_SECONDS, REVEAL_SECONDS as IMPOSTOR_REVEAL_SECONDS,
    ROUNDS as IMPOSTOR_ROUNDS, VOTE_POINTS, VOTE_SECONDS as IMPOSTOR_VOTE_SECONDS, WORDS as IMPOSTOR_WORDS, Impostor
)
from mobstiq.games.trivia import (
    FAST_POINTS as TRIVIA_FAST_POINTS, LAST_MULTIPLE as TRIVIA_MULTIPLE, QUESTION_SECONDS as TRIVIA_SECONDS, RIGHT_POINTS,
    ROUNDS as TRIVIA_ROUNDS, Trivia
)
from mobstiq.games.trivia_questions import QUESTIONS as TRIVIA_QUESTIONS

from .util import GameTestCase, create_game


class TestDoodle(GameTestCase):

    def create_words(self, count):
        game = create_game(Doodle, count)
        game.words = ['hot dog', 'ghost', 'pizza', 'robot'][:count]
        return game


    def test_draw(self):
        game = self.create_words(3)
        self.assertEqual(game.status(0), 'Draw: hot dog')
        self.assertEqual(game.status(1), 'What is it?')
        self.assertEqual(game.status(None), 'P0 is drawing')
        stroke = {'color': '#ff0000', 'points': [0, 0, 1000, 1000]}
        game.play(0, stroke)
        game.play(0, {'color': '#00ff00', 'points': [5, 5]})
        self.assertListEqual(game.view(None)['strokes'], [stroke, {'color': '#00ff00', 'points': [5, 5]}])
        self.assertListEqual(game.view(0)['strokes'], game.view(None)['strokes'])
        self.assertNotIn('strokes', game.view(1))
        for points in (None, 'abcd', [], [1], [1, 2, 3], [-1, 0], [0, 1001], [0, 1.5], [0, None], [0] * (MAX_STROKE + 2)):
            self.assert_invalid(game, 0, {'color': '#ff0000', 'points': points})
        self.assert_invalid(game, 0, {'points': [5, 5]})

        # Undo and clear
        game.play(0, {'undo': True})
        self.assertListEqual(game.strokes, [stroke])
        game.play(0, stroke)
        game.play(0, {'clear': True})
        self.assertListEqual(game.strokes, [])
        game.play(0, {'undo': True})
        self.assertListEqual(game.strokes, [])

        # There's a limit to how much can be drawn
        for _ in range(MAX_STROKES):
            game.play(0, stroke)
        self.assert_invalid(game, 0, stroke)


    def test_guess(self):
        game = self.create_words(3)
        game.play(1, {'guess': 'a  banana'})
        self.assertDictEqual(
            game.view(1), {
                'phase': 'draw', 'drawer': 0, 'round': 1, 'rounds': 3, 'multiple': 1, 'guessing': True, 'letters': [3, 3],
                'last': 'a banana', 'gain': None
            }
        )
        self.assertIsNone(game.view(2)['last'])
        self.assertListEqual(game.view(None)['guesses'], [{'seat': 1, 'guess': 'a banana'}])
        self.assert_invalid(game, 1, {'guess': ' '})

        # A right guess scores more the faster it is, and leaves the others less time
        game.advance(15)
        game.play(1, {'guess': 'A Hot-Dog!'})
        gain = GUESS_POINTS + round(FAST_POINTS * (DRAW_SECONDS - 15) / DRAW_SECONDS)
        self.assertListEqual(game.scores, [DRAWER_POINTS, gain, 0])
        self.assertEqual(game.deadline, 15 + FOUND_SECONDS)
        self.assertEqual(game.status(1), 'You got it!')
        self.assert_invalid(game, 1, {'guess': 'pizza'})
        self.assertFalse(game.view(1)['guessing'])

        # Everyone got it
        game.play(2, {'guess': 'hotdog'})
        self.assertEqual(game.phase, 'reveal')
        self.assertEqual(game.status(None), 'It was hot dog!')
        self.assertEqual(game.scores[0], 2 * DRAWER_POINTS)
        self.assertEqual(game.view(1)['gain'], gain)
        self.assert_invalid(game, 0, {'undo': True})
        self.assertEqual(game.view(None)['gains'][0], {'seat': 1, 'gain': gain})


    def test_hint(self):
        game = self.create_words(3)
        self.assertEqual(game.view(None)['hint'], '___ ___')
        game.advance(DRAW_SECONDS * 0.6)
        self.assertEqual(game.view(None)['hint'], 'h__ ___')
        game.advance(DRAW_SECONDS * 0.8)
        self.assertEqual(game.view(None)['hint'], 'h__ __g')
        game.advance(DRAW_SECONDS)
        self.assertEqual(game.view(None)['hint'], 'hot dog')


    def test_over(self):
        # Everyone draws once
        game = self.create_words(3)
        for seat in range(3):
            self.assertEqual(game.drawer, seat)
            game.advance(game.now + DRAW_SECONDS)
            game.advance(game.now + REVEAL_SECONDS)
        self.assertListEqual(game.winners, [0, 1, 2])


    def test_left(self):
        # The player that's drawing leaves
        game = self.create_words(4)
        game.leave(0)
        self.assertEqual(game.phase, 'reveal')

        # A player that hasn't drawn leaves, and there aren't enough players
        game.advance(REVEAL_SECONDS)
        self.assertEqual(game.drawer, 1)
        game.leave(2)
        self.assertListEqual(game.winners, [1, 3])

        # The main screen still has something to show
        self.assertEqual(game.view(None)['hint'], 'ghost')

        # A player that hasn't drawn leaves, but there are enough players
        game = self.create_words(4)
        game.leave(1)
        self.assertEqual(game.phase, 'draw')
        self.assertListEqual(game.order, [2, 3])


class TestFibs(GameTestCase):

    def create_facts(self, count):
        game = create_game(Fibs, count)
        game.facts = [('The ____ is blue.', 'moon')] * FIBS_ROUNDS
        return game


    def test_facts(self):
        self.assertTrue(all(fact.count('____') == 1 for fact, _ in FACTS))
        self.assertEqual(len({fact for fact, _ in FACTS}), len(FACTS))


    def test_round(self):
        game = self.create_facts(4)
        self.assertEqual(game.status(0), 'Write a fib!')
        self.assert_invalid(game, 0, {'fib': '?!'})
        self.assert_invalid(game, 0, {'fib': ''})

        # The truth isn't a fib
        game.play(0, {'fib': 'The Moon'})
        self.assertTrue(game.view(0)['truth'])
        self.assertTrue(game.view(0)['answering'])
        game.play(0, {'fib': 'cow'})
        self.assertEqual(game.status(0), 'Waiting for 3…')

        # Players that write the same fib share it
        game.play(1, {'fib': 'A cow'})
        game.play(2, {'fib': 'cheese'})
        game.advance(WRITE_SECONDS)
        self.assertEqual(game.phase, 'vote')
        self.assertEqual(game.status(3), 'Find the truth!')
        options = {option['text']: index for index, option in enumerate(game.view(0)['options'])}
        self.assertSetEqual(set(options), {'moon', 'cow', 'cheese'})
        self.assertNotIn('authors', game.view(None)['options'][0])
        self.assertEqual(game.view(0)['mine'], options['cow'])
        self.assertEqual(game.view(1)['mine'], options['cow'])
        self.assertIsNone(game.view(3)['mine'])

        # Vote
        self.assert_invalid(game, 1, {'option': options['cow']})
        self.assert_invalid(game, 1, {'option': 3})
        game.play(0, {'option': options['moon']})
        game.play(1, {'option': options['cheese']})
        game.play(2, {'option': options['cow']})
        game.play(3, {'option': options['cow']})
        self.assertEqual(game.phase, 'reveal')
        self.assertListEqual(game.scores, [TRUTH_POINTS + 2 * FOOL_POINTS, 2 * FOOL_POINTS, FOOL_POINTS, 0])
        self.assertDictEqual(game.view(None)['options'][options['cow']], {'text': 'cow', 'authors': [0, 1], 'voters': [2, 3]})
        self.assertEqual(game.status(0), 'It was moon!')


    def test_over(self):
        game = self.create_facts(3)
        for number in range(FIBS_ROUNDS):
            self.assertIsNone(game.winners)
            self.assertEqual(game.view(None)['round'], number + 1)

            # No one writes a fib, so the truth is all there is
            game.advance(game.now + WRITE_SECONDS)
            self.assertEqual(len(game.options), 1)
            if number in (0, FIBS_ROUNDS - 1):
                game.play(1, {'option': 0})
            game.advance(game.now + VOTE_SECONDS)
            self.assertEqual(game.phase, 'reveal')
            game.advance(game.now + 10)
        self.assertListEqual(game.scores, [0, TRUTH_POINTS * (1 + FIBS_MULTIPLE), 0])
        self.assertListEqual(game.winners, [1])


class TestHiveMind(GameTestCase):

    def test_questions(self):
        self.assertTrue(all(len(question) == 5 for question in HIVE_QUESTIONS))


    def test_round(self):
        game = create_game(HiveMind, 4)
        self.assert_invalid(game, 0, {'choice': 4})
        game.play(0, {'choice': 2})
        self.assertEqual(game.view(0)['pick'], 2)
        self.assertIsNone(game.view(0)['gain'])
        self.assertListEqual(game.view(None)['picks'], [[], [], [], []])
        self.assert_invalid(game, 0, {'choice': 1})
        game.play(1, {'choice': 2})
        game.play(2, {'choice': 2})
        game.advance(HIVE_SECONDS)
        self.assertListEqual(game.scores, [2 * MATCH_POINTS] * 3 + [0])
        self.assertListEqual(game.view(None)['picks'], [[], [], [0, 1, 2], []])
        self.assertEqual(game.view(0)['gain'], 2 * MATCH_POINTS)
        self.assertEqual(game.view(3)['gain'], 0)
        self.assertEqual(game.events[-1]['sound'], 'success')
        self.assertEqual(game.status(0), 'A match!')
        self.assertEqual(game.status(3), 'No match')
        self.assertEqual(game.status(None), 'Who picked what?')


    def test_over(self):
        game = create_game(HiveMind, 3)
        for number in range(HIVE_ROUNDS):
            self.assertIsNone(game.winners)
            game.play(0, {'choice': 0})
            game.play(1, {'choice': 0 if number == HIVE_ROUNDS - 1 else 1})
            game.play(2, {'choice': 2})
            if number == 0:
                self.assertEqual(game.events[-1]['say'], 'Not one match!')
            game.advance(game.now + 7)
        self.assertListEqual(game.scores, [HIVE_MULTIPLE * MATCH_POINTS, HIVE_MULTIPLE * MATCH_POINTS, 0])
        self.assertListEqual(game.winners, [0, 1])


class TestImpostor(GameTestCase):

    def start_vote(self, count):
        """Get a game at the first vote - the first player is the impostor"""
        game = create_game(Impostor, count)
        game.impostor = 0
        game.impostors = [0]
        game.advance(READ_SECONDS)
        for _ in range(count):
            self.assertEqual(game.phase, 'clue')
            game.play(game.waiting()[0], {'done': True})
        self.assertEqual(game.phase, 'vote')
        return game


    def test_clues(self):
        game = create_game(Impostor, 3)
        self.assertEqual(game.status(None), 'Look at your phone')
        self.assertEqual(game.status(0), 'Keep this secret!')
        self.assert_invalid(game, 0, {'guess': 0})

        # Everyone but the impostor can see the word
        impostor = game.impostor
        other = (impostor + 1) % 3
        self.assertIsNone(game.view(impostor)['word'])
        self.assertTrue(game.view(impostor)['secret'])
        self.assertEqual(game.view(other)['word'], game.word)
        self.assertFalse(game.view(other)['secret'])
        self.assertIsNone(game.view(None)['word'])
        self.assertIn(game.word, IMPOSTOR_WORDS[game.view(None)['category']])

        # The players say a clue one at a time
        game.advance(READ_SECONDS)
        speaker = game.view(None)['speaker']
        self.assertListEqual(game.waiting(), [speaker])
        self.assertEqual(game.status(speaker), 'Say a one-word clue out loud!')
        self.assertEqual(game.status((speaker + 1) % 3), f"P{speaker}'s clue…")
        self.assert_invalid(game, (speaker + 1) % 3, {'done': True})
        game.play(speaker, {'done': True})
        self.assertNotEqual(game.view(None)['speaker'], speaker)
        game.advance(game.now + CLUE_SECONDS)
        game.advance(game.now + CLUE_SECONDS)
        self.assertEqual(game.phase, 'vote')


    def test_caught(self):
        game = self.start_vote(4)
        self.assertEqual(game.status(1), 'Who is the impostor?')
        self.assert_invalid(game, 1, {'vote': 1})
        self.assert_invalid(game, 1, {'vote': 4})
        game.play(0, {'vote': 1})
        self.assertEqual(game.status(0), 'Waiting for 3…')
        for seat in (1, 2, 3):
            game.play(seat, {'vote': 0})

        # The impostor is caught, but they can still win if they guess the word
        self.assertEqual(game.phase, 'guess')
        self.assertListEqual(game.scores, [0, VOTE_POINTS, VOTE_POINTS, VOTE_POINTS])
        self.assertEqual(game.status(0), 'Guess the word!')
        self.assertEqual(game.status(1), 'P0 is guessing the word…')
        self.assertEqual(game.view(None)['impostor'], 0)
        self.assertEqual(game.view(None)['votes'][0], {'seat': 0, 'vote': 1})
        self.assertListEqual(game.view(1)['choices'], [])
        choices = game.view(0)['choices']
        self.assertEqual(len(choices), 8)
        self.assert_invalid(game, 1, {'guess': 0})
        game.play(0, {'guess': (choices.index(game.word) + 1) % 8})
        self.assertEqual(game.view(None)['result'], 'caught')
        self.assertEqual(game.view(None)['word'], game.word)
        self.assertEqual(game.status(0), 'It was you!')
        self.assertEqual(game.status(None), 'It was P0!')
        self.assertListEqual(game.scores, [0] + [VOTE_POINTS + CREW_POINTS] * 3)

        # Someone else is the next impostor
        game.advance(game.now + IMPOSTOR_REVEAL_SECONDS)
        self.assertEqual(game.round, 2)
        self.assertNotEqual(game.impostor, 0)


    def test_guessed(self):
        game = self.start_vote(3)
        for seat in (1, 2):
            game.play(seat, {'vote': 0})
        game.play(0, {'vote': 1})
        game.play(0, {'guess': game.view(0)['choices'].index(game.word)})
        self.assertEqual(game.view(None)['result'], 'guessed')
        self.assertListEqual(game.scores, [IMPOSTOR_POINTS, VOTE_POINTS, VOTE_POINTS])


    def test_guess_timeout(self):
        game = self.start_vote(3)
        game.play(1, {'vote': 0})
        game.advance(game.now + IMPOSTOR_VOTE_SECONDS)
        self.assertEqual(game.phase, 'guess')
        game.advance(game.now + GUESS_SECONDS)
        self.assertEqual(game.result, 'caught')


    def test_escaped(self):
        # A tie isn't enough to catch the impostor - and neither is no votes
        for votes in ({1: 0, 0: 1}, {}):
            game = self.start_vote(3)
            for seat, vote in votes.items():
                game.play(seat, {'vote': vote})
            game.advance(game.now + IMPOSTOR_VOTE_SECONDS)
            self.assertEqual(game.result, 'escaped')
            self.assertEqual(game.scores[0], IMPOSTOR_POINTS)


    def test_over(self):
        game = self.start_vote(3)
        for _ in range(IMPOSTOR_ROUNDS):
            self.assertIsNone(game.winners)
            while game.phase != 'reveal':
                game.advance(game.alarm)
            game.advance(game.alarm)
        self.assertSetEqual(set(game.impostors), {0, 1, 2})
        self.assertListEqual(game.winners, [0, 1, 2])


    def test_left(self):
        # The impostor leaves - the crew wins the round
        game = self.start_vote(5)
        game.leave(0)
        self.assertEqual(game.result, 'caught')
        self.assertListEqual(game.scores, [0] + [CREW_POINTS] * 4)
        self.assertEqual(game.alarm, game.now + IMPOSTOR_REVEAL_SECONDS)

        # The impostor leaves after the round's over
        game = self.start_vote(5)
        game.advance(game.now + IMPOSTOR_VOTE_SECONDS)
        game.leave(0)
        self.assertEqual(game.result, 'escaped')

        # A player leaves before their clue - and then can't be voted for
        game = create_game(Impostor, 5)
        game.impostor = 0
        game.advance(READ_SECONDS)
        seat = next(seat for seat in game.speakers if seat != 0)
        game.leave(seat)
        self.assertNotIn(seat, game.speakers)
        while game.phase == 'clue':
            game.advance(game.alarm)
        self.assert_invalid(game, next(other for other in game.waiting() if other != seat), {'vote': seat})

        # The player that's saying a clue leaves
        game = create_game(Impostor, 5)
        game.advance(READ_SECONDS)
        speaker = game.waiting()[0]
        game.impostor = (speaker + 1) % 5
        game.leave(speaker)
        self.assertEqual(game.phase, 'clue')
        self.assertNotEqual(game.waiting(), [speaker])


class TestTrivia(GameTestCase):

    def test_questions(self):
        questions = [question for category in TRIVIA_QUESTIONS.values() for question in category]
        self.assertTrue(all(len(question) == 5 and len(set(question[1:])) == 4 for question in questions))
        self.assertEqual(len({question[0] for question in questions}), len(questions))


    def test_round(self):
        game = create_game(Trivia, 3)
        right = game.right
        self.assertIsNone(game.view(0)['right'])
        self.assert_invalid(game, 0, {'choice': 4})
        game.play(0, {'choice': right})
        self.assertEqual(game.view(0)['pick'], right)
        self.assertIsNone(game.view(0)['gain'])
        self.assertListEqual(game.view(None)['picks'], [])
        self.assert_invalid(game, 0, {'choice': right})
        game.advance(TRIVIA_SECONDS / 2)
        game.play(1, {'choice': right})
        self.assertListEqual(game.scores, [0, 0, 0])
        game.play(2, {'choice': (right + 1) % 4})

        # A fast answer scores more
        self.assertListEqual(game.scores, [RIGHT_POINTS + TRIVIA_FAST_POINTS, RIGHT_POINTS + TRIVIA_FAST_POINTS // 2, 0])
        self.assertEqual(game.view(None)['right'], right)
        self.assertListEqual(game.view(None)['picks'][right], [0, 1])
        self.assertEqual(game.status(0), 'You got it!')
        self.assertEqual(game.status(2), f'It\'s {game.choices[right]}!')
        self.assertEqual(game.status(None), f'It\'s {game.choices[right]}!')
        self.assertEqual(game.view(2)['gain'], 0)
        self.assert_invalid(game, 0, {'choice': right})


    def test_over(self):
        # The categories aren't all used before one is used again - unless there are fewer of them than there are questions
        game = create_game(Trivia, 2)
        self.assertEqual(len({question[0] for question in game.questions}), min(TRIVIA_ROUNDS, len(TRIVIA_QUESTIONS)))
        self.assertEqual(len(set(game.questions)), TRIVIA_ROUNDS)
        for number in range(TRIVIA_ROUNDS):
            self.assertIsNone(game.winners)
            self.assertEqual(game.round, number + 1)
            if number == TRIVIA_ROUNDS - 1:
                game.play(1, {'choice': game.right})
            game.advance(game.alarm)
            game.advance(game.alarm)
        self.assertListEqual(game.scores, [0, TRIVIA_MULTIPLE * (RIGHT_POINTS + TRIVIA_FAST_POINTS)])
        self.assertListEqual(game.winners, [1])


class TestBingo(GameTestCase):

    def test_cards(self):
        game = create_game(Bingo, 30)
        self.assertSetEqual(set(game.balls), set(range(1, NUMBERS + 1)))
        for card in game.cards:
            self.assertEqual(len(set(card)), 25)
            self.assertTrue(all(column * 15 < card[row * 5 + column] <= (column + 1) * 15 for row in range(5) for column in range(5)))


    def test_bingo(self):
        game = create_game(Bingo, 2)
        self.assertIsNone(game.view(0)['ball'])
        self.assertEqual(game.status(None), 'Listen for your numbers!')
        self.assertEqual(game.status(0), 'Tap your numbers')

        # The first numbers called are the first player's top row
        game.balls = game.cards[0][:5] + [ball for ball in game.balls if ball not in game.cards[0][:5]]
        self.assert_invalid(game, 0, {'cell': 0})
        self.assert_invalid(game, 0, {'cell': FREE})
        self.assertIsNone(game.view(0)['card'][FREE])
        for cell in range(5):
            game.advance(game.now + CALL_SECONDS)
            self.assertEqual(game.view(0)['ball'], game.cards[0][cell])
            self.assertEqual(game.events[-1]['say'], f'{"BINGO"[cell]} {game.cards[0][cell]}')
            game.play(0, {'cell': cell})
        self.assert_invalid(game, 0, {'cell': 0})
        self.assertDictEqual(game.view(None), {'balls': game.cards[0][:5], 'marks': [6, 1]})
        game.play(0, {'bingo': True})
        self.assertListEqual(game.winners, [0])
        self.assertSequenceEqual(game.view(0)['line'], (0, 1, 2, 3, 4))
        self.assertListEqual(game.view(1)['line'], [])
        self.assertEqual(game.summary, 'P0 called bingo after 5 numbers')


    def test_false_bingo(self):
        game = create_game(Bingo, 2)
        game.play(1, {'bingo': True})
        self.assertEqual(game.events[-1]['say'], 'False bingo, P1!')
        self.assertTrue(game.view(1)['penalty'])
        self.assertEqual(game.status(1), 'False bingo! Wait 3 calls')
        self.assert_invalid(game, 1, {'bingo': True})
        game.advance(PENALTY_CALLS * CALL_SECONDS)
        self.assertFalse(game.view(1)['penalty'])
        game.play(1, {'bingo': True})


    def test_no_bingo(self):
        game = create_game(Bingo, 2)
        game.advance(NUMBERS * CALL_SECONDS)
        self.assertIsNone(game.winners)
        game.advance((NUMBERS + 1) * CALL_SECONDS)
        self.assertListEqual(game.winners, [])
        self.assertEqual(game.summary, 'No one called bingo!')
