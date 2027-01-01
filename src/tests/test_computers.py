# Licensed under the MIT License
# https://github.com/craigahobbs/mobstiq/blob/main/LICENSE

import copy
import random
import unittest
import unittest.mock

from mobstiq.computers import COMPUTERS, LEVELS, Thought
from mobstiq.computers.backgammon import choose as choose_backgammon, get_chance, get_plays, look_closer
from mobstiq.computers.battleship import choose as choose_battleship
from mobstiq.computers.conquest import Planner, choose as choose_conquest
from mobstiq.computers.checkers import CheckersPosition
from mobstiq.computers.chess import ChessPosition
from mobstiq.computers.dots import DotsPosition
from mobstiq.computers.four_in_a_row import FourInARowPosition
from mobstiq.computers.mancala import MancalaPosition
from mobstiq.computers.mystery import DEALS, choose as choose_mystery, imagine_deals
from mobstiq.computers.reversi import ReversiPosition
from mobstiq.computers.search import WIN, OutOfNodes, Search
from mobstiq.computers.tic_tac_toe import TicTacToePosition
from mobstiq.games import GAMES
from mobstiq.games.backgammon import BAR, OFF, Backgammon
from mobstiq.games.battleship import Battleship
from mobstiq.games.checkers import Checkers, legal_moves as checkers_moves
from mobstiq.games.chess import Chess
from mobstiq.games.conquest import Conquest
from mobstiq.games.dots import Dots, box_edges
from mobstiq.games.four_in_a_row import FourInARow
from mobstiq.games.mancala import Mancala
from mobstiq.games.mystery import CARDS, NO, UNSURE, YES, Mystery
from mobstiq.games.reversi import Reversi
from mobstiq.games.tic_tac_toe import TicTacToe

from .util import create_game


# The games' positions, and their fields that must be the same as those of the game's position after the same move
POSITIONS = {
    'checkers': (CheckersPosition, ('turn', 'cells', 'jumper', 'options')),
    'chess': (ChessPosition, ('turn', 'board', 'castling', 'value', 'force')),
    'dots': (DotsPosition, ('turn', 'edges', 'counts', 'scores', 'order')),
    'fourInARow': (FourInARowPosition, ('turn', 'discs')),
    'mancala': (MancalaPosition, ('turn', 'pits')),
    'reversi': (ReversiPosition, ('turn', 'cells', 'options')),
    'ticTacToe': (TicTacToePosition, ('turn', 'cells'))
}


def quick_count(search):
    """Count a position as if it were a lot of them, so that playing whole games is fast"""
    search.nodes -= 50
    if search.nodes < 0:
        raise OutOfNodes()


class TestComputers(unittest.TestCase):

    def best_move(self, name, game):
        """Get the best move - it must be the same however the moves are shuffled"""
        moves = [COMPUTERS[name](game, game.turn, None, random.Random(seed)) for seed in range(2)]
        self.assertDictEqual(*moves)
        return moves[0]


    def test_positions(self):
        # Play random games. A position's moves must be the game's, and it must be the same as the game's after each.
        for game_class in GAMES:
            name = game_class.INFO['name']
            if name in POSITIONS:
                for seed in range(12):
                    with self.subTest(game=name, seed=seed):
                        self.play_random(game_class, *POSITIONS[name], seed)


    def play_random(self, game_class, position_class, fields, seed):
        rand = random.Random(seed)
        game = create_game(game_class, 2 + (seed % 3 if game_class is Dots else 0), seed)
        while game.winners is None:
            if game.turn is None:
                game.advance(game.alarm)
                continue
            position = position_class.start(game)
            score = position.score(0)
            self.assertLess(abs(score), WIN + 100)
            if game_class is not Dots:
                self.assertAlmostEqual(score, -position.score(1))
            moves = list(position.all_moves())
            self.assertLessEqual({*position.moves()}, {*moves})
            if game_class is Chess:
                self.assertSetEqual({*moves}, {(source, target) for source, targets in game.moves.items() for target in targets})
            move = rand.choice(moves)
            after = position.play(move)
            game.play(game.turn, position.move_args(move))

            # The game may be a draw because of what happened before, and Tic Tac Toe shows the last game for a moment
            if game.winners is None and game.turn is not None:
                game_after = position_class.start(game)
                for field in fields:
                    self.assertEqual(getattr(after, field), getattr(game_after, field), field)


    @unittest.mock.patch.object(Search, 'count', new=quick_count)
    @unittest.mock.patch('mobstiq.computers.backgammon.CLOSE_LOOKS', new=1)
    def test_play(self):
        # The computer plays itself at each level, and never makes an invalid move
        for game_class in GAMES:
            name = game_class.INFO['name']
            if name in COMPUTERS:
                for seed, levels in enumerate(((0, 1), (1, 2), (2, 0))):
                    with self.subTest(game=name, levels=levels):
                        rand = random.Random(seed)
                        game = create_game(game_class, game_class.INFO['minPlayers'], seed)
                        while game.winners is None:
                            if game.waiting():
                                seat = game.waiting()[0]
                                game.play(seat, COMPUTERS[name](game, seat, levels[seat % 2], rand))
                            else:
                                game.advance(game.alarm)


    def test_levels(self):
        # A higher level looks farther ahead, and slips less
        for name, (position_class, _) in POSITIONS.items():
            with self.subTest(game=name):
                self.assertEqual(len(position_class.LEVELS), len(LEVELS))
                for low, high in zip(position_class.LEVELS, position_class.LEVELS[1:]):
                    self.assertLess(low[0], high[0])
                    self.assertLessEqual(low[1], high[1])
                    self.assertGreaterEqual(low[2], high[2])

        # Each level beats the one below
        for low in range(len(LEVELS) - 1):
            wins = 0
            for seed in range(10):
                rand = random.Random(seed)
                game = create_game(TicTacToe, 2, seed)
                high_seat = seed % 2
                while game.winners is None:
                    if game.turn is None:
                        game.advance(game.alarm)
                    else:
                        game.play(game.turn, COMPUTERS['ticTacToe'](game, game.turn, low + (game.turn == high_seat), rand))
                wins += game.winners == [high_seat]
            self.assertGreaterEqual(wins, 7, LEVELS[low])


    def test_slip(self):
        # A player that slips plays like the level below, and below easy it's a random move
        game = create_game(TicTacToe, 2)
        game.cells = [1, 1, None, 0, 0, None, None, None, None]
        rand = unittest.mock.Mock(wraps=random.Random(1))
        rand.random = unittest.mock.Mock(side_effect=[0.1, 0.1, 0.1])
        rand.choice = unittest.mock.Mock(side_effect=lambda moves: moves[-1])
        self.assertDictEqual(COMPUTERS['ticTacToe'](game, 0, 2, rand), {'cell': 8})
        rand.random = unittest.mock.Mock(side_effect=[0.1, 0.1, 0.9])
        self.assertDictEqual(COMPUTERS['ticTacToe'](game, 0, 2, rand), {'cell': 5})


    def test_thought(self):
        game = create_game(TicTacToe, 2)
        game.cells = [0, 0, None, 1, 1, None, None, None, None]
        thought = Thought(game, 0, None, game.rand)
        thought.thread.join()
        self.assertDictEqual(thought.move, {'cell': 2})
        self.assertGreater(thought.time, game.now)
        self.assertIsNone(game.cells[2])


    def test_tic_tac_toe(self):
        # Win, or else block, or else make a fork
        game = create_game(TicTacToe, 2)
        for cells, cell in (
                ([0, 0, None, 1, 1, None, None, None, None], 2),
                ([0, None, None, 1, 1, None, None, None, 0], 5)
        ):
            game.cells = cells
            self.assertDictEqual(self.best_move('ticTacToe', game), {'cell': cell})
        game.cells = [0, None, None, None, 1, None, None, None, 0]
        game.turn = 1
        self.assertIn(COMPUTERS['ticTacToe'](game, 1, None, game.rand)['cell'], (1, 3, 5, 7))


    def test_four_in_a_row(self):
        # Win in each direction, and in the middle of a line, or else block. The rows are from the top.
        for rows, column in (
                ('....... ....... ....... ....... 11..... 000.1..', 3),
                ('....... ....... ....... ....... 1.1.... 0.00.1.', 1),
                ('....... ....... ....... 0...... 01..... 01...1.', 0),
                ('....... ....... ....... ..01... .011... 0110...', 3),
                ('....... ....... ....... ...10.. ...110. ..01110', 3),
                ('....... ....... ....... ....... 00..... 111....', 3)
        ):
            game = create_game(FourInARow, 2)
            game.cells = [None if cell == '.' else int(cell) for cell in rows.replace(' ', '')]
            self.assertDictEqual(self.best_move('fourInARow', game), {'column': column}, rows)

        # A draw
        self.assertEqual(FourInARowPosition(None, (0, 0)).score(0), 0)


    def test_reversi(self):
        # Take the corner
        game = create_game(Reversi, 2)
        game.cells[1], game.cells[2] = 1, 0
        self.assertDictEqual(self.best_move('reversi', game), {'cell': 0})

        # The end - most discs wins, and it can be a tie
        self.assertEqual(ReversiPosition(None, [0] * 40 + [1] * 24, {}).score(0), WIN + 16)
        self.assertEqual(ReversiPosition(None, [0] * 40 + [1] * 24, {}).score(1), -WIN - 16)
        self.assertEqual(ReversiPosition(None, [0] * 32 + [1] * 32, {}).score(1), 0)


    def test_mancala(self):
        # Going again and again beats everything else
        game = create_game(Mancala, 2)
        game.pits = [0, 0, 0, 0, 2, 1, 20, 1, 0, 0, 0, 0, 4, 20]
        self.assertDictEqual(self.best_move('mancala', game), {'pit': 5})

        # A game that can't be lost is won
        self.assertGreaterEqual(MancalaPosition(0, [1, 0, 0, 0, 0, 0, 30, 1, 0, 0, 0, 0, 0, 16]).score(0), WIN)
        self.assertLessEqual(MancalaPosition(0, [1, 0, 0, 0, 0, 0, 30, 1, 0, 0, 0, 0, 0, 16]).score(1), -WIN)
        self.assertEqual(MancalaPosition(None, [0] * 6 + [24] + [0] * 6 + [24]).score(1), 0)


    def test_checkers(self):
        # Don't step where the piece is jumped. Step where the other player must jump, and is then jumped twice.
        game = create_game(Checkers, 2)
        game.cells = [None] * 64
        for cell, piece in ((42, 0), (44, 0), (28, 1), (1, 1)):
            game.cells[cell] = piece
        game.moves = checkers_moves(game.cells, 0, None)
        self.assertIn(self.best_move('checkers', game)['from'], (42, 44))

        # A player that can't move loses, and the one that's ahead gives chase
        self.assertEqual(CheckersPosition(0, [None] * 64, None).settle(None, 0, 0, 0), -WIN)
        self.assertEqual(CheckersPosition(0, [None] * 64, None).stuck(1), WIN)
        near, far = [None] * 64, [None] * 64
        near[28], near[14] = 2, 1
        far[28], far[1] = 2, 1
        self.assertGreater(CheckersPosition(0, near, None).score(0), CheckersPosition(0, far, None).score(0))


    def test_dots(self):
        # Close a box
        game = create_game(Dots, 2)
        for edge in box_edges(0)[:3]:
            game.edges[edge] = 0
        self.assertDictEqual(self.best_move('dots', game), {'edge': box_edges(0)[3]})

        # There are two rows of boxes left - give up the last two boxes of the first so that the other player opens the second
        game = create_game(Dots, 2)
        game.edges = [0] * len(game.edges)
        game.boxes = [0] * len(game.boxes)
        game.scores = [8, 7]
        for box in (*range(5), *range(10, 15)):
            game.boxes[box] = None
            for edge in box_edges(box)[2:]:
                game.edges[edge] = None
        game.edges[box_edges(0)[2]] = 1
        while game.winners is None:
            if game.turn == 0:
                game.play(0, COMPUTERS['dots'](game, 0, None, game.rand))
            else:
                # The other player takes every box that they can
                position = DotsPosition.start(game)
                game.play(1, {'edge': position.moves()[0]})
        self.assertListEqual(game.winners, [0])
        self.assertListEqual(game.scores, [16, 9])


    def create_backgammon(self, own, other, dice):
        """Create a Backgammon game from the first player's roll, and the number of both players' checkers on each point"""
        game = create_game(Backgammon, 2)
        game.checkers = [[points.get(point, 0) for point in range(BAR + 1)] for points in (own, other)]
        game.roller = 0
        game.dice, game.left_dice = dice, list(dice)
        game.find_moves()
        return game


    def test_backgammon(self):
        game = create_game(Backgammon, 2)
        self.assertDictEqual(self.best_move('backgammon', game), {'roll': True})

        # Make the best point
        game = self.create_backgammon({24: 2, 13: 5, 8: 3, 6: 5}, {24: 2, 13: 5, 8: 3, 6: 5}, [3, 1])
        while game.turn == 0:
            game.play(0, self.best_move('backgammon', game))
        self.assertListEqual(sorted(game.last), [5, 5])

        # Win
        game = self.create_backgammon({6: 1, 1: 1, OFF: 13}, {1: 1, OFF: 14}, [6, 1])
        while game.winners is None:
            game.play(0, self.best_move('backgammon', game))
        self.assertEqual(look_closer(*game.checkers), 1)
        self.assertEqual(get_chance(*game.checkers), 1)

        # Easy moves anything, sometimes
        game = self.create_backgammon({24: 2, 13: 5, 8: 3, 6: 5}, {24: 2, 13: 5, 8: 3, 6: 5}, [3, 1])
        rand = random.Random(1)
        rand.random = lambda: 0
        moves = [choose_backgammon(game, 0, 0, rand) for _ in range(100)]
        self.assertSetEqual({move['from'] for move in moves}, set(game.moves))


    def test_backgammon_plays(self):
        # The ways to use the dice are the same as those of the game's moves
        for seed in range(12):
            rand = random.Random(seed)
            game = create_game(Backgammon, 2, seed)
            while game.winners is None:
                if not game.moves:
                    game.play(game.turn, {'roll': True})
                    continue
                plays = get_plays(game.checkers[game.turn], game.checkers[1 - game.turn], tuple(game.left_dice))
                self.assertSetEqual(set(plays), self.find_plays(game, game.turn))
                for source, die in plays.values():
                    self.assertIn(max(OFF, source - die), game.moves[source])
                source = rand.choice(list(game.moves))
                game.play(game.turn, {'from': source, 'to': rand.choice(list(game.moves[source]))})


    def find_plays(self, game, turn):
        """Find everywhere that a player's checkers can be at the end of their turn, by trying it all"""
        if game.winners is not None or not game.moves:
            return {(tuple(game.checkers[turn]), tuple(game.checkers[1 - turn]))}
        plays = set()
        for source, targets in game.moves.items():
            for target in targets:
                after = copy.copy(game)
                after.checkers, after.left_dice = list(game.checkers), list(game.left_dice)
                after.play(turn, {'from': source, 'to': target})
                plays |= self.find_plays(after, turn)
        return plays


    def test_battleship(self):
        game = create_game(Battleship, 2)
        rand = random.Random(1)
        self.assertDictEqual(choose_battleship(game, 1, 0, rand), {'ready': True})
        for seat in (0, 1):
            game.play(seat, {'ready': True})

        # Finish off a ship - the line of its hits says where the rest of it is
        game.fleets[1] = [[0, 1, 2, 3, 4], [44, 45, 46, 47], [60, 61, 62], [70, 71, 72], [98, 99]]
        game.shots[1] = [44, 45, 0, 1, 2, 3, 4, 8]
        for _ in range(5):
            self.assertIn(choose_battleship(game, 0, None, rand)['cell'], (43, 46))

        # A wild shot can be anywhere that hasn't been fired at
        rand.random = lambda: 0
        cells = {choose_battleship(game, 0, 0, rand)['cell'] for _ in range(300)}
        self.assertGreater(len(cells), 60)
        self.assertFalse(cells & set(game.shots[1]))


    def create_conquest(self, owners, troops):
        """Create a Conquest game with six lands in a row, that are two realms"""
        game = create_game(Conquest, 2)
        game.realms = [{'name': name, 'bonus': 2, 'lands': lands} for name, lands in (('West', [0, 1, 2]), ('East', [3, 4, 5]))]
        game.lands = [{'name': f'L{land}'} for land in range(6)]
        game.borders = [{land + step for step in (-1, 1) if 0 <= land + step < 6} for land in range(6)]
        game.owners = owners
        game.troops = troops
        return game


    def test_conquest(self):
        rand = random.Random(1)

        # Take the rest of a realm
        game = self.create_conquest([1, 0, 0, 0, 1, 1], [1, 2, 1, 1, 9, 1])
        game.reserves = 3
        move = self.best_move('conquest', game)
        self.assertDictEqual(move, {'place': 1, 'count': 3})
        game.play(0, move)
        self.assertDictEqual(self.best_move('conquest', game), {'from': 1, 'to': 0, 'all': True})

        # There's nothing that's worth an attack, so get ready for theirs
        game = self.create_conquest([0, 0, 0, 1, 1, 1], [5, 1, 2, 9, 9, 9])
        game.phase = 'attack'
        self.assertDictEqual(self.best_move('conquest', game), {'done': True})
        game.play(0, {'done': True})
        self.assertDictEqual(self.best_move('conquest', game), {'from': 0, 'to': 2, 'count': 4})
        game.troops = [1, 1, 5, 1, 1, 1]
        self.assertDictEqual(self.best_move('conquest', game), {'done': True})

        # Taking a land from the player that's ahead, or someone's realm, is worth more
        game = self.create_conquest([0, 0, 0, 1, 1, 1], [1, 1, 9, 1, 1, 1])
        planner = Planner(game, 0, 3)
        low = planner.get_prize(3, ())[0]
        self.assertGreater(low, planner.get_prize(4, (3,))[0])
        game.scores = [0, 90]
        self.assertGreater(Planner(game, 0, 3).get_prize(3, ())[0], low)
        game.owners[3] = None
        self.assertLess(Planner(game, 0, 3).get_prize(3, ())[0], low)

        # Easy does anything that isn't hopeless, sometimes
        rand.random = lambda: 0
        game.phase = 'attack'
        moves = [choose_conquest(game, 0, 0, rand) for _ in range(30)]
        self.assertIn({'from': 2, 'to': 3, 'all': True}, moves)
        self.assertIn({'done': True}, moves)
        game.phase = 'place'
        self.assertDictEqual(choose_conquest(game, 0, 0, rand), {'place': 2, 'count': game.reserves})
        game.phase = 'move'
        self.assertDictEqual(choose_conquest(game, 0, 0, rand), {'done': True})


    def create_mystery(self):
        """Create a Murder at the Manor game where everyone's cards are known"""
        game = create_game(Mystery, 3)
        game.secret = [0, 6, 12]
        game.hands = [[1, 2, 7, 13, 14], [3, 8, 9, 15, 16], [4, 5, 10, 17, 18]]
        game.public = [11, 19]
        game.known = [[game.get_first_marks(seat, card) for card in range(CARDS)] for seat in range(3)]
        return game


    def test_mystery(self):
        rand = random.Random(1)
        game = self.create_mystery()

        # They've seen everything else
        for card in (3, 8, 9, 15, 16):
            game.known[0][card] = [NO, YES, NO]
        for card in (4, 5, 10, 17, 18):
            game.known[0][card] = [NO, NO, YES]
        for level in (0, 1, 2, None):
            self.assertDictEqual(choose_mystery(game, 0, level, rand), {'accuse': [0, 6, 12]})

        # Easy doesn't notice that no one has the cards
        game = self.create_mystery()
        for card in game.secret:
            game.known[0][card] = [NO] * 3
        for level in (1, 2, None):
            self.assertDictEqual(choose_mystery(game, 0, level, rand), {'accuse': [0, 6, 12]})
        self.assertIn('ask', choose_mystery(game, 0, 0, rand))
        game.phase = 'think'
        self.assertDictEqual(choose_mystery(game, 0, 0, rand), {'done': True})


    def test_mystery_show(self):
        # Show a card that they've seen
        game = self.create_mystery()
        game.play(0, {'ask': [3, 8, 12]})
        game.play(1, {'show': 8})
        game.log.append({'asker': 1, 'cards': [0, 8, 12], 'cannot': [], 'shower': 0, 'card': 8})
        game.phase = 'ask'
        game.play(0, {'ask': [3, 8, 15]})
        for seed in range(8):
            self.assertDictEqual(choose_mystery(game, 1, None, random.Random(seed)), {'show': 8})
        self.assertSetEqual({choose_mystery(game, 1, 0, random.Random(seed))['show'] for seed in range(20)}, {3, 8, 15})


    def test_mystery_deals(self):
        for seed in range(4):
            game = create_game(Mystery, 3 + seed, seed)
            rand = random.Random(seed)
            while game.winners is None:
                for seat in range(len(game.names)):
                    self.check_deals(game, seat, imagine_deals(game, seat, rand))
                seat = game.waiting()[0]
                game.play(seat, choose_mystery(game, seat, 1, rand))

        # There's no way that the cards could have been dealt
        game = self.create_mystery()
        for card in range(6):
            game.known[0][card] = [NO, YES, NO]
        self.assertListEqual(imagine_deals(game, 0, rand), [])


    def check_deals(self, game, seat, deals):
        """Check that the ways that the cards could have been dealt are what a detective knows"""
        self.assertLessEqual(len(deals), DEALS)
        for owners, case in deals:
            self.assertSetEqual(set(range(CARDS)) - set(owners), {*case, *game.public})
            self.assertListEqual([card // 6 if card < 12 else 2 for card in case], [0, 1, 2])
            self.assertEqual({list(owners.values()).count(other) for other in range(len(game.names))}, {len(game.hands[0])})
            for card, owner in owners.items():
                self.assertIn(game.known[seat][card][owner], (UNSURE, YES))
            for question in game.log:
                if question['card'] is not None:
                    self.assertTrue(any(owners.get(card) == question['shower'] for card in question['cards']))


    def create_chess(self, board, turn=0):
        """Create a chess game from its rows"""
        game = create_game(Chess, 2)
        game.board = list(board.replace(' ', ''))
        self.assertEqual(len(game.board), 64)
        game.castling = ''
        game.turn = turn
        game.moves = game.legal_moves()
        game.positions.clear()
        return game


    def test_chess(self):
        # Checkmate in one, for both players
        game = self.create_chess('......k. .....ppp ........ ........ ........ ........ ........ K...R...')
        self.assertDictEqual(self.best_move('chess', game), {'from': 60, 'to': 4})
        game = self.create_chess('k...r... ........ ........ ........ ........ ........ .....PPP ......K.', 1)
        self.assertDictEqual(self.best_move('chess', game), {'from': 4, 'to': 60})

        # Checkmate in two - the rooks walk the king to the edge
        game = self.create_chess('........ ...k.... R....... .R...... ........ ........ ........ ......K.')
        self.assertDictEqual(self.best_move('chess', game), {'from': 25, 'to': 9})

        # Take the queen, but not the pawn that's guarded
        game = self.create_chess('....k... ..p..... ...p.... q....... ........ ........ ........ R..QK...')
        self.assertDictEqual(self.best_move('chess', game), {'from': 56, 'to': 24})

        # Don't let a player that's lost off with a stalemate
        game = self.create_chess('k....... ........ .K...... ........ ........ ........ ........ ..Q.....')
        game.play(0, self.best_move('chess', game))
        self.assertEqual(game.summary, 'Checkmate!')


    def test_chess_repeat(self):
        # A move that repeats a position is a draw - it's for a player that's losing, and not one that's winning
        game = self.create_chess('k....... ........ ........ ........ ........ ........ ........ K......R')
        for target in game.moves[63]:
            game.positions[(''.join(ChessPosition.start(game).play((63, target)).board), 1, '', None)] = 1
        self.assertEqual(self.best_move('chess', game)['from'], 56)
        game = self.create_chess('k......r ........ ........ ........ ........ ........ ........ K.......')
        game.positions[(''.join(ChessPosition.start(game).play((56, 57)).board), 1, '', None)] = 1
        self.assertDictEqual(self.best_move('chess', game), {'from': 56, 'to': 57})


    def test_chess_draw(self):
        # The computer agrees to a draw if it's losing
        for board, is_draw in (
                ('k.....q. ........ ........ ........ ........ ........ ........ K.......', True),
                ('k....... ........ ........ ........ ........ ........ ........ K.....Q.', False)
        ):
            game = self.create_chess(board)
            game.draw_offer = 1
            self.assertEqual(self.best_move('chess', game) == {'draw': True}, is_draw)


    def test_chess_capture(self):
        # A capture can win a king when the player that's in check ignores it, and the search knows better
        search = Search(0, 100000)
        game = self.create_chess('k......R ........ ........ ........ ........ ........ ........ K.......', 0)
        self.assertEqual(ChessPosition.start(game).settle(search, 0, -WIN, WIN), WIN)
        self.assertEqual(ChessPosition.start(game).settle(search, 1, -WIN, WIN), -WIN)
