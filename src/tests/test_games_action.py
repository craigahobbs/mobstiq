# Licensed under the MIT License
# https://github.com/craigahobbs/mobstiq/blob/main/LICENSE

from mobstiq.games.derby import GRACE_SECONDS, HEATS, RED_STEPS, TRACK, TURBO_STEPS, Derby
from mobstiq.games.echo import FIRST_LENGTH, MAX_LENGTH, MISSES, Echo
from mobstiq.games.hot_potato import BOOM_POINTS, BOOM_SECONDS, POTATO_BOOMS, THROW_POINTS, HotPotato, count_potatoes
from mobstiq.games.quick_draw import BOUNTY, DRAW_SECONDS, LAST_MULTIPLE, POINTS, ROUNDS, QuickDraw
from mobstiq.games.snakes import (
    APPLE_POINTS, COLUMNS, CRASH_POINTS, CRASH_SECONDS, FRENZY_POINTS, FRENZY_SECONDS, GAME_SECONDS, ROWS, STEP_SECONDS, Snakes
)

from .util import GameTestCase, create_game


class TestDerby(GameTestCase):

    def start_green(self, count):
        game = create_game(Derby, count)
        self.assertEqual(game.status(0), 'On your marks…')
        self.assert_invalid(game, 0, {'foot': 0})
        game.advance(game.alarm)
        self.assertEqual(game.status(0), 'Go!')
        return game


    def test_run(self):
        game = self.start_green(2)
        self.assert_invalid(game, 0, {'foot': 2})
        game.play(0, {'foot': 0})
        self.assert_invalid(game, 0, {'foot': 0})
        game.play(0, {'foot': 1})
        self.assertListEqual(game.steps, [2, 0])

        # The player that's behind takes longer steps
        game.steps = [TRACK / 2, 0]
        game.play(1, {'foot': 0})
        self.assertEqual(game.steps[1], 2)
        self.assertListEqual(game.view(None)['steps'], [50, 2])


    def test_red(self):
        game = self.start_green(2)
        game.steps = [20, 3]
        game.advance(game.alarm)
        self.assertEqual(game.status(0), 'STOP!')

        # There's a moment to notice that the light is red
        self.assert_invalid(game, 0, {'foot': 0})
        game.advance(game.now + GRACE_SECONDS + 0.1)
        game.play(0, {'foot': 0})
        game.play(1, {'foot': 0})
        self.assertListEqual(game.steps, [20 - RED_STEPS, 0])

        # A player only goes back once
        self.assert_invalid(game, 0, {'foot': 1})


    def test_turbo(self):
        # The players are even, so no one gets a turbo
        game = self.start_green(5)
        self.assertListEqual(game.turbos, [])
        game.steps = [10, 1, 1, 1, 1]
        game.advance(game.alarm)
        game.advance(game.alarm)
        self.assertEqual(game.phase, 'green')
        self.assertEqual(len(game.turbos), 2)
        self.assertNotIn(0, game.turbos)
        turbo = game.turbos[0]
        self.assertEqual(game.status(turbo), 'TURBO!')
        self.assertTrue(game.view(turbo)['turbo'])
        self.assertFalse(game.view(0)['turbo'])
        self.assertListEqual(game.view(None)['turbos'], game.turbos)
        game.play(turbo, {'foot': 0})
        self.assertGreater(game.steps[turbo], 1 + 1 + TURBO_STEPS)


    def test_heats(self):
        game = create_game(Derby, 5)
        for heat in range(1, HEATS + 1):
            self.assertIsNone(game.winners)
            game.advance(game.alarm)
            game.steps = [TRACK - 1, 50, 40, 30, 20]
            game.play(0, {'foot': 0})
            self.assertEqual(game.status(0), f'Heat {heat} of {HEATS}')
            multiple = 2 if heat == HEATS else 1
            self.assertListEqual(game.view(None)['gains'], [5 * multiple, 3 * multiple, 2 * multiple, multiple, 0])
            self.assert_invalid(game, 0, {'foot': 1})
            game.advance(game.alarm)
        self.assertListEqual(game.scores, [20, 12, 8, 4, 0])
        self.assertListEqual(game.winners, [0])


class TestEcho(GameTestCase):

    def watch(self, game):
        """Watch the pattern"""
        lit = []
        self.assertEqual(game.status(game.alive[0]), 'Watch…')
        while game.phase == 'watch':
            if game.view(None)['lit'] is not None:
                lit.append(game.view(None)['lit'])
            game.advance(game.alarm)
        self.assertListEqual(lit, game.pattern)


    def repeat(self, game, seat, is_right=True):
        """Repeat the pattern"""
        for pad in game.pattern if is_right else [(game.pattern[0] + 1) % 4]:
            game.play(seat, {'pad': pad})


    def test_round(self):
        game = create_game(Echo, 3)
        self.assertEqual(game.view(None)['length'], FIRST_LENGTH)
        self.assert_invalid(game, 0, {'pad': 0})
        self.watch(game)
        self.assertEqual(game.status(0), 'Your turn!')
        self.assert_invalid(game, 0, {'pad': 4})
        game.play(0, {'pad': game.pattern[0]})
        self.assertEqual(game.view(0)['taps'], 1)
        self.assertDictEqual(game.view(None)['taps'][0], {'seat': 0, 'taps': 1, 'right': None})
        for pad in game.pattern[1:]:
            game.play(0, {'pad': pad})
        self.assertEqual(game.status(0), 'You got it!')
        self.assert_invalid(game, 0, {'pad': 0})
        self.repeat(game, 1, False)
        self.assertEqual(game.status(1), 'Oops!')
        self.assertFalse(game.view(None)['taps'][1]['right'])

        # The last player runs out of time
        game.advance(game.alarm)
        self.assertEqual(game.phase, 'result')
        self.assertListEqual(game.scores, [1, 0, 0])
        self.assertFalse(game.view(0)['missed'])
        self.assertTrue(game.view(1)['missed'])
        self.assertEqual(game.status(0), 'Get ready…')

        # The next pattern has another pad
        pattern = game.pattern[:]
        game.advance(game.alarm)
        self.assertListEqual(game.pattern[:-1], pattern)


    def test_out(self):
        game = create_game(Echo, 3)
        game.misses = [0, 1, 1]
        self.watch(game)
        self.repeat(game, 0)
        self.repeat(game, 1, False)
        self.repeat(game, 2)
        self.assertEqual(game.status(1), "You're out!")
        game.advance(game.alarm)
        self.assertListEqual([taps['seat'] for taps in game.view(None)['taps']], [0, 2])
        self.watch(game)
        self.assert_invalid(game, 1, {'pad': 0})
        self.repeat(game, 0)
        self.repeat(game, 2, False)
        self.assertListEqual(game.winners, [0])


    def test_everyone_out(self):
        # If everyone's out, no one is
        game = create_game(Echo, 2)
        game.misses = [1, 1]
        self.watch(game)
        self.repeat(game, 0, False)
        self.repeat(game, 1, False)
        self.assertIsNone(game.winners)
        self.assertListEqual(game.alive, [0, 1])
        self.assertEqual(game.events[-1]['say'], 'Everyone missed it! Try another.')


    def test_solo(self):
        game = create_game(Echo, 1)
        self.watch(game)
        self.repeat(game, 0)
        self.assertFalse(game.view(0)['missed'])
        game.advance(game.alarm)
        self.watch(game)
        self.repeat(game, 0, False)
        self.assertListEqual(game.winners, [0])
        self.assertEqual(game.summary, 'You remembered 3!')


    def test_longest(self):
        game = create_game(Echo, 2)
        game.pattern = [0] * MAX_LENGTH
        self.watch(game)
        self.repeat(game, 0)
        self.repeat(game, 1)
        self.assertListEqual(game.winners, [0, 1])

        # It's too long for both of them
        game = create_game(Echo, 2)
        game.pattern = [0] * MAX_LENGTH
        game.misses = [MISSES - 1] * 2
        self.watch(game)
        game.play(0, {'pad': 1})
        game.play(1, {'pad': 1})
        self.assertListEqual(game.winners, [0, 1])
        self.assertEqual(game.summary, 'No pattern is longer than 25!')


    def test_left(self):
        game = create_game(Echo, 4)
        self.watch(game)
        game.leave(0)
        self.assertListEqual([taps['seat'] for taps in game.view(None)['taps']], [1, 2, 3])
        self.repeat(game, 1)
        self.repeat(game, 2)

        # The last player that the others are waiting on leaves
        game.leave(3)
        self.assertEqual(game.phase, 'result')

        # A player that's out leaves, and then one that isn't
        game = create_game(Echo, 4)
        game.alive = [0, 1]
        game.leave(3)
        self.assertIsNone(game.winners)
        game.leave(0)
        self.assertListEqual(game.winners, [1])


class TestHotPotato(GameTestCase):

    def find(self, game, seat):
        view = game.view(seat)
        game.play(seat, {'choice': view['choices'].index(view['find'])})


    def test_throw(self):
        game = create_game(HotPotato, 3)
        self.assertEqual(game.status(0), 'Look innocent…')
        self.assertEqual(game.status(None), 'It\'s ticking…')
        self.assert_invalid(game, 0, {'choice': 0})
        game.advance(game.alarm)
        holder = game.view(None)['potatoes'][0]['holder']
        others = [seat for seat in range(3) if seat != holder]
        self.assertListEqual(game.waiting(), [holder])
        self.assertEqual(game.status(holder), 'Find the match!')
        self.assertNotIn('choices', game.view(others[0]))

        # Pick the wrong picture - there's a new puzzle
        view = game.view(holder)
        self.assertEqual(len(set(view['choices'])), 9)
        self.assert_invalid(game, holder, {'choice': 9})
        game.play(holder, {'choice': (view['choices'].index(view['find']) + 1) % 9})
        self.assertNotEqual(game.view(holder)['choices'], view['choices'])

        # Pick the right one, and throw it
        self.find(game, holder)
        self.assertEqual(game.status(holder), 'Throw it!')
        self.assertListEqual(game.view(holder)['targets'], others)
        self.assert_invalid(game, holder, {'throw': holder})
        self.assert_invalid(game, holder, {'throw': 3})
        alarm = game.alarm
        game.play(holder, {'throw': others[1]})
        self.assertEqual(game.scores[holder], THROW_POINTS)
        self.assertEqual(game.view(None)['potatoes'][0]['holder'], others[1])
        self.assertListEqual(game.waiting(), [others[1]])

        # The fuse still burns
        self.assertEqual(game.alarm, alarm)
        game.advance(alarm)
        self.assertEqual(game.scores[others[1]], BOOM_POINTS)
        self.assertDictEqual(game.view(None), {'potatoes': [{'holder': None, 'boom': others[1]}], 'booms': POTATO_BOOMS - 1})
        self.assertListEqual(game.waiting(), [])
        game.advance(alarm + BOOM_SECONDS)
        self.assertIsNone(game.view(None)['potatoes'][0]['boom'])
        self.assertEqual(len(game.waiting()), 1)


    def test_over(self):
        for count, potatoes in ((2, 1), (4, 1), (5, 2), (12, 3)):
            self.assertEqual(count_potatoes(count), potatoes)
            game = create_game(HotPotato, count)
            while game.winners is None:
                self.assertGreaterEqual(game.view(None)['booms'], 0)
                game.advance(game.alarm)
            self.assertLessEqual(sum(game.scores), POTATO_BOOMS * potatoes * BOOM_POINTS)
            self.assertEqual(max(game.scores), game.scores[game.winners[0]])


    def test_left(self):
        # Someone else gets the potato of a player that leaves
        game = create_game(HotPotato, 4)
        game.advance(game.alarm)
        holder = game.waiting()[0]
        alarm = game.alarm
        game.leave(holder)
        self.assertEqual(len(game.waiting()), 1)
        self.assertNotEqual(game.waiting(), [holder])
        self.assertEqual(game.alarm, alarm)

        # A player that leaves has no potato
        game.leave(next(seat for seat in game.seats() if seat not in game.waiting()))
        self.assertEqual(len(game.waiting()), 1)


    def test_left_potatoes(self):
        # There are too many potatoes for the players that are left, so one is gone - the leaving player's, if they have one
        for is_holder in (True, False):
            game = create_game(HotPotato, 5)
            game.advance(6)
            self.assertEqual(len(game.waiting()), 2)
            first, last = (potato['holder'] for potato in game.potatoes)
            leaver = first if is_holder else next(seat for seat in range(5) if seat not in game.waiting())
            game.leave(leaver)
            self.assertEqual(len(game.potatoes), 1)
            self.assertListEqual(game.waiting(), [last if is_holder else first])
            self.assertEqual(game.alarm, game.potatoes[0]['time'])


class TestQuickDraw(GameTestCase):

    def start_round(self, count, decoys=()):
        game = create_game(QuickDraw, count)
        game.decoys = list(decoys)
        return game


    def draw(self, game):
        """Wait for the draw"""
        while game.phase == 'steady':
            game.advance(game.alarm)


    def test_round(self):
        game = self.start_round(4, ['DUCK!'])
        self.assertEqual(game.status(0), 'Steady…')
        game.advance(game.alarm)
        self.assertEqual(game.view(0)['word'], 'DUCK!')
        game.play(3, {})
        self.assertEqual(game.status(3), 'Too early!')
        self.assertEqual(game.events[-1]['say'], 'Too early, P3!')
        self.assert_invalid(game, 3, {})
        game.advance(game.alarm)
        self.assertIsNone(game.view(0)['word'])
        game.advance(game.alarm)
        self.assertEqual(game.view(0)['word'], 'DRAW!')
        self.assertEqual(game.status(0), 'DRAW!')
        self.assertTrue(game.view(3)['tapped'])

        # The phone's time is used, unless it can't be right
        start = game.now
        game.advance(start + 0.3)
        game.play(1, {'ms': 250})
        self.assertEqual(game.status(1), 'Nice shot!')
        game.play(0, {'ms': 900})
        game.advance(start + 0.4)
        game.play(2, {'ms': 'fast'})
        self.assertEqual(game.phase, 'reveal')
        self.assertDictEqual(game.view(None), {
            'phase': 'reveal', 'round': 1, 'rounds': ROUNDS, 'multiple': 1, 'word': 'DRAW!', 'wanted': None, 'times': [
                {'seat': 1, 'ms': 250, 'gain': POINTS},
                {'seat': 0, 'ms': 300, 'gain': POINTS - 1},
                {'seat': 2, 'ms': 400, 'gain': POINTS - 2},
                {'seat': 3, 'ms': None, 'gain': 0}
            ]
        })
        self.assertEqual(game.view(0)['ms'], 300)
        self.assertEqual(game.view(0)['gain'], POINTS - 1)
        self.assertEqual(game.status(0), 'Nice shot!')
        self.assertEqual(game.status(None), 'Who was fastest?')
        self.assert_invalid(game, 0, {})


    def test_early(self):
        # Everyone taps too early
        game = self.start_round(2)
        game.play(0, {})
        game.play(1, {})
        self.assertEqual(game.phase, 'reveal')
        self.assertEqual(game.events[-1]['say'], 'Nobody? Really?')
        self.assertListEqual(game.scores, [0, 0])

        # The last player that hasn't tapped leaves
        game = self.start_round(3)
        game.play(0, {})
        self.assertIn('out until the next round', game.state(0)['prompt'])
        self.assertIn('Tap your phone', game.state(1)['prompt'])
        game.play(1, {})
        game.leave(2)
        self.assertEqual(game.phase, 'reveal')


    def test_wanted(self):
        # The players that draw faster than the wanted player get a bounty
        game = self.start_round(3)
        self.draw(game)
        for seat, ms in ((2, 100), (0, 200), (1, 300)):
            game.advance(game.now + 0.1)
            game.play(seat, {'ms': ms})
        self.assertListEqual(game.scores, [4, 3, 5])
        game.advance(game.alarm)
        self.assertEqual(game.view(None)['wanted'], 2)
        self.draw(game)
        for seat in (0, 2, 1):
            game.advance(game.now + 0.1)
            game.play(seat, {})
        self.assertListEqual(game.scores, [4 + POINTS + BOUNTY, 3 + POINTS - 2, 5 + POINTS - 1])
        game.advance(game.alarm)
        self.assertEqual(game.view(None)['wanted'], 0)

        # The wanted player doesn't draw at all
        self.draw(game)
        game.play(1, {})
        game.advance(game.now + DRAW_SECONDS)
        self.assertEqual(game.gains[1], POINTS + BOUNTY)

        # A player that left isn't wanted
        game.scores = [100, 10, 5]
        game.leave(0)
        game.advance(game.alarm)
        self.assertEqual(game.wanted, 1)


    def test_over(self):
        game = self.start_round(2)
        for number in range(ROUNDS):
            self.assertIsNone(game.winners)
            self.draw(game)
            if number == ROUNDS - 1:
                game.play(1, {})
            game.advance(game.alarm)
            game.advance(game.alarm)
        self.assertListEqual(game.scores, [0, LAST_MULTIPLE * POINTS])
        self.assertListEqual(game.winners, [1])


class TestSnakes(GameTestCase):

    def create_snakes(self, *snakes, apples=(), directions=None):
        game = create_game(Snakes, len(snakes))
        game.snakes = [[list(cell) for cell in snake] for snake in snakes]
        game.directions = directions or [1] * len(snakes)

        # Enough apples that no more are added
        spare = [[column, 0] for column in range(2 * (2 + len(snakes)))]
        game.apples = [list(apple) for apple in apples] + spare
        return game


    def step(self, game, count=1):
        for _ in range(count):
            game.advance(game.alarm)


    def test_start(self):
        game = create_game(Snakes, 8)
        self.assertEqual(len(game.view(None)['apples']), 10)
        self.assertEqual(len({(column, row) for snake in game.snakes for column, row in snake}), 3 * sum(map(bool, game.snakes)))
        self.assertEqual(game.state(0)['deadline'], 1000 * GAME_SECONDS)
        self.assertEqual(game.state(0)['duration'], 1000 * GAME_SECONDS)


    def test_steer(self):
        game = self.create_snakes([(10, 10), (9, 10), (8, 10)])
        self.step(game)
        self.assertListEqual(game.view(None)['snakes'][0], [[11, 10], [10, 10], [9, 10]])

        # A snake can't turn around
        self.assert_invalid(game, 0, {'turn': 3})
        self.assert_invalid(game, 0, {'turn': 1})
        self.assert_invalid(game, 0, {'turn': 4})
        game.play(0, {'turn': 2})
        self.step(game)
        self.assertListEqual(game.snakes[0], [[11, 11], [11, 10], [10, 10]])


    def test_apple(self):
        game = self.create_snakes([(10, 10), (9, 10)], apples=[(11, 10)])
        self.step(game)
        self.assertListEqual(game.snakes[0], [[11, 10], [10, 10], [9, 10]])
        self.assertListEqual(game.scores, [APPLE_POINTS])
        self.assertNotIn([11, 10], game.apples)

        # Apples are worth more at the end
        game.now = game.alarm = GAME_SECONDS - FRENZY_SECONDS
        game.apples.append([12, 10])
        self.step(game)
        self.assertTrue(game.view(None)['frenzy'])
        self.assertEqual(game.status(None), 'Feeding frenzy!')
        self.assertListEqual(game.scores, [APPLE_POINTS + FRENZY_POINTS])


    def test_crash_wall(self):
        game = self.create_snakes([(COLUMNS - 1, 10), (COLUMNS - 2, 10), (COLUMNS - 3, 10)])
        game.scores = [5]
        self.step(game)
        self.assertListEqual(game.scores, [3])
        self.assertFalse(game.view(0)['alive'])
        self.assertEqual(game.status(0), 'You crashed!')
        self.assertEqual(game.status(None), 'Eat the apples!')
        self.assertIn([COLUMNS - 1, 10], game.apples)
        self.assert_invalid(game, 0, {'turn': 0})

        # The snake is back a moment later
        self.step(game, int(CRASH_SECONDS / STEP_SECONDS))
        self.assertFalse(game.view(0)['alive'])
        self.step(game)
        self.assertTrue(game.view(0)['alive'])
        self.assertEqual(len(game.snakes[0]), 3)


    def test_crash_self(self):
        game = self.create_snakes([(10, 10), (10, 11), (11, 11), (11, 10), (11, 9), (11, 8)])
        self.step(game)
        self.assertFalse(game.view(0)['alive'])


    def test_crash_snake(self):
        # The first snake crashes into the second
        game = self.create_snakes([(10, 10), (9, 10)], [(11, 12), (11, 11), (11, 10), (11, 9)], directions=[1, 2])
        self.step(game)
        self.assertListEqual([bool(snake) for snake in game.snakes], [False, True])
        self.assertListEqual(game.scores, [0, CRASH_POINTS])

        # Head to head - no one gets the points
        game = self.create_snakes([(10, 10), (9, 10)], [(12, 10), (13, 10)], directions=[1, 3])
        self.step(game)
        self.assertListEqual([bool(snake) for snake in game.snakes], [False, False])
        self.assertListEqual(game.scores, [0, 0])


    def test_no_room(self):
        # There's no room for the snake to come back, yet
        game = self.create_snakes([], [(column, row) for row in range(1, ROWS) for column in range(COLUMNS)])
        self.assertListEqual(game.snakes[0], [])
        game.add_snake(0)
        self.assertListEqual(game.snakes[0], [])


    def test_over(self):
        game = create_game(Snakes, 2)
        game.scores = [1, 0]
        game.snakes = [[], []]
        game.returns = [2 * GAME_SECONDS] * 2
        game.advance(GAME_SECONDS + 1)
        self.assertListEqual(game.winners, [0])


    def test_left(self):
        game = create_game(Snakes, 3)
        game.leave(0)
        self.assertListEqual(game.snakes[0], [])
        self.step(game, 100)
        self.assertListEqual(game.snakes[0], [])
