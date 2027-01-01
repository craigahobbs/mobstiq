# Licensed under the MIT License
# https://github.com/craigahobbs/mobstiq/blob/main/LICENSE

import unittest.mock

from mobstiq.games.backgammon import BAR, OFF, Backgammon, legal_moves as backgammon_moves
from mobstiq.games.battleship import Battleship
from mobstiq.games.checkers import QUIET_MOVES, Checkers, legal_moves
from mobstiq.games.chess import Chess
from mobstiq.games.four_in_a_row import FourInARow
from mobstiq.games.mancala import Mancala
from mobstiq.games.reversi import Reversi
from mobstiq.games.tic_tac_toe import SHOW_SECONDS, TicTacToe

from .util import GameTestCase, create_game


class TestTicTacToe(GameTestCase):

    def play_cells(self, game, *cells):
        for cell in cells:
            game.play(game.turn, {'cell': cell})


    def test_match(self):
        game = create_game(TicTacToe, 2)
        self.play_cells(game, 0, 3)
        self.assert_invalid(game, 0, {'cell': 3})
        self.assert_invalid(game, 1, {'cell': 4})
        self.play_cells(game, 1, 4, 2)
        self.assertListEqual(game.scores, [1, 0])
        self.assertSequenceEqual(game.view(None)['line'], (0, 1, 2))

        # The end of the game is shown for a moment, and then the player that lost goes first
        self.assertListEqual(game.waiting(), [])
        self.assert_invalid(game, 1, {'cell': 8})
        game.advance(SHOW_SECONDS)
        self.assertListEqual(game.waiting(), [1])
        self.assertDictEqual(game.view(1), {'cells': [None] * 9, 'line': []})

        # The first to win two games wins
        self.play_cells(game, 8, 0, 7, 1, 5, 2)
        self.assertListEqual(game.winners, [0])
        self.assertListEqual(game.scores, [2, 0])


    def test_draws(self):
        game = create_game(TicTacToe, 2)
        for number in range(5):
            self.assertIsNone(game.winners)
            self.assertEqual(game.turn, number % 2)
            self.play_cells(game, 0, 1, 2, 4, 3, 5, 7, 6, 8)
            game.advance(game.now + SHOW_SECONDS)
        self.assertListEqual(game.winners, [0, 1])


class TestFourInARow(GameTestCase):

    def play_columns(self, *columns):
        game = create_game(FourInARow, 2)
        for column in columns:
            game.play(game.turn, {'column': column})
        return game


    def test_down(self):
        game = self.play_columns(3, 4, 3, 4, 3, 4)
        self.assertIsNone(game.winners)
        self.assertEqual(game.view(None)['last'], 25)
        game.play(0, {'column': 3})
        self.assertListEqual(game.winners, [0])
        self.assertListEqual(sorted(game.view(None)['line']), [17, 24, 31, 38])


    def test_across(self):
        game = self.play_columns(0, 0, 1, 1, 3, 3, 2)
        self.assertListEqual(game.winners, [0])
        self.assertListEqual(sorted(game.line), [35, 36, 37, 38])


    def test_diagonal(self):
        game = self.play_columns(0, 1, 1, 2, 2, 3, 2, 3, 3, 6, 3)
        self.assertListEqual(game.winners, [0])
        self.assertListEqual(sorted(game.line), [17, 23, 29, 35])


    def test_full(self):
        game = self.play_columns(0, 0, 0, 0, 0, 0)
        self.assert_invalid(game, 0, {'column': 0})

        # Fill the board with no four in a row
        columns = [1, 1, 1, 1, 1, 1, 3, 2, 2, 2, 2, 2, 2, 3, 3, 3, 3, 3, 4, 4, 4, 4, 4, 4, 6, 5, 5, 5, 5, 5, 5, 6, 6, 6, 6, 6]
        for column in columns:
            self.assertIsNone(game.winners)
            game.play(game.turn, {'column': column})
        self.assertListEqual(game.winners, [0, 1])


class TestReversi(GameTestCase):

    def test_flip(self):
        game = create_game(Reversi, 2)
        self.assertListEqual(game.view(0)['moves'], [19, 26, 37, 44])
        self.assertListEqual(game.view(None)['moves'], [19, 26, 37, 44])
        self.assertListEqual(game.view(1)['moves'], [])
        self.assert_invalid(game, 0, {'cell': 27})
        self.assert_invalid(game, 0, {'cell': 0})
        game.play(0, {'cell': 19})
        self.assertListEqual(game.scores, [4, 1])
        self.assertListEqual(game.view(0)['flipped'], [27])
        self.assertEqual(game.turn, 1)


    def test_skip(self):
        # The other player can't move, but this one still can
        game = create_game(Reversi, 2)
        game.cells = [None] * 64
        game.cells[5:8] = [None, 1, 0]
        game.cells[13:16] = [None, 1, 0]
        game.play(0, {'cell': 5})
        self.assertEqual(game.turn, 0)
        self.assertEqual(game.events[-1]['say'], "P1 can't move. P0 goes again!")

        # No one can move
        game.play(0, {'cell': 13})
        self.assertListEqual(game.winners, [0])
        self.assertListEqual(game.scores, [6, 0])
        self.assertListEqual(game.view(0)['moves'], [])


class TestMancala(GameTestCase):

    def test_store(self):
        # The last stone lands in the player's store
        game = create_game(Mancala, 2)
        game.play(0, {'pit': 2})
        self.assertDictEqual(game.view(0), {'pits': [4, 4, 0, 5, 5, 5, 1, 4, 4, 4, 4, 4, 4, 0], 'last': 2})
        self.assertEqual(game.turn, 0)
        self.assert_invalid(game, 0, {'pit': 2})
        self.assert_invalid(game, 0, {'pit': 6})


    def test_capture(self):
        game = create_game(Mancala, 2)
        game.play(0, {'pit': 5})
        game.play(1, {'pit': 0})
        self.assertListEqual(game.pits, [4, 4, 4, 4, 4, 0, 1, 0, 6, 6, 5, 5, 5, 0])

        # The last stone lands in the player's empty pit, but there's nothing across from it
        game.play(0, {'pit': 1})
        self.assertListEqual(game.pits, [4, 0, 5, 5, 5, 1, 1, 0, 6, 6, 5, 5, 5, 0])

        # The stones across from it are captured
        game.pits = [1, 0, 0, 0, 0, 1, 10, 0, 0, 0, 0, 7, 0, 29]
        game.turn = 0
        game.play(0, {'pit': 0})
        self.assertListEqual(game.scores, [18 + 1, 29])
        self.assertListEqual(game.winners, [1])

        # The second player's stones skip the first player's store
        game = create_game(Mancala, 2)
        game.pits = [0, 0, 0, 0, 3, 1, 9, 0, 0, 0, 0, 1, 9, 25]
        game.turn = 1
        game.play(1, {'pit': 5})
        self.assertListEqual(game.pits, [1, 1, 1, 1, 0, 2, 9, 1, 0, 0, 0, 1, 0, 31])


    def test_over(self):
        # The stones that are left belong to the player whose side they're on
        game = create_game(Mancala, 2)
        game.pits = [0, 0, 0, 0, 0, 1, 20, 2, 0, 0, 0, 0, 2, 23]
        game.play(0, {'pit': 5})
        self.assertListEqual(game.pits, [0, 0, 0, 0, 0, 0, 21, 0, 0, 0, 0, 0, 0, 27])
        self.assertListEqual(game.winners, [1])


class TestCheckers(GameTestCase):

    def create_board(self, pieces, turn=0):
        game = create_game(Checkers, 2)
        game.cells = [None] * 64
        for cell, piece in pieces.items():
            game.cells[cell] = piece
        game.turn = turn
        game.moves = legal_moves(game.cells, turn, None)
        return game


    def test_step(self):
        game = create_game(Checkers, 2)
        self.assertEqual(game.cells.count(0), 12)
        self.assertEqual(game.cells.count(1), 12)
        self.assertDictEqual(game.view(0)['moves'], {'40': [33], '42': [33, 35], '44': [35, 37], '46': [37, 39]})
        self.assertDictEqual(game.view(1)['moves'], {})
        self.assert_invalid(game, 0, {'from': 40, 'to': 32})
        self.assert_invalid(game, 0, {'from': 17, 'to': 24})
        game.play(0, {'from': 40, 'to': 33})
        self.assertEqual(game.turn, 1)
        self.assertListEqual(game.view(1)['last'], [40, 33])


    def test_jump(self):
        # If a piece can jump, it must - and keep jumping
        game = self.create_board({49: 0, 63: 0, 42: 1, 28: 1, 1: 1})
        self.assertDictEqual(game.moves, {49: [35]})
        game.play(0, {'from': 49, 'to': 35})
        self.assertEqual(game.turn, 0)
        self.assertEqual(game.view(0)['jumper'], 35)
        self.assertDictEqual(game.moves, {35: [21]})
        game.play(0, {'from': 35, 'to': 21})
        self.assertEqual(game.turn, 1)
        self.assertIsNone(game.cells[42])
        self.assertIsNone(game.cells[28])


    def test_king(self):
        # A piece that's just been kinged doesn't keep jumping
        game = self.create_board({19: 0, 10: 1, 12: 1, 62: 1})
        game.play(0, {'from': 19, 'to': 1})
        self.assertEqual(game.cells[1], 2)
        self.assertEqual(game.turn, 1)

        # A king moves backward, too
        game = self.create_board({28: 2, 1: 1})
        self.assertDictEqual(game.moves, {28: [19, 21, 35, 37]})

        # The other player's kings are at the bottom
        game = self.create_board({49: 1, 1: 0}, 1)
        game.play(1, {'from': 49, 'to': 56})
        self.assertEqual(game.cells[56], 3)


    def test_win(self):
        # The other player has no pieces left
        game = self.create_board({35: 0, 26: 1})
        game.play(0, {'from': 35, 'to': 17})
        self.assertListEqual(game.winners, [0])

        # The other player can't move
        game = self.create_board({24: 1, 33: 0, 42: 0, 63: 0})
        game.play(0, {'from': 63, 'to': 54})
        self.assertListEqual(game.winners, [0])


    def test_draw(self):
        game = self.create_board({0: 2, 63: 3})
        for number in range(QUIET_MOVES):
            self.assertIsNone(game.winners)
            source, target = ((0, 9), (63, 54), (9, 0), (54, 63))[number % 4]
            game.play(number % 2, {'from': source, 'to': target})
        self.assertListEqual(game.winners, [0, 1])
        self.assertEqual(game.summary, 'No captures in a long time')


class TestBackgammon(GameTestCase):

    # Helper function to create a player's checkers - the number on each point
    def place(self, points):
        return [points.get(point, 0) for point in range(BAR + 1)]


    # Helper function to create a game with both players' checkers, where the first player rolled the dice
    def create_rolled(self, own, other, dice):
        game = create_game(Backgammon, 2)
        game.checkers = [self.place(own), self.place(other)]
        game.roller = 0
        game.dice, game.left_dice = dice, list(dice)
        game.find_moves()
        return game


    def test_roll(self):
        for seed in range(20):
            game = create_game(Backgammon, 2, seed)
            self.assertEqual(game.view(None)['rolling'], True)
            self.assert_invalid(game, 0, {'from': 24, 'to': 23})
            self.assert_invalid(game, 1, {'roll': True})
            game.play(0, {'roll': True})

            # The first roll isn't a double
            view = game.view(0)
            self.assertNotEqual(*(die for die, _ in view['dice']))
            self.assertEqual(view['rolling'], False)
            self.assertIn(24, map(int, view['moves']))
            self.assertDictEqual(game.view(1)['moves'], {})
            self.assertListEqual(view['pips'], [167, 167])
            self.assert_invalid(game, 0, {'roll': True})


    def test_double(self):
        game = create_game(Backgammon, 2)
        game.roller = 1
        with unittest.mock.patch.object(game.rand, 'randint', return_value=3):
            game.play(0, {'roll': True})
        self.assertListEqual(game.dice, [3] * 4)
        self.assertEqual(game.events[-1]['say'], 'Double threes!')
        for source, target in ((24, 21), (24, 21), (13, 10)):
            game.play(0, {'from': source, 'to': target})
        view = game.view(0)
        self.assertListEqual(view['dice'], [[3, False], [3, True], [3, True], [3, True]])
        self.assertListEqual(view['last'], [21, 21, 10])
        game.play(0, {'from': 13, 'to': 10})
        self.assertListEqual(game.waiting(), [1])
        self.assertEqual(game.view(1)['rolling'], True)
        self.assertEqual(game.view(1)['roller'], 0)


    def test_hit(self):
        # The point is the other player's 25 - 20 = 5
        game = self.create_rolled({24: 2, 6: 13}, {5: 1, 19: 2, 3: 12}, [4, 2])
        self.assert_invalid(game, 0, {'from': 24, 'to': 21})
        game.play(0, {'from': 24, 'to': 20})
        self.assertEqual(game.checkers[1][BAR], 1)
        self.assertEqual(game.checkers[1][5], 0)
        self.assertEqual(game.events[-1]['sound'], 'hit')
        game.play(0, {'from': 20, 'to': 18})

        # The checker on the bar has to come in first
        with unittest.mock.patch.object(game.rand, 'randint', side_effect=[1, 2]):
            game.play(1, {'roll': True})
        self.assertDictEqual(game.view(1)['moves'], {'25': [24, 23]})


    def test_stuck(self):
        # All of the other player's home points are blocked
        game = self.create_rolled({BAR: 1, 6: 14}, {point: 2 for point in range(1, 7)} | {13: 3}, [3, 5])
        self.assertDictEqual(game.moves, {})
        self.assertEqual(game.events[-1]['say'], "P0 can't move!")
        self.assertListEqual(game.waiting(), [1])


    def test_most_dice(self):
        # If only one of the dice can be used, it's the higher
        own = self.place({24: 1, 0: 14})
        self.assertDictEqual(backgammon_moves(own, self.place({12: 2, 0: 13}), [6, 5]), {24: {18: 6}})

        # Both have to be used, if they can be
        other = self.place({12: 2, 7: 2, 0: 11})
        self.assertDictEqual(backgammon_moves(own, other, [6, 5]), {24: {19: 5}})

        # A double - each checker can only move once
        self.assertDictEqual(
            backgammon_moves(self.place({13: 1, 12: 1, 11: 1, 0: 12}), self.place({18: 2, 19: 2, 20: 2, 0: 9}), [3] * 4),
            {13: {10: 3}, 12: {9: 3}, 11: {8: 3}}
        )


    def test_off(self):
        # They aren't all home
        self.assertDictEqual(backgammon_moves(self.place({7: 1, 6: 14}), self.place({1: 15}), [6, 6]), {7: {1: 6}})

        # A die that's too high moves the farthest one off
        game = self.create_rolled({4: 1, 2: 1, OFF: 13}, {3: 1, OFF: 14}, [6, 5])
        self.assertDictEqual(game.moves, {4: {OFF: 5}})
        game.play(0, {'from': 4, 'to': OFF})
        self.assertEqual(game.events[-1]['sound'], 'coin')
        game.play(0, {'from': 2, 'to': OFF})
        self.assertListEqual(game.winners, [0])
        self.assertEqual(game.summary, 'P1 had 1 checker left')


    def test_summary(self):
        for other, summary in (
                ({3: 2, OFF: 13}, 'P1 had 2 checkers left'),
                ({3: 15}, "It's a gammon! P1 didn't get a single checker off."),
                ({3: 14, 20: 1}, "It's a backgammon! P1 didn't get away in time."),
                ({3: 14, BAR: 1}, "It's a backgammon! P1 didn't get away in time.")
        ):
            with self.subTest(summary=summary):
                game = self.create_rolled({1: 1, OFF: 14}, other, [2, 1])
                game.play(0, {'from': 1, 'to': OFF})
                self.assertEqual(game.summary, summary)


class TestBattleship(GameTestCase):

    def test_place(self):
        game = create_game(Battleship, 2)
        self.assertListEqual(game.waiting(), [0, 1])
        self.assertEqual(game.status(None), 'Hide your fleets!')
        self.assertEqual(game.status(0), 'Hide your fleet!')
        for fleet in game.fleets:
            self.assertListEqual([len(ship) for ship in fleet], [5, 4, 3, 3, 2])
            self.assertEqual(len({cell for ship in fleet for cell in ship}), 17)

        # Only the player's own fleet is shown
        self.assertListEqual([ocean['ships'] for ocean in game.view(0)['oceans']], [game.fleets[0], []])
        self.assertListEqual([ocean['ships'] for ocean in game.view(None)['oceans']], [[], []])

        # Shuffle the fleet until it's ready
        fleet = game.fleets[0]
        game.play(0, {'shuffle': True})
        self.assertNotEqual(game.fleets[0], fleet)
        game.play(0, {'ready': True})
        self.assert_invalid(game, 0, {'shuffle': True})
        self.assertTrue(game.view(0)['ready'])
        self.assertEqual(game.status(0), "P1's turn")
        game.play(1, {'ready': True})
        self.assertFalse(game.view(0)['placing'])
        self.assertListEqual(game.waiting(), [0])


    def test_shots(self):
        game = create_game(Battleship, 2)
        game.fleets = [[[0, 1]] * 5, [[0, 1, 2, 3, 4], [10, 11, 12, 13], [20, 21, 22], [30, 31, 32], [40, 41]]]
        game.play(0, {'ready': True})
        game.play(1, {'ready': True})

        # A miss, then a hit
        game.play(0, {'cell': 99})
        game.play(1, {'cell': 0})
        self.assertEqual(game.turn, 1)
        self.assert_invalid(game, 1, {'cell': 0})
        game.play(1, {'cell': 50})
        self.assertListEqual(game.view(0)['last'], [0, 50])

        # Sink a ship - everyone can see it
        game.play(0, {'cell': 40})
        game.play(0, {'cell': 41})
        self.assertEqual(game.events[-1]['say'], 'P0 sank a ship!')
        self.assertDictEqual(game.view(None)['oceans'][1], {'hits': [40, 41], 'misses': [99], 'ships': [[40, 41]]})

        # Sink the rest
        for cell in (0, 1, 2, 3, 4, 10, 11, 12, 13, 20, 21, 22, 30, 31, 32):
            self.assertIsNone(game.winners)
            game.play(0, {'cell': cell})
        self.assertListEqual(game.winners, [0])

        # The fleets are shown once the game is over
        self.assertListEqual(game.view(1)['oceans'][0]['ships'], game.fleets[0])
        self.assertListEqual(game.view(None)['oceans'][0]['ships'], game.fleets[0])


def chess_cell(name):
    return (8 - int(name[1])) * 8 + 'abcdefgh'.index(name[0])


class TestChess(GameTestCase):

    def play_moves(self, game, *moves):
        for move in moves:
            source, target, *promote = move.split()
            game.play(game.turn, {
                'from': chess_cell(source), 'to': chess_cell(target), **({'promote': promote[0]} if promote else {})
            })


    def create_board(self, pieces, turn=0, castling=''):
        game = create_game(Chess, 2)
        game.board = ['.'] * 64
        for name, piece in pieces.items():
            game.board[chess_cell(name)] = piece
        game.turn = turn
        game.castling = castling
        game.moves = game.legal_moves()
        return game


    def targets(self, game, name):
        return {
            'abcdefgh'[target % 8] + str(8 - target // 8) for target in game.view(game.turn)['moves'].get(str(chess_cell(name)), ())
        }


    def test_mate(self):
        game = create_game(Chess, 2)
        self.assertSetEqual(self.targets(game, 'e2'), {'e3', 'e4'})
        self.assertSetEqual(self.targets(game, 'g1'), {'f3', 'h3'})
        self.assertDictEqual(game.view(1)['moves'], {})
        self.assert_invalid(game, 0, {'from': chess_cell('e2'), 'to': chess_cell('e5')})
        self.assert_invalid(game, 0, {'from': chess_cell('e7'), 'to': chess_cell('e5')})
        self.assert_invalid(game, 0, {'from': chess_cell('e2'), 'to': chess_cell('e4'), 'promote': 'k'})
        self.play_moves(game, 'f2 f3', 'e7 e5', 'g2 g4', 'd8 h4')
        self.assertListEqual(game.winners, [1])
        self.assertEqual(game.summary, 'Checkmate!')
        self.assertEqual(game.view(None)['check'], chess_cell('e1'))


    def test_capture(self):
        game = create_game(Chess, 2)
        self.play_moves(game, 'e2 e4', 'd7 d5', 'e4 d5', 'd8 d5', 'b1 c3', 'd5 e5')
        self.assertEqual(game.view(0)['taken'], 'pP')
        self.assertEqual(game.events[-1]['say'], 'Check!')

        # The king must get out of check, and a pinned piece can't move
        self.assertSetEqual(self.targets(game, 'g1'), {'e2'})
        self.assertSetEqual(self.targets(game, 'f1'), {'e2'})
        self.assertSetEqual(self.targets(game, 'a2'), set())
        self.play_moves(game, 'f1 e2', 'a7 a6')
        self.assertSetEqual(self.targets(game, 'e2'), set())


    def test_en_passant(self):
        game = create_game(Chess, 2)
        self.play_moves(game, 'e2 e4', 'a7 a6', 'e4 e5', 'd7 d5')
        self.assertSetEqual(self.targets(game, 'e5'), {'e6', 'd6'})
        self.play_moves(game, 'e5 d6')
        self.assertEqual(game.board[chess_cell('d5')], '.')
        self.assertEqual(game.view(0)['taken'], 'p')

        # The other player can, too - but only right away
        game = create_game(Chess, 2)
        self.play_moves(game, 'a2 a3', 'e7 e5', 'a3 a4', 'e5 e4', 'd2 d4')
        self.assertSetEqual(self.targets(game, 'e4'), {'e3', 'd3'})
        self.play_moves(game, 'a7 a6', 'a4 a5')
        self.assertSetEqual(self.targets(game, 'e4'), {'e3'})


    def test_castle(self):
        game = self.create_board({'e1': 'K', 'a1': 'R', 'h1': 'R', 'e8': 'k', 'a8': 'r', 'h8': 'r'}, castling='KQkq')
        self.assertTrue({'c1', 'g1'} <= self.targets(game, 'e1'))
        self.play_moves(game, 'e1 g1')
        self.assertEqual(''.join(game.board[56:]), 'R....RK.')
        self.assertEqual(game.castling, 'kq')

        # The other king can't castle through check
        self.assertSetEqual(self.targets(game, 'e8') & {'c8', 'g8'}, {'c8'})
        self.play_moves(game, 'e8 c8')
        self.assertEqual(''.join(game.board[:8]), '..kr...r')
        self.assertEqual(game.castling, '')


    def test_castle_not(self):
        pieces = {'e1': 'K', 'a1': 'R', 'h1': 'R', 'e8': 'k'}

        # Not out of check, or with something in the way
        game = self.create_board({**pieces, 'e5': 'r'}, castling='KQ')
        self.assertSetEqual(self.targets(game, 'e1') & {'c1', 'g1'}, set())
        game = self.create_board({**pieces, 'b1': 'N', 'g1': 'N'}, castling='KQ')
        self.assertSetEqual(self.targets(game, 'e1') & {'c1', 'g1'}, set())

        # Not after the rook moves, or is captured
        game = self.create_board({**pieces, 'b2': 'b'}, castling='KQ')
        self.play_moves(game, 'h1 h2', 'b2 a1')
        self.assertEqual(game.castling, '')


    def test_promote(self):
        game = self.create_board({'a7': 'P', 'h2': 'p', 'e1': 'K', 'e8': 'k'})
        self.play_moves(game, 'a7 a8 n', 'h2 h1')
        self.assertEqual(game.board[chess_cell('a8')], 'N')
        self.assertEqual(game.board[chess_cell('h1')], 'q')
        self.assertEqual(game.view(0)['taken'], '')


    def test_stalemate(self):
        game = self.create_board({'h8': 'k', 'f7': 'K', 'e6': 'Q'})
        self.play_moves(game, 'e6 g6')
        self.assertListEqual(game.winners, [0, 1])
        self.assertEqual(game.summary, 'Draw by stalemate')


    def test_not_enough(self):
        game = self.create_board({'h8': 'k', 'a1': 'K', 'b2': 'r', 'h1': 'B'})
        self.play_moves(game, 'a1 b2')
        self.assertListEqual(game.winners, [0, 1])
        self.assertEqual(game.summary, 'Draw - not enough pieces to checkmate')


    def test_repetition(self):
        # The first position counts, too
        game = create_game(Chess, 2)
        self.play_moves(game, *(['g1 f3', 'g8 f6', 'f3 g1', 'f6 g8'] * 2)[:-1])
        self.assertIsNone(game.winners)
        self.play_moves(game, 'f6 g8')
        self.assertListEqual(game.winners, [0, 1])
        self.assertEqual(game.summary, 'Draw by repetition')


    def test_fifty_moves(self):
        game = self.create_board({'a1': 'R', 'e1': 'K', 'e8': 'k'})
        game.quiet = 98
        self.play_moves(game, 'a1 a2')
        self.assertIsNone(game.winners)
        self.play_moves(game, 'e8 e7')
        self.assertListEqual(game.winners, [0, 1])
        self.assertEqual(game.summary, 'Draw by the fifty-move rule')


    def test_draw_offer(self):
        game = create_game(Chess, 2)
        game.play(0, {'draw': True})
        self.assertEqual(game.view(1)['draw'], 0)
        self.assertEqual(game.turn, 0)
        self.play_moves(game, 'e2 e4')
        self.assertEqual(game.view(1)['draw'], 0)

        # Moving instead turns down the offer
        self.play_moves(game, 'e7 e5')
        self.assertIsNone(game.view(1)['draw'])

        # Accept an offer
        game.play(0, {'draw': True})
        self.play_moves(game, 'd2 d4')
        game.play(1, {'draw': True})
        self.assertListEqual(game.winners, [0, 1])
        self.assertEqual(game.summary, 'Draw by agreement')
