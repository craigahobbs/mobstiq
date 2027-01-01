# Licensed under the MIT License
# https://github.com/craigahobbs/mobstiq/blob/main/LICENSE

from io import StringIO
import unittest
import unittest.mock

from mobstiq.game import Game, InvalidMove, TurnGame
from mobstiq.games import GAMES
from mobstiq.games.adventure import Adventure
from mobstiq.games.bingo import Bingo
from mobstiq.games.mines import COLUMNS, ROWS, Mines
from mobstiq.games.tic_tac_toe import TicTacToe

from .bots import WATCH, Player
from .fun import FUN, WAIT_SECONDS, WEIGHTS, Simulation, game_counts, get_skills, main, measure_fun, play_night, rate_game
from .util import create_game


# A game where the first player to move wins - after the other players wait a minute
class SlowGame(Game):
    INFO = {'name': 'slow', 'minPlayers': 1}

    def move(self, seat, move):
        if self.now < 60:
            raise InvalidMove('Too soon')
        self.finish([seat])


# A game that's never over
class StuckGame(TurnGame):
    INFO = {'name': 'stuck', 'minPlayers': 1}


# A pool that runs its functions right here, so that their coverage is measured
class FakePool:

    def __enter__(self):
        return self

    def __exit__(self, *unused_args):
        pass

    @staticmethod
    def map(function, *args):
        return map(function, *args)


class TestSimulation(unittest.TestCase):

    def test_waits(self):
        def bot(player, unused_view, unused_is_turn):
            return {0: (30, {}), 1: None, 2: WATCH}[player.seat]

        with unittest.mock.patch.dict('tests.fun.Player.act.__globals__', {'BOTS': {'slow': bot}}):
            simulation = Simulation(SlowGame, [0.5] * 3, 0, [0] * 3)
            simulation.run()

        # A move that's too soon doesn't count, and a wait is only boring once it's long - and less so if there's something to watch
        self.assertListEqual(simulation.game.winners, [0])
        self.assertListEqual(simulation.moves, [1, 0, 0])
        self.assertListEqual(simulation.boring, [0, 60 - WAIT_SECONDS, 30 - WAIT_SECONDS])


    def test_stuck(self):
        with unittest.mock.patch.dict('tests.fun.Player.act.__globals__', {'BOTS': {'stuck': lambda *_: None}}):
            with self.assertRaisesRegex(AssertionError, 'stuck is stuck'):
                Simulation(StuckGame, [0.5], 0, [0]).run()
        with unittest.mock.patch.dict('tests.fun.Player.act.__globals__', {'BOTS': {'stuck': lambda *_: (60, {})}}):
            with self.assertRaisesRegex(AssertionError, 'stuck never ends'):
                Simulation(StuckGame, [0.5], 0, [0]).run()


    def test_chances(self):
        # The first player is about to win
        simulation = Simulation(TicTacToe, [1, 0], 0, [0, 0])
        simulation.game.scores = [1, 0]
        simulation.game.cells = [0, 0, None, 1, None, 1, None, None, None]
        self.assertListEqual(simulation.chances(10), [1, 0])

        # Measuring the chances doesn't play the game
        self.assertIsNone(simulation.game.winners)
        self.assertEqual(simulation.game.cells.count(None), 5)


class TestBots(unittest.TestCase):

    def test_mines_flags(self):
        # Every square that's left is flagged, but the game isn't over, so one of the flags is wrong
        game = create_game(Mines, 2)
        game.flags = {0, 1}
        game.opened = set(range(2, COLUMNS * ROWS))
        self.assertIn(Player(game, 0, 0.5, game.rand).act()[1], ({'flag': 0}, {'flag': 1}))


    def test_waiting(self):
        # The player's hero is walking, or their bingo was wrong
        game = create_game(Adventure, 1)
        game.path = [1]
        self.assertIsNone(Player(game, 0, 0.5, game.rand).act())
        game = create_game(Bingo, 2)
        game.play(0, {'bingo': True})
        self.assertIsNone(Player(game, 0, 0.5, game.rand).act())


class TestFun(unittest.TestCase):

    def test_get_skills(self):
        self.assertListEqual(get_skills(1), [0.5])
        self.assertListEqual(get_skills(3), [0.15, 0.5, 0.85])


    def test_game_counts(self):
        counts = {game_class.INFO['name']: game_counts(game_class) for game_class in GAMES}
        self.assertListEqual(counts['bingo'], [2, 5, 10])
        self.assertListEqual(counts['yacht'], [1, 5, 8])
        self.assertListEqual(counts['chess'], [2])


    def test_measure_fun(self):
        funs = measure_fun(TicTacToe, [0.9, 0.1], 1, 4)
        self.assertEqual(len(funs), 2)
        for fun in funs:
            self.assertSetEqual(set(fun), {*WEIGHTS, 'fun', 'win', 'minutes'})
            self.assertTrue(all(0 <= fun[name] <= 1 for name in WEIGHTS))
            self.assertTrue(1 <= fun['fun'] <= 100)

        # The same game is just as much fun again
        self.assertListEqual(measure_fun(TicTacToe, [0.9, 0.1], 1, 4), funs)

        # A player on their own has no one to beat, so there's no suspense
        trivia = next(game_class for game_class in GAMES if game_class.INFO['name'] == 'trivia')
        self.assertNotIn('suspense', measure_fun(trivia, [0.5], 1, 4)[0])


    def test_games(self):
        # A game that's much less fun than this is broken. The numbers are rough, since each game is only played a few times - to
        # measure how much fun a change makes a game, run "make fun".
        for game_class in GAMES:
            count = game_counts(game_class)[-2:][0]
            with self.subTest(game=game_class.INFO['name'], count=count):
                players = rate_game(game_class, count, 2, 2)
                self.assertGreater(sum(player['fun'] for player in players) / count, 42)
                self.assertGreater(min(player['fun'] for player in players), 15)


    def test_play_night(self):
        # Everyone has fun over a night of games
        night = play_night(4, 1, 6, 2)
        self.assertListEqual([len(games) for games in night], [6] * 4)
        for games in night:
            self.assertGreater(sum(game['fun'] for game in games) / len(games), FUN - 10)


    def test_main(self):
        with unittest.mock.patch('tests.fun.ProcessPoolExecutor', FakePool), \
             unittest.mock.patch('tests.fun.GAMES', [
                 game_class for game_class in GAMES if game_class.INFO['name'] in ('trivia', 'hiveMind', 'ticTacToe', 'mancala')
             ]), \
             unittest.mock.patch('sys.stdout', StringIO()) as stdout:
            main(['-n', '1', '-r', '1', '-p', '1'])
            lines = stdout.getvalue().splitlines()
            self.assertListEqual([line.split()[:2] for line in lines[1:10]], [
                ['trivia', '1'], ['trivia', '5'], ['trivia', '10'], ['hiveMind', '3'], ['hiveMind', '5'], ['hiveMind', '10'],
                ['mancala', '2'], ['ticTacToe', '2'], []
            ])
            self.assertEqual(lines[10], '1 nights of 8 games with 2 players, from beginner to expert:')
            self.assertEqual(sum(line.startswith('  Player ') for line in lines), 2 + 4 + 6 + 8)

            # Just one game, and no nights
            stdout.truncate(0)
            stdout.seek(0)
            main(['-g', 'ticTacToe', '-n', '1', '-r', '1', '-p', '0'])
            self.assertEqual(len(stdout.getvalue().splitlines()), 2)
