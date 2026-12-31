# Licensed under the MIT License
# https://github.com/craigahobbs/mobstiq/blob/main/LICENSE

from mobstiq.games.crazy_eights import CrazyEights
from mobstiq.games.dots import HORIZONTAL, Dots, box_edges
from mobstiq.games.liars_dice import REVEAL_SECONDS, LiarsDice
from mobstiq.games.memory import PAIRS, SHOW_SECONDS, Memory
from mobstiq.games.mines import COLUMNS, LAST_MULTIPLE as MINES_MULTIPLE, LIVES, MINE_POINTS, MINES, ROWS, STUN_SECONDS, Mines
from mobstiq.games.twenty48 import RACE_SECONDS, Twenty48, slide_board
from mobstiq.games.word_race import (
    FIRST_POINTS, FOUND_SECONDS, GUESS_POINTS, GUESSES, LAST_MULTIPLE, ROUND_SECONDS, ROUNDS, WORD_POINTS, WORDS, WordRace, mark_guess
)
from mobstiq.games.yacht import BONUS, CATEGORIES, Yacht, get_bonus, score_dice

from .util import GameTestCase, create_game


class TestDots(GameTestCase):

    def test_box(self):
        self.assertTupleEqual(box_edges(0), (0, 5, HORIZONTAL, HORIZONTAL + 1))
        game = create_game(Dots, 3)
        for edge in box_edges(0):
            game.play(game.turn, {'edge': edge})
        self.assertEqual(game.turn, 0)
        self.assertListEqual(game.scores, [1, 0, 0])
        self.assertEqual(game.view(None)['boxes'][0], 0)
        self.assert_invalid(game, 0, {'edge': 0})
        self.assert_invalid(game, 0, {'edge': 2 * HORIZONTAL})
        self.assert_invalid(game, 1, {'edge': 1})


    def test_over(self):
        game = create_game(Dots, 2)
        for edge in range(2 * HORIZONTAL):
            self.assertIsNone(game.winners)
            game.play(game.turn, {'edge': edge})
        self.assertEqual(sum(game.scores), 25)
        self.assertListEqual(game.winners, [game.scores.index(max(game.scores))])


class TestCrazyEights(GameTestCase):

    def create_hands(self, *hands, top='4S', deck=('9C', '9D', '9H', '6D', '7D')):
        game = create_game(CrazyEights, len(hands))
        game.hands = [list(hand) for hand in hands]
        game.pile = [top]
        game.suit = top[-1]
        game.deck = list(deck)
        return game


    def test_deal(self):
        for count, cards in ((2, 7), (3, 7), (4, 5), (6, 5)):
            game = create_game(CrazyEights, count)
            self.assertListEqual(game.view(None)['counts'], [cards] * count)
            self.assertEqual(len({*game.deck, *game.pile, *(card for hand in game.hands for card in hand)}), 52)
            self.assertNotIn(game.view(None)['top'][:-1], ('A', '2', '8', 'Q'))
            self.assertNotIn('hand', game.view(None))


    def test_play(self):
        game = self.create_hands(['5S', '4H', '7C', '8D'], ['3S', '3H'], ['3C', '3D'])
        self.assertListEqual(game.view(0)['plays'], ['5S', '4H', '8D'])
        self.assertListEqual(game.view(1)['plays'], [])
        self.assert_invalid(game, 0, {'card': '7C'})
        self.assert_invalid(game, 0, {'card': '3S'})
        self.assert_invalid(game, 0, {'pass': True})
        for suit in ('X', '', 'SH', None):
            self.assert_invalid(game, 0, {'card': '8D', 'suit': suit})
        game.play(0, {'card': '4H'})
        self.assertEqual(game.view(None)['top'], '4H')
        self.assertEqual(game.view(None)['suit'], 'H')
        self.assertListEqual(game.view(1)['plays'], ['3H'])


    def test_actions(self):
        # A two makes the next player draw two, and skips them
        game = self.create_hands(['2S', '5S', '5C'], ['3S'], ['3C'])
        game.play(0, {'card': '2S'})
        self.assertListEqual(game.hands[1], ['3S', '6D', '7D'])
        self.assertEqual(game.view(None)['note'], 'P1 draws two!')
        self.assertEqual(game.turn, 2)

        # A queen skips the next player
        game = self.create_hands(['QS', '5S', '5C'], ['3S'], ['3C'])
        game.play(0, {'card': 'QS'})
        self.assertEqual(game.view(None)['note'], 'P1 is skipped!')
        self.assertEqual(game.turn, 2)

        # An ace turns the game around
        game = self.create_hands(['AS', '5S', '5C'], ['3S'], ['3S', '3C'])
        game.play(0, {'card': 'AS'})
        self.assertEqual(game.view(None)['note'], 'Turn around!')
        self.assertEqual(game.view(None)['step'], -1)
        self.assertEqual(game.turn, 2)
        game.play(2, {'card': '3S'})
        self.assertEqual(game.turn, 1)

        # An eight is any suit
        game = self.create_hands(['8D', '5S', '5C'], ['3H', '3S'], ['3C'])
        game.play(0, {'card': '8D', 'suit': 'H'})
        self.assertEqual(game.view(None)['note'], 'Crazy eight!')
        self.assertListEqual(game.view(1)['plays'], ['3H'])


    def test_draw(self):
        # A card that can't be played ends the turn
        game = self.create_hands(['5C', '5D'], ['3C'])
        game.play(0, {'draw': True})
        self.assertListEqual(game.hands[0], ['5D', '7D', '5C'])
        self.assertEqual(game.view(None)['note'], 'P0 drew a card')
        self.assertEqual(game.turn, 1)

        # A card that can be played doesn't
        game = self.create_hands(['5C', '5D'], ['3C'], deck=['9C', '9S'])
        game.play(0, {'draw': True})
        self.assertEqual(game.turn, 0)
        self.assertTrue(game.view(0)['drew'])
        self.assert_invalid(game, 0, {'draw': True})
        game.play(0, {'pass': True})
        self.assertEqual(game.turn, 1)
        self.assertFalse(game.view(1)['drew'])


    def test_draw_deck(self):
        # The played cards are shuffled when the deck runs out - except for the top one
        game = self.create_hands(['5C'], ['3C'], deck=[])
        game.pile = ['6D', '7D', '4S']
        game.play(0, {'draw': True})
        self.assertListEqual(game.pile, ['4S'])
        self.assertEqual(len(game.deck), 1)
        self.assertEqual(len(game.hands[0]), 2)

        # There may be no cards at all
        game = self.create_hands(['5C'], ['3C'], deck=[])
        game.play(0, {'draw': True})
        self.assertListEqual(game.hands[0], ['5C'])
        self.assertEqual(game.turn, 1)


    def test_win(self):
        game = self.create_hands(['5S', '6S'], ['3C'])
        game.play(0, {'card': '5S'})
        self.assertEqual(game.events[-1]['say'], 'P0 has one card left!')
        game.play(1, {'draw': True})
        game.play(0, {'card': '6S'})
        self.assertListEqual(game.winners, [0])
        self.assertEqual(game.summary, 'P0 is out of cards!')
        self.assertListEqual(game.view(0)['plays'], [])


    def test_left(self):
        game = self.create_hands(['5S'], ['3C'], ['3D'], deck=['9C'])
        game.leave(0)
        self.assertListEqual(game.deck, ['5S', '9C'])
        self.assertEqual(game.turn, 1)

        # The player that left isn't whose turn it is
        game = self.create_hands(['5S'], ['3C'], ['3D'])
        game.leave(1)
        self.assertEqual(game.turn, 0)


class TestLiarsDice(GameTestCase):

    def create_dice(self, *dice):
        game = create_game(LiarsDice, len(dice))
        game.dice = [list(player_dice) for player_dice in dice]
        game.scores = [len(player_dice) for player_dice in dice]
        return game


    def test_bid(self):
        for count, dice in ((2, 5), (3, 4), (4, 3), (5, 2), (6, 2)):
            self.assertListEqual(create_game(LiarsDice, count).scores, [dice] * count)
        game = self.create_dice([1, 2], [3, 4], [5, 6])
        self.assert_invalid(game, 0, {'liar': True})
        for bid in ({'count': 0, 'face': 2}, {'count': 1, 'face': 0}, {'count': 7, 'face': 2}, {'count': 1, 'face': 7}):
            self.assert_invalid(game, 0, bid)
        game.play(0, {'count': 2, 'face': 3})
        for bid in ({'count': 2, 'face': 3}, {'count': 2, 'face': 2}, {'count': 1, 'face': 6}):
            self.assert_invalid(game, 1, bid)
        game.play(1, {'count': 2, 'face': 4})
        game.play(2, {'count': 3, 'face': 2})

        # Only the player's own dice are shown
        self.assertDictEqual(game.view(1), {
            'dice': [[0, 0], [3, 4], [0, 0]], 'bid': [3, 2], 'bidder': 2, 'call': None, 'total': 6
        })


    def test_call(self):
        # The bid is true - the caller loses a die, and starts the next round
        game = self.create_dice([1, 2], [2, 4], [5, 6])
        game.play(0, {'count': 3, 'face': 2})
        game.play(1, {'liar': True})
        self.assertDictEqual(game.view(None)['call'], {'caller': 1, 'found': 3, 'loser': 1})
        self.assertListEqual(game.view(None)['dice'], [[1, 2], [2, 4], [5, 6]])
        self.assertListEqual(game.waiting(), [])
        self.assertEqual(game.events[-1]['say'], "It's true! P1 loses a die.")
        game.advance(REVEAL_SECONDS)
        self.assertListEqual([len(dice) for dice in game.dice], [2, 1, 2])
        self.assertEqual(game.turn, 1)

        # The bid is a lie - the bidder loses their last die, so the next player starts the next round
        game = self.create_dice([3], [2, 4], [5, 6])
        game.play(0, {'count': 3, 'face': 2})
        game.play(1, {'liar': True})
        self.assertEqual(game.events[-1]['say'], 'Liar! P0 loses a die.')
        game.advance(REVEAL_SECONDS)
        self.assertEqual(game.turn, 1)

        # The player with no dice is skipped
        game.play(1, {'count': 1, 'face': 2})
        game.play(2, {'count': 2, 'face': 2})
        self.assertEqual(game.turn, 1)


    def test_win(self):
        game = self.create_dice([3], [2, 4])
        game.play(0, {'count': 3, 'face': 2})
        game.play(1, {'liar': True})
        self.assertIsNone(game.winners)
        game.advance(REVEAL_SECONDS)
        self.assertListEqual(game.winners, [1])


    def test_left(self):
        # The bidder leaves - the next player starts a new round
        game = self.create_dice([3, 3], [2, 4], [5, 6])
        game.play(0, {'count': 3, 'face': 2})
        game.leave(0)
        self.assertIsNone(game.bid)
        self.assertEqual(game.turn, 1)
        self.assertListEqual([len(dice) for dice in game.dice], [0, 2, 2])

        # Another player leaves - the round continues
        game = self.create_dice([3, 3], [2, 4], [5, 6], [5, 6])
        game.play(0, {'count': 3, 'face': 2})
        game.leave(2)
        self.assertListEqual(game.bid, [3, 2])
        game.play(1, {'count': 3, 'face': 3})
        self.assertEqual(game.turn, 3)


    def test_left_call(self):
        # The player that starts the next round leaves while the dice are shown
        for seat, starter in ((1, 2), (0, 1)):
            game = self.create_dice([1, 2], [2, 4], [5, 6])
            game.play(0, {'count': 3, 'face': 2})
            game.play(1, {'liar': True})
            game.leave(seat)
            self.assertIsNotNone(game.call)
            game.advance(REVEAL_SECONDS)
            self.assertEqual(game.turn, starter)


    def test_left_last(self):
        # The other players have no dice, so whoever has dice wins
        game = self.create_dice([3, 3], [2, 4], [])
        game.leave(0)
        self.assertListEqual(game.winners, [1])

        # The only player that has dice leaves while the dice are shown
        game = self.create_dice([3], [2, 4], [])
        game.play(0, {'count': 3, 'face': 2})
        game.play(1, {'liar': True})
        game.leave(1)
        self.assertListEqual(game.winners, [])


class TestYacht(GameTestCase):

    def test_score_dice(self):
        for category, dice, score in (
                ('ones', [1, 1, 2, 3, 1], 3),
                ('sixes', [1, 1, 2, 3, 1], 0),
                ('threeKind', [2, 2, 2, 5, 6], 17),
                ('threeKind', [2, 2, 3, 5, 6], 0),
                ('fourKind', [2, 2, 2, 2, 6], 14),
                ('fourKind', [2, 2, 2, 5, 6], 0),
                ('fullHouse', [2, 3, 2, 3, 2], 25),
                ('fullHouse', [2, 2, 2, 2, 3], 0),
                ('smallStraight', [3, 4, 5, 6, 3], 30),
                ('smallStraight', [1, 2, 3, 5, 6], 0),
                ('largeStraight', [6, 5, 4, 3, 2], 40),
                ('largeStraight', [1, 2, 3, 4, 6], 0),
                ('yacht', [4, 4, 4, 4, 4], 50),
                ('yacht', [4, 4, 4, 4, 1], 0),
                ('chance', [1, 2, 3, 4, 6], 16)
        ):
            with self.subTest(category=category, dice=dice):
                self.assertEqual(score_dice(category, dice), score)


    def test_bonus(self):
        self.assertEqual(get_bonus({}), 0)
        self.assertEqual(get_bonus({'sixes': 24, 'fives': 20, 'fours': 16, 'chance': 30}), 0)
        self.assertEqual(get_bonus({'sixes': 24, 'fives': 20, 'fours': 16, 'ones': 3}), BONUS)


    def test_round(self):
        game = create_game(Yacht, 2)
        self.assertEqual(game.status(None), 'Round 1 of 13')
        self.assertEqual(game.status(0), '3 rolls left')
        self.assert_invalid(game, 0, {'hold': 0})
        self.assert_invalid(game, 0, {'score': 'ones'})

        # Roll the dice, keeping some
        game.play(0, {'roll': True})
        dice = game.view(0)['dice']
        self.assertSetEqual(set(game.view(0)['options']), set(CATEGORIES))
        game.play(0, {'hold': 1})
        game.play(0, {'hold': 3})
        game.play(0, {'hold': 1})
        self.assertListEqual(game.view(0)['held'], [3])
        game.play(0, {'roll': True})
        self.assertEqual(game.status(0), '1 roll left')
        self.assertEqual(game.view(0)['dice'][3], dice[3])
        game.play(0, {'roll': True})
        self.assertEqual(game.status(0), 'Choose a category')
        self.assert_invalid(game, 0, {'roll': True})
        self.assert_invalid(game, 0, {'score': 'nope'})

        # Score them
        game.dice[0] = [6, 6, 6, 1, 1]
        game.play(0, {'score': 'fullHouse'})
        self.assertListEqual(game.scores, [25, 0])
        self.assertEqual(game.status(0), 'Waiting for the others…')
        self.assert_invalid(game, 0, {'roll': True})
        self.assertDictEqual(game.view(None), {
            'round': 1, 'dice': [[], []], 'held': [[], []], 'last': [{'category': 'fullHouse', 'score': 25}, None]
        })
        game.dice[1] = [4, 4, 4, 4, 4]
        game.play(1, {'score': 'yacht'})
        self.assertEqual(game.status(None), 'Round 2 of 13')

        # Each category can only be used once
        game.play(0, {'roll': True})
        self.assert_invalid(game, 0, {'score': 'fullHouse'})


    def test_yacht(self):
        game = create_game(Yacht, 1)
        game.dice[0] = [4, 4, 4, 4, 4]
        game.held[0] = [0, 1, 2, 3, 4]
        game.play(0, {'roll': True})
        self.assertEqual(game.events[-1]['say'], 'P0 has a yacht!')


    def test_over(self):
        game = create_game(Yacht, 2)
        for category in CATEGORIES:
            for seat in range(2):
                self.assertIsNone(game.winners)
                game.dice[seat] = [6 - seat] * 5
                game.play(seat, {'score': category})
        self.assertListEqual(game.winners, [0])
        self.assertListEqual(game.scores, [30 + 30 + 30 + 50 + 30, 25 + 25 + 25 + 50 + 25])
        self.assertEqual(game.summary, 'The best score is 170')


    def test_left(self):
        # The last player that the others are waiting on leaves
        game = create_game(Yacht, 2)
        game.dice[0] = [1, 2, 3, 4, 5]
        game.play(0, {'score': 'chance'})
        game.leave(1)
        self.assertEqual(game.round, 2)


class TestMemory(GameTestCase):

    def test_turns(self):
        game = create_game(Memory, 2)
        game.faces = [face for index in range(PAIRS) for face in 2 * [index]]
        game.play(0, {'card': 0})
        self.assert_invalid(game, 0, {'card': 0})
        self.assertListEqual(game.view(1)['cards'][:3], [0, None, None])

        # A match - go again
        game.play(0, {'card': 1})
        self.assertListEqual(game.scores, [1, 0])
        self.assertListEqual(game.view(1)['owners'][:3], [0, 0, None])
        self.assertEqual(game.turn, 0)
        self.assert_invalid(game, 0, {'card': 1})

        # Not a match - the cards are shown for a moment
        game.play(0, {'card': 2})
        game.play(0, {'card': 4})
        self.assertListEqual(game.view(None)['cards'][:5], [0, 0, 1, None, 2])
        self.assertListEqual(game.waiting(), [])
        game.advance(SHOW_SECONDS)
        self.assertListEqual(game.view(None)['cards'][:5], [0, 0, None, None, None])
        self.assertEqual(game.turn, 1)

        # Find the rest
        for card in range(2, 2 * PAIRS):
            self.assertIsNone(game.winners)
            game.play(1, {'card': card})
        self.assertListEqual(game.winners, [1])
        self.assertEqual(game.summary, 'All 15 pairs in 16 turns')


    def test_left(self):
        # The player's card is flipped back
        game = create_game(Memory, 3)
        game.play(0, {'card': 0})
        game.leave(0)
        self.assertListEqual(game.flipped, [])
        self.assertEqual(game.turn, 1)

        # Another player's card isn't
        game.play(1, {'card': 0})
        game.leave(2)
        self.assertListEqual(game.flipped, [0])


class TestMines(GameTestCase):

    def test_first_dig(self):
        # The first dig, and what's around it, is always clear
        for cell in (0, 40, COLUMNS * ROWS - 1):
            game = create_game(Mines, 2, seed=cell)
            game.play(0, {'dig': cell})
            self.assertEqual(game.view(None)['cells'][cell], 0)
            self.assertEqual(len(game.mines), MINES)
            self.assertEqual(game.scores[0], 5)


    def create_field(self, count, mines=frozenset(range(MINES))):
        game = create_game(Mines, count)
        game.mines = set(mines)
        return game


    def test_flag(self):
        game = self.create_field(2)
        self.assertEqual(game.status(0), 'Field 1 of 2 - 17 mines left')
        game.play(0, {'flag': 3})
        self.assertEqual(game.status(1), 'Field 1 of 2 - 16 mines left')
        self.assertEqual(game.view(1)['cells'][3], 'flag')
        self.assert_invalid(game, 1, {'dig': 3})
        game.play(1, {'flag': 3})
        self.assertIsNone(game.view(1)['cells'][3])

        # A flag on a square that's cleared is removed
        game.play(0, {'flag': 100})
        game.play(0, {'dig': 107})
        self.assertEqual(game.view(1)['cells'][100], 0)
        self.assertSetEqual(game.flags, set())
        self.assert_invalid(game, 0, {'flag': 100})
        self.assert_invalid(game, 0, {'dig': 100})


    def test_mine(self):
        game = self.create_field(2)
        game.play(0, {'dig': 0})
        self.assertListEqual(game.scores, [-MINE_POINTS, 0])
        self.assertEqual(game.view(1)['cells'][0], 'mine')
        self.assertEqual(game.status(0), 'Boom! Take a rest…')
        self.assertTrue(game.view(0)['resting'])
        self.assertFalse(game.view(1)['resting'])
        self.assert_invalid(game, 0, {'dig': 1})
        game.advance(STUN_SECONDS)
        self.assertEqual(game.status(0), 'Field 1 of 2 - 16 mines left')
        game.play(0, {'dig': 1})


    def test_fields(self):
        # Each square that's left is worth a point, but one dig is only worth so many
        game = self.create_field(2)
        game.play(0, {'dig': 17})
        self.assertListEqual(game.scores, [1, 0])
        self.assertEqual(game.view(0)['cells'][17], 3)
        game.play(1, {'dig': 107})
        self.assertListEqual(game.scores, [1, 5])
        self.assertEqual(game.field, 2)
        self.assertListEqual(game.view(0)['cells'], [None] * (COLUMNS * ROWS))

        # The last field is worth more
        game.mines = set(range(MINES))
        game.play(1, {'dig': 107})
        self.assertIsNone(game.winners)
        game.play(1, {'dig': 17})
        self.assertListEqual(game.scores, [1, 5 + MINES_MULTIPLE * (5 + 1)])
        self.assertListEqual(game.winners, [1])
        self.assertEqual(game.summary, 'All clear!')
        self.assertEqual(game.view(0)['cells'][0], 'mine')


    def test_solo(self):
        game = self.create_field(1)
        self.assertEqual(game.status(0), '17 mines left')
        for cell in range(LIVES):
            self.assertIsNone(game.winners)
            self.assertEqual(game.view(0)['lives'], LIVES - cell)
            game.play(0, {'dig': cell})
        self.assertListEqual(game.winners, [])
        self.assertEqual(game.summary, 'Boom! Out of lives.')


class TestTwenty48(GameTestCase):

    def test_slide_board(self):
        board = [
            2, 2, 4, 0,
            2, 2, 2, 2,
            0, 0, 0, 4,
            4, 2, 2, 0
        ]
        self.assertTupleEqual(slide_board(board, 3), ([4, 4, 0, 0, 4, 4, 0, 0, 4, 0, 0, 0, 4, 4, 0, 0], 16))
        self.assertTupleEqual(slide_board(board, 1), ([0, 0, 4, 4, 0, 0, 4, 4, 0, 0, 0, 4, 0, 0, 4, 4], 16))
        self.assertTupleEqual(slide_board(board, 0), ([4, 4, 4, 2, 4, 2, 4, 4, 0, 0, 0, 0, 0, 0, 0, 0], 12))
        self.assertTupleEqual(slide_board(board, 2), ([0, 0, 0, 0, 0, 0, 0, 0, 4, 2, 4, 2, 4, 4, 4, 4], 12))


    def test_solo(self):
        game = create_game(Twenty48, 1)
        self.assertIsNone(game.alarm)
        self.assertEqual(sum(tile > 0 for tile in game.view(0)['board']), 2)
        self.assertEqual(game.status(0), 'Slide!')
        self.assertEqual(game.status(None), '')
        game.boards[0] = [64, 64] + [0] * 14
        self.assert_invalid(game, 0, {'slide': 0})
        self.assert_invalid(game, 0, {'slide': 4})
        game.play(0, {'slide': 3})
        self.assertListEqual(game.scores, [128])
        self.assertEqual(game.events[-1]['say'], 'P0 made 128!')
        self.assertIn(game.boards[0][game.view(0)['new']], (2, 4))

        # The last move
        game.boards[0] = [0, 8, 16, 8, 16, 32, 64, 32, 8, 16, 8, 16, 32, 64, 32, 64]
        game.play(0, {'slide': 3})
        self.assertListEqual(game.winners, [0])
        self.assertEqual(game.summary, 'The biggest tile is 64')


    def test_race(self):
        game = create_game(Twenty48, 3)
        self.assertEqual(game.deadline, RACE_SECONDS)
        stuck = [2, 4, 2, 4, 4, 2, 4, 2, 2, 4, 2, 4, 4, 2, 4, 2]
        game.boards[0] = stuck
        self.assertEqual(game.status(0), 'No more moves!')
        self.assertListEqual(game.view(None)['boards'][0], stuck)

        # The game's over once no one can move - so also if the only player that can leaves
        game.boards[1] = stuck
        game.scores = [4, 8, 100]
        game.leave(2)
        self.assertListEqual(game.winners, [1])

        # The time runs out
        game = create_game(Twenty48, 2)
        game.scores = [8, 4]
        game.advance(RACE_SECONDS)
        self.assertListEqual(game.winners, [0])


class TestWordRace(GameTestCase):

    def test_mark_guess(self):
        for word, guess, marks in (
                ('APPLE', 'APPLE', 'ggggg'),
                ('APPLE', 'PAPER', 'yygyx'),
                ('ROBOT', 'BOOTH', 'ygyyx'),
                ('WHEEL', 'EERIE', 'yyxxx'),
                ('CRANE', 'EERIE', 'xxyxg')
        ):
            with self.subTest(word=word, guess=guess):
                self.assertEqual(mark_guess(word, guess), marks)
        self.assertSetEqual({len(word) for word in WORDS}, {5})
        self.assertEqual(len(set(WORDS)), len(WORDS))


    def test_round(self):
        game = create_game(WordRace, 3)
        game.words = ['APPLE', 'GHOST', 'ZEBRA']
        for word in ('abcd', 'ab de', '12345', 'éclat', ''):
            self.assert_invalid(game, 0, {'word': word})
        game.play(0, {'word': 'paper'})
        self.assertDictEqual(game.view(0), {
            'round': 1, 'rounds': ROUNDS, 'guessing': True, 'word': None, 'guesses': [{'word': 'PAPER', 'marks': 'yygyx'}]
        })
        self.assertListEqual(game.view(None)['marks'], [['yygyx'], [], []])

        # The first player to find it gets a bonus, and then there's not much time
        game.play(0, {'word': 'apple'})
        self.assertEqual(game.scores[0], WORD_POINTS + GUESS_POINTS * (GUESSES - 2) + FIRST_POINTS)
        self.assertEqual(game.deadline, FOUND_SECONDS)
        self.assertEqual(game.status(0), 'You got it!')
        self.assertEqual(game.status(1), 'Word 1 of 3')
        self.assert_invalid(game, 0, {'word': 'ghost'})
        game.advance(10)
        game.play(1, {'word': 'apple'})
        self.assertEqual(game.scores[1], WORD_POINTS + GUESS_POINTS * (GUESSES - 1))
        self.assertEqual(game.deadline, FOUND_SECONDS)

        # Out of guesses
        for _ in range(GUESSES):
            self.assertEqual(game.phase, 'guess')
            game.play(2, {'word': 'ghost'})
        self.assertEqual(game.phase, 'reveal')
        self.assertEqual(game.view(0)['word'], 'APPLE')
        self.assertEqual(game.status(0), '')
        self.assert_invalid(game, 0, {'word': 'ghost'})


    def test_out_of_guesses(self):
        game = create_game(WordRace, 2)
        game.words = ['APPLE', 'GHOST', 'ZEBRA']
        for _ in range(GUESSES):
            game.play(0, {'word': 'ghost'})
        self.assertEqual(game.status(0), 'Out of guesses!')


    def test_over(self):
        game = create_game(WordRace, 2)
        for number in range(ROUNDS):
            self.assertIsNone(game.winners)
            self.assertEqual(game.round, number + 1)
            if number == ROUNDS - 1:
                game.play(1, {'word': game.words[number]})
            game.advance(game.now + ROUND_SECONDS)
            game.advance(game.now + 7)
        self.assertListEqual(game.winners, [1])
        self.assertListEqual(game.scores, [0, LAST_MULTIPLE * (WORD_POINTS + GUESS_POINTS * (GUESSES - 1) + FIRST_POINTS)])
