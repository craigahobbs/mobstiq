# Licensed under the MIT License
# https://github.com/craigahobbs/mobstiq/blob/main/LICENSE

import unittest

from mobstiq.game import Game, InvalidMove, RoundGame, TurnGame, move_choice, move_int, move_text, text_key

from .util import create_game


class PlainGame(Game):
    INFO = {'minPlayers': 1}


class UnderdogGame(Game):
    INFO = {'minPlayers': 2}
    UNDERDOGS = True


class TimerGame(Game):
    INFO = {'minPlayers': 1}

    def __init__(self, names, now, rand):
        super().__init__(names, now, rand)
        self.timeouts = []
        self.start_timer(5)

    def timeout(self):
        self.timeouts.append(self.now)
        if len(self.timeouts) == 3:
            self.finish([])
        else:
            self.start_timer(5, False)


class PlainTurnGame(TurnGame):
    INFO = {'minPlayers': 2}
    SCORED = False


class PlainRoundGame(RoundGame):
    INFO = {'minPlayers': 1}

    def __init__(self, names, now, rand):
        super().__init__(names, now, rand)
        self.rounds = []
        self.start_phase('ask', 10, self.seats())

    def move(self, seat, move):
        self.answer(seat, move['answer'])

    def timeout(self):
        self.rounds.append(self.answers)
        self.start_phase('reveal', 5)


class TestGame(unittest.TestCase):

    def test_state(self):
        game = create_game(PlainGame, 2)
        self.assertIsNone(game.move(0, {}))
        self.assertIsNone(game.timeout())
        self.assertDictEqual(game.state(0), {'poll': 250, 'view': None, 'waiting': [], 'status': '', 'scores': [0, 0]})
        self.assertDictEqual(
            game.state(None), {'poll': 250, 'view': None, 'waiting': [], 'status': '', 'scores': [0, 0], 'events': []}
        )


    def test_events(self):
        game = create_game(PlainGame, 2)
        for number in range(6):
            game.event('beep', f'Event {number}')

        # Only the last few are kept
        self.assertListEqual(game.state(None)['events'], [
            {'id': 3, 'sound': 'beep', 'say': 'Event 2'},
            {'id': 4, 'sound': 'beep', 'say': 'Event 3'},
            {'id': 5, 'sound': 'beep', 'say': 'Event 4'},
            {'id': 6, 'sound': 'beep', 'say': 'Event 5'}
        ])


    def test_timer(self):
        game = create_game(TimerGame, 1)
        self.assertEqual(game.state(0)['deadline'], 5000)
        self.assertEqual(game.state(0)['duration'], 5000)
        game.advance(4.9)
        self.assertListEqual(game.timeouts, [])

        # Every timer that ran out on the way is called, at the time it ran out
        game.advance(11)
        self.assertListEqual(game.timeouts, [5, 10])
        self.assertEqual(game.now, 11)
        self.assertNotIn('deadline', game.state(0))

        # The timer stops when the game is over
        game.advance(100)
        self.assertListEqual(game.timeouts, [5, 10, 15])
        self.assertListEqual(game.winners, [])


    def test_finish(self):
        for count, winners, summary, event in (
                (1, [0], 'Nice', {'id': 1, 'sound': 'success', 'say': 'Nice'}),
                (1, [], 'Boom', {'id': 1, 'sound': 'gameover', 'say': 'Boom'}),
                (3, [], None, {'id': 1, 'sound': 'gameover', 'say': 'Game over!'}),
                (3, [], 'Nobody', {'id': 1, 'sound': 'gameover', 'say': 'Nobody'}),
                (3, [0, 1, 2], None, {'id': 1, 'sound': 'gameover', 'say': "It's a tie!"}),
                (3, [1], None, {'id': 1, 'sound': 'powerup', 'say': 'P1 wins!'}),
                (4, [0, 1, 3], None, {'id': 1, 'sound': 'powerup', 'say': 'P0, P1 and P3 win!'})
        ):
            with self.subTest(count=count, winners=winners):
                game = create_game(PlainGame, count)
                game.finish(winners, summary)
                state = game.state(None)
                self.assertListEqual(state['winners'], winners)
                self.assertEqual(state['summary'], summary)
                self.assertListEqual(state['events'], [event])


    def test_play(self):
        game = create_game(PlainGame, 3)
        game.play(0, {})
        game.leave(0)
        with self.assertRaises(InvalidMove):
            game.play(0, {})
        game.finish([1])
        with self.assertRaises(InvalidMove):
            game.play(1, {})


    def test_leave(self):
        game = create_game(PlainTurnGame, 3)
        game.leave(1)
        self.assertIsNone(game.winners)
        self.assertListEqual(game.seats(), [0, 2])

        # There aren't enough players - whoever's left wins
        game.leave(0)
        self.assertListEqual(game.winners, [2])

        # Leaving a game that's over doesn't change who won
        game.leave(2)
        self.assertListEqual(game.winners, [2])


    def test_leave_everyone(self):
        game = create_game(PlainGame, 1)
        game.leave(0)
        self.assertListEqual(game.winners, [])


    def test_underdogs(self):
        game = create_game(UnderdogGame, 5)
        self.assertNotIn('bonuses', game.state(0))
        game.set_underdogs([0, 1, 2, 3, 50])
        self.assertListEqual(game.state(0)['bonuses'], [0, 0, 25, 50, 100])

        # The bonuses are added when the game is over - but never to a negative score
        game.scores = [109, 100, 88, -10, 50]
        game.finish_scores()
        self.assertListEqual(game.scores, [109, 100, 110, -10, 100])
        self.assertListEqual(game.winners, [2])


    def test_underdogs_not(self):
        # There's no bonus on your own, or in a game without them
        for game in (create_game(UnderdogGame, 1), create_game(PlainGame, 1)):
            game.set_underdogs([9])
            self.assertListEqual(game.bonuses, [0])


class TestTurnGame(unittest.TestCase):

    def test_turns(self):
        game = create_game(PlainTurnGame, 3)
        self.assertNotIn('scores', game.state(0))
        self.assertListEqual(game.waiting(), [0])
        self.assertEqual(game.status(0), 'Your turn!')
        self.assertEqual(game.status(1), "P0's turn")
        self.assertEqual(game.status(None), "P0's turn")
        game.play(0, {})
        with self.assertRaises(InvalidMove):
            game.play(1, {})
        self.assertEqual(game.next_seat(2), 0)
        self.assertEqual(game.next_seat(0, -1), 2)

        # No one can move
        game.turn = None
        self.assertListEqual(game.waiting(), [])
        self.assertEqual(game.status(0), '')


    def test_left(self):
        game = create_game(PlainTurnGame, 4)
        game.leave(1)
        self.assertEqual(game.turn, 0)
        game.leave(0)
        self.assertEqual(game.turn, 2)


class TestRoundGame(unittest.TestCase):

    def test_answers(self):
        game = create_game(PlainRoundGame, 3)
        self.assertEqual(game.status(0), 'Your answer?')
        self.assertEqual(game.status(None), 'Waiting for 3…')
        game.play(1, {'answer': 'a'})
        self.assertListEqual(game.waiting(), [0, 2])
        self.assertEqual(game.status(1), 'Waiting for 2…')
        with self.assertRaises(InvalidMove):
            game.play(1, {'answer': 'b'})
        game.play(0, {'answer': 'b'})

        # The phase ends with the last answer
        self.assertEqual(game.phase, 'ask')
        game.play(2, {'answer': 'c'})
        self.assertEqual(game.phase, 'reveal')
        self.assertListEqual(game.rounds, [{0: 'b', 1: 'a', 2: 'c'}])
        self.assertEqual(game.status(0), '')
        self.assertNotIn('deadline', game.state(0))


    def test_timeout(self):
        game = create_game(PlainRoundGame, 2)
        game.play(1, {'answer': 'a'})
        game.advance(10)
        self.assertEqual(game.phase, 'reveal')
        self.assertListEqual(game.rounds, [{1: 'a'}])


    def test_left(self):
        # The last player that the game is waiting on leaves
        game = create_game(PlainRoundGame, 4)
        game.play(1, {'answer': 'a'})
        game.play(2, {'answer': 'b'})
        game.leave(2)
        game.leave(3)
        self.assertEqual(game.phase, 'ask')
        game.leave(0)
        self.assertEqual(game.phase, 'reveal')
        self.assertListEqual(game.rounds, [{1: 'a'}])

        # A player that's not asked leaves
        game.start_phase('ask', 10, [1])
        game.gone = {0, 2}
        game.leave(3)
        self.assertEqual(game.phase, 'ask')


    def test_left_only_asked(self):
        game = create_game(PlainRoundGame, 2)
        game.start_phase('ask', 10, [0])
        game.leave(0)
        self.assertEqual(game.phase, 'reveal')
        self.assertListEqual(game.rounds, [{}])


class TestMoveHelpers(unittest.TestCase):

    def test_move_int(self):
        self.assertEqual(move_int({'cell': 0}, 'cell', 3), 0)
        self.assertEqual(move_int({'cell': 2}, 'cell', 3), 2)
        for value in (None, -1, 3, 1.5, '1', [], {}):
            with self.subTest(value=value), self.assertRaises(InvalidMove) as cm_exc:
                move_int({'cell': value}, 'cell', 3)
            self.assertEqual(str(cm_exc.exception), 'Invalid "cell"')


    def test_move_choice(self):
        self.assertEqual(move_choice({'suit': 'S'}, 'suit', 'SHDC'), 'S')
        self.assertEqual(move_choice({'score': 'ones'}, 'score', ('ones', 'twos')), 'ones')
        for value in (None, 'X', 'SH', '', 1, [], ['S'], {}):
            with self.subTest(value=value), self.assertRaises(InvalidMove):
                move_choice({'suit': value}, 'suit', 'SHDC')


    def test_move_text(self):
        self.assertEqual(move_text({'fib': '  a   b '}, 'fib', 10), 'a b')
        self.assertEqual(move_text({'fib': 'abcdef'}, 'fib', 3), 'abc')
        for value in (None, '', '   ', 1, True, [], ['a'], {'a': 1}):
            with self.subTest(value=value), self.assertRaises(InvalidMove):
                move_text({'fib': value}, 'fib', 10)


    def test_text_key(self):
        self.assertEqual(text_key('The Ice-Cream  Cone!'), 'icecreamcone')
        self.assertEqual(text_key('ice cream cone'), 'icecreamcone')
        self.assertEqual(text_key("Valentine's Day"), 'valentinesday')
        self.assertEqual(text_key('an'), 'an')
        self.assertEqual(text_key('?!'), '')
