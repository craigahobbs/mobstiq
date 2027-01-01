# Licensed under the MIT License
# https://github.com/craigahobbs/mobstiq/blob/main/LICENSE

import functools
import random
import unittest.mock

from mobstiq.game import LOOK_SECONDS
from mobstiq.games.conquest import REBELS, SIZES, STARS, Conquest, count_losses, get_losses, get_odds
from mobstiq.games.conquest_map import create_map, group_realms, grow_lands
from mobstiq.games.crazy_eights import CrazyEights
from mobstiq.games.dots import HORIZONTAL, Dots, box_edges
from mobstiq.games.liars_dice import REVEAL_SECONDS, LiarsDice
from mobstiq.games.memory import PAIRS, SHOW_SECONDS, Memory
from mobstiq.games.mines import COLUMNS, LAST_MULTIPLE as MINES_MULTIPLE, LIVES, MINE_POINTS, MINES, ROWS, STUN_SECONDS, Mines
from mobstiq.games.mystery import CARDS, MAX_LOG, NO, SHOW_SECONDS as CARD_SECONDS, STARTS, THINK_SECONDS, UNSURE, YES, Mystery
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


class TestConquest(GameTestCase):

    # Helper function to create a game with a small map - six lands in a row, that are two realms
    def create_row(self, owners, troops, count=2):
        game = create_game(Conquest, count)
        game.lands = [{'name': f'L{land}', 'shape': '', 'x': 0, 'y': 0} for land in range(6)]
        game.realms = [
            {'name': 'West', 'emoji': 'W', 'bonus': 2, 'lands': [0, 1, 2], 'shape': ''},
            {'name': 'East', 'emoji': 'E', 'bonus': 3, 'lands': [3, 4, 5], 'shape': ''}
        ]
        game.borders = [{land + step for step in (-1, 1) if 0 <= land + step < 6} for land in range(6)]
        game.owners = list(owners)
        game.troops = list(troops)
        game.scores = [0] * count
        game.start_turn()
        return game


    # Helper function to set what the dice are
    def roll(self, game, *dice):
        return unittest.mock.patch.object(game.rand, 'randint', side_effect=dice)


    def test_maps(self):
        for count, (land_count, _, _) in SIZES.items():
            for seed in range(6):
                with self.subTest(count=count, seed=seed):
                    game = create_game(Conquest, count, seed)
                    self.assertEqual(len(game.lands), land_count)
                    self.assertEqual({game.owners.count(seat) for seat in range(count)}, {land_count // count})

                    # Everywhere can be reached
                    reached = {0}
                    edge = [0]
                    while edge:
                        edge = [land for land in set().union(*(game.borders[land] for land in edge)) if land not in reached]
                        reached.update(edge)
                    self.assertEqual(len(reached), land_count)
                    for land, borders in enumerate(game.borders):
                        self.assertNotIn(land, borders)
                        self.assertTrue(all(land in game.borders[other] for other in borders))

                    # Each land is in a realm, and no one starts with one
                    self.assertListEqual(sorted(land for realm in game.realms for land in realm['lands']), list(range(land_count)))
                    self.assertEqual(len({land['name'] for land in game.lands}), land_count)
                    self.assertFalse([realm for realm in game.realms if game.get_realm_owner(realm) is not None])

                    # A land's troops are on it
                    for land in game.lands:
                        self.assertRegex(land['shape'], r'^(M\d+ \d+(L\d+ \d+)+Z)+$')
                        self.assertTrue(game.box[0] < land['x'] < game.box[0] + game.box[2])
                        self.assertTrue(game.box[1] < land['y'] < game.box[1] + game.box[3])


    def test_maps_again(self):
        # Try again if there's no room to grow, or if some lands can't be in a realm
        rand = random.Random(1)
        with unittest.mock.patch('mobstiq.games.conquest_map.LAND_PART', new=1.6):
            self.assertIsNone(grow_lands(30, rand))
        self.assertIsNone(group_realms([{1}, {0}], rand))
        grows, groups = [None, *[grow_lands] * 9], [None, *[group_realms] * 9]

        def call_next(functions, *args):
            function = functions.pop(0)
            return None if function is None else function(*args)

        with unittest.mock.patch('mobstiq.games.conquest_map.grow_lands', new=functools.partial(call_next, grows)), \
             unittest.mock.patch('mobstiq.games.conquest_map.group_realms', new=functools.partial(call_next, groups)):
            self.assertEqual(len(create_map(20, random.Random(2))[1]), 20)
        self.assertLess(len(grows), 9)
        self.assertLess(len(groups), 9)


    def test_odds(self):
        # These are well known
        self.assertAlmostEqual(get_losses(1, 1)[0], 15 / 36)
        self.assertAlmostEqual(get_losses(3, 2)[0], 2890 / 7776)
        self.assertAlmostEqual(get_losses(3, 2)[2], 2275 / 7776)
        self.assertEqual(count_losses([3, 6, 1], [5, 3]), 1)
        self.assertTupleEqual(get_odds(5, 0), (1, 5, 0))
        self.assertTupleEqual(get_odds(1, 3), (0, 1, 3))
        self.assertAlmostEqual(get_odds(2, 1)[0], 15 / 36)
        self.assertGreater(get_odds(12, 5)[0], 0.85)


    def test_turn(self):
        game = self.create_row([0, 0, 0, 1, 1, 0], [2, 1, 3, 1, 4, 1])

        # Four lands and a realm
        self.assertListEqual(game.scores, [6, 0])
        self.assertEqual(game.reserves, 5)
        self.assertListEqual(game.view(None)['incomes'], [(6, 5), (2, 3)])
        self.assert_invalid(game, 0, {'place': 3, 'count': 1})
        self.assert_invalid(game, 0, {'place': 2, 'count': 0})
        self.assert_invalid(game, 0, {'place': 2, 'count': 6})
        self.assert_invalid(game, 0, {'done': True})
        self.assert_invalid(game, 1, {'place': 3, 'count': 1})
        game.play(0, {'place': 0, 'count': 1})
        self.assertNotIn('attacks', game.view(0))
        game.play(0, {'place': 2, 'count': 4})

        # Attack
        self.assertDictEqual(game.view(0)['attacks'], {'2': {'3': 100}})
        self.assertNotIn('attacks', game.view(1))
        for move in ({'from': 0, 'to': 1}, {'from': 2, 'to': 1}, {'from': 5, 'to': 4}, {'place': 2, 'count': 1}):
            self.assert_invalid(game, 0, move)
        with self.roll(game, 6, 2, 1, 6):
            game.play(0, {'from': 2, 'to': 3, 'all': False})
        self.assertListEqual(game.troops, [3, 1, 6, 1, 4, 1])
        self.assertDictEqual(
            game.battle, {'from': 2, 'to': 3, 'seats': [0, 1], 'dice': [[6, 2, 1], [6]], 'lost': [1, 0], 'taken': False}
        )
        with self.roll(game, 1, 1, 1, 6, 5, 2, 1, 4):
            game.play(0, {'from': 2, 'to': 3, 'all': True})
        self.assertListEqual(game.troops, [3, 1, 1, 4, 4, 1])
        self.assertListEqual(game.owners, [0, 0, 0, 0, 1, 0])
        self.assertListEqual(game.battle['lost'], [1, 1])
        self.assertTrue(game.battle['taken'])
        game.play(0, {'done': True})

        # Move
        self.assertDictEqual(game.view(0)['moves'], {'0': [1, 2, 3], '3': [0, 1, 2]})
        for move in ({'from': 0, 'to': 3, 'count': 3}, {'from': 0, 'to': 3, 'count': 0}, {'from': 3, 'to': 5, 'count': 1}):
            self.assert_invalid(game, 0, move)
        game.play(0, {'from': 0, 'to': 3, 'count': 2})
        self.assertListEqual(game.troops, [1, 1, 1, 6, 4, 1])
        self.assertListEqual(game.stars, [1, 0])
        self.assertListEqual(game.waiting(), [1])
        self.assertListEqual(game.scores, [6, 1])


    def test_realm(self):
        game = self.create_row([0, 0, 1, 1, 1, 1], [1, 9, 1, 1, 1, 1])
        game.play(0, {'place': 0, 'count': 3})
        with self.roll(game, 6, 6, 6, 1):
            game.play(0, {'from': 1, 'to': 2, 'all': True})
        self.assertEqual(game.events[-1]['say'], 'P0 rules West!')

        # That's enough lands for a turn
        for land in (3, 4):
            with self.roll(game, 6, 6, 6, 1):
                game.play(0, {'from': land - 1, 'to': land, 'all': True})
        self.assertEqual(game.phase, 'move')
        self.assertDictEqual(game.get_attacks(), {})


    def test_auto(self):
        # There's nothing to attack with, and nothing to move
        game = self.create_row([0, 1, 1, 1, 1, 0], [1, 9, 9, 9, 9, 1])
        with unittest.mock.patch.object(game, 'get_attacks', return_value={}):
            game.play(0, {'place': 0, 'count': 3})
        self.assertListEqual(game.waiting(), [1])
        self.assertListEqual(game.stars, [0, 0])


    def test_stars(self):
        game = self.create_row([0, 1, 1, 1, 1, 1], [1] * 6)
        self.assertEqual(game.reserves, 3)
        for trades, troops in ((0, 4), (1, 6), (9, 15)):
            game.stars = [STARS, 1]
            game.trades = trades
            game.start_turn()
            self.assertEqual(game.reserves, 3 + troops)
            self.assertListEqual(game.stars, [0, 1])


    def test_rebels(self):
        # The third player's last land is taken
        game = self.create_row([0, 1, 1, 1, 0, 2], [1, 1, 5, 2, 9, 1], 3)
        game.play(0, {'place': 0, 'count': 3})
        with self.roll(game, 6, 6, 6, 1):
            game.play(0, {'from': 4, 'to': 5, 'all': True})
        self.assertEqual(game.events[-1]['say'], 'P2 has nowhere left to go!')
        game.play(0, {'done': True})
        game.play(0, {'done': True})
        game.play(1, {'place': 2, 'count': 3})
        game.play(1, {'done': True})
        game.play(1, {'done': True})

        # They come back in the weakest land of the player with the most
        self.assertEqual(game.events[-1]['say'], "P2's rebels rise up in L4!")
        self.assertListEqual(game.owners, [0, 1, 1, 1, 2, 0])
        self.assertEqual(game.troops[4], REBELS)
        self.assertListEqual(game.waiting(), [2])


    def test_win(self):
        game = self.create_row([0, 0, 1, 1, 1, 1], [1, 1, 9, 9, 9, 9])
        game.scores = [0, game.goal - 7]
        game.play(0, {'place': 0, 'count': 3})
        game.play(0, {'done': True})
        self.assertListEqual(game.winners, [1])
        self.assertNotIn('attacks', game.view(1))


    def test_leave(self):
        # No one rules the lands of a player that left
        game = self.create_row([0, 1, 1, 0, 2, 2], [4, 1, 1, 1, 1, 1], 3)
        game.leave(2)
        self.assertListEqual(game.waiting(), [0])
        self.assertListEqual(game.owners, [0, 1, 1, 0, None, None])
        game.play(0, {'place': 3, 'count': 3})
        with self.roll(game, 6, 6, 6, 1):
            game.play(0, {'from': 3, 'to': 4, 'all': True})
        self.assertListEqual(game.battle['seats'], [0, None])
        self.assertEqual(game.owners[4], 0)

        # The current player leaves
        game = self.create_row([0, 1, 1, 0, 2, 2], [4, 1, 1, 1, 1, 1], 3)
        game.leave(0)
        self.assertListEqual(game.waiting(), [1])
        self.assertEqual(game.reserves, 3)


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
        self.assertEqual(game.status(0), 'Who was right?')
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
            'dice': [[], []], 'held': [[], []], 'last': [{'category': 'fullHouse', 'score': 25}, None]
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
        self.assertEqual(game.summary, 'With 170 points')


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
        self.assertEqual(game.status(0), 'Not a match')
        self.assertListEqual(game.waiting(), [])
        game.advance(SHOW_SECONDS)
        self.assertListEqual(game.view(None)['cards'][:5], [0, 0, None, None, None])
        self.assertEqual(game.turn, 1)

        # Find the rest
        for card in range(2, 2 * PAIRS):
            self.assertIsNone(game.winners)
            game.play(1, {'card': card})
        self.assertListEqual(game.winners, [1])
        self.assertEqual(game.summary, 'With 14 pairs')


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
        self.assertEqual(game.status(0), '17 mines left')
        game.play(0, {'flag': 3})
        self.assertEqual(game.status(1), '16 mines left')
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
        self.assertEqual(game.status(0), '16 mines left')
        game.play(0, {'dig': 1})


    def test_fields(self):
        # Each square that's left is worth a point, but one dig is only worth so many
        game = self.create_field(2)
        game.play(0, {'dig': 17})
        self.assertListEqual(game.scores, [1, 0])
        self.assertEqual(game.view(0)['cells'][17], 3)
        self.assertFalse(game.view(0)['looking'])
        game.play(1, {'dig': 107})
        self.assertListEqual(game.scores, [1, 5])

        # Everyone looks at the field that they cleared, until they've had enough
        view = game.view(0)
        self.assertTrue(view['looking'])
        self.assertListEqual([view['cells'][0], view['cells'][17]], ['mine', 3])
        self.assertEqual(game.events[-1]['say'], 'All clear!')
        self.assertEqual(game.status(0), 'Take a look!')
        self.assertIn('Tap Next', game.state(None)['prompt'])
        self.assertNotIn('prompt', game.state(0))
        self.assert_invalid(game, 0, {'dig': 1})
        self.assert_invalid(game, 0, {'flag': 1})
        game.play(0, {'next': True})
        self.assert_invalid(game, 0, {'next': True})
        self.assertEqual(game.status(0), 'Waiting for 1…')
        self.assertListEqual(game.waiting(), [1])
        self.assertEqual(game.round, 1)
        game.play(1, {'next': True})
        self.assertEqual(game.round, 2)
        self.assertListEqual(game.view(0)['cells'], [None] * (COLUMNS * ROWS))

        # The last field is worth more
        game.mines = set(range(MINES))
        game.play(1, {'dig': 107})
        self.assertIsNone(game.winners)
        game.play(1, {'dig': 17})
        self.assertListEqual(game.scores, [1, 5 + MINES_MULTIPLE * (5 + 1)])
        self.assertListEqual(game.winners, [1])
        self.assertEqual(game.summary, 'With 23 points')
        self.assertEqual(game.view(0)['cells'][0], 'mine')


    def test_look(self):
        # A player that doesn't say that they're done looking doesn't keep the others waiting for long
        game = self.create_field(3)
        game.play(0, {'dig': 17})
        game.play(0, {'dig': 107})
        game.play(1, {'next': True})
        game.advance(LOOK_SECONDS - 1)
        self.assertEqual(game.round, 1)
        game.advance(LOOK_SECONDS)
        self.assertEqual(game.round, 2)
        self.assertListEqual(game.waiting(), [])
        self.assertEqual(game.events[-1]['say'], 'Field 2')
        self.assert_invalid(game, 0, {'next': True})


    def test_solo(self):
        game = self.create_field(1)
        self.assertEqual(game.status(0), '17 mines left')
        for cell in range(LIVES):
            self.assertIsNone(game.winners)
            self.assertEqual(game.view(0)['lives'], LIVES - cell)
            game.play(0, {'dig': cell})
        self.assertListEqual(game.winners, [])
        self.assertEqual(game.summary, 'Boom! Out of lives.')


class TestMystery(GameTestCase):

    # Helper function to create a game with three detectives, where everyone's cards are known
    def create_case(self):
        game = create_game(Mystery, 3)
        game.secret = [0, 6, 12]
        game.hands = [[1, 2, 7, 13, 14], [3, 8, 9, 15, 16], [4, 5, 10, 17, 18]]
        game.public = [11, 19]
        game.known = [[game.get_first_marks(seat, card) for card in range(CARDS)] for seat in range(3)]
        return game


    def test_deal(self):
        for count, public in ((3, 2), (4, 1), (5, 2), (6, 5)):
            with self.subTest(count=count):
                game = create_game(Mystery, count)
                self.assertEqual(len(game.public), public)
                self.assertEqual({len(hand) for hand in game.hands}, {(17 - public) // count})
                self.assertListEqual(sorted(sum(game.hands, game.secret + game.public)), list(range(CARDS)))
                self.assertEqual(len(set(game.cards)), CARDS)
                self.assertListEqual([card >= start for card, start in zip(game.secret, STARTS)], [True] * 3)
        self.assertNotIn('secret', game.view(None))
        self.assertNotIn('known', game.view(None))


    def test_first_marks(self):
        game = self.create_case()
        self.assertListEqual(game.view(0)['known'][1], [YES, NO, NO])
        self.assertListEqual(game.view(0)['known'][3], [NO, UNSURE, UNSURE])
        self.assertListEqual(game.view(0)['known'][11], [NO, NO, NO])
        self.assertListEqual(game.view(0)['hand'], [1, 2, 7, 13, 14])


    def test_ask(self):
        game = self.create_case()
        for ask in (None, 1, [0, 6], [6, 0, 12], [0, 6, 20], [0, 6, '12'], [0, 6, 12.0]):
            self.assert_invalid(game, 0, {'ask': ask})
        self.assert_invalid(game, 1, {'ask': [0, 6, 12]})

        # The third detective has only one of them
        game.play(0, {'ask': [4, 6, 12]})
        self.assertDictEqual(game.log[-1], {'asker': 0, 'cards': [4, 6, 12], 'cannot': [1], 'shower': 2, 'card': 4})
        self.assertListEqual([game.view(seat)['log'][-1]['card'] for seat in (0, 1, 2, None)], [4, None, 4, None])
        self.assertListEqual(game.known[0][4], [NO, NO, YES])

        # Everyone knows that the second doesn't have them
        self.assertListEqual([game.known[seat][4][1] for seat in range(3)], [NO] * 3)
        self.assertListEqual(game.known[2][12], [UNSURE, NO, NO])

        # Next
        self.assertEqual(game.phase, 'think')
        self.assert_invalid(game, 0, {'ask': [0, 6, 12]})
        self.assert_invalid(game, 1, {'done': True})
        game.play(0, {'done': True})
        self.assertListEqual(game.waiting(), [1])


    def test_show(self):
        # The second detective has two of them
        game = self.create_case()
        game.play(0, {'ask': [3, 8, 12]})
        self.assertListEqual(game.waiting(), [1])
        self.assertListEqual(game.view(1)['shows'], [3, 8])
        self.assertNotIn('shows', game.view(0))
        self.assert_invalid(game, 0, {'show': 3})
        self.assertIn('P1 has at least one', game.state(None)['prompt'])
        self.assert_invalid(game, 1, {'show': 12})
        self.assert_invalid(game, 1, {'done': True})
        game.play(1, {'show': 8})
        self.assertListEqual(game.known[0][8], [NO, YES, NO])
        self.assertListEqual(game.waiting(), [0])


    def test_no_one(self):
        # No one has any of them - but for the detective that asked
        game = self.create_case()
        game.play(0, {'ask': [0, 7, 12]})
        self.assertDictEqual(game.log[-1], {'asker': 0, 'cards': [0, 7, 12], 'cannot': [1, 2], 'shower': None, 'card': None})
        self.assertListEqual(game.known[0][0], [NO] * 3)
        self.assertListEqual(game.waiting(), [0])


    def test_timeout(self):
        game = self.create_case()
        game.play(0, {'ask': [3, 8, 12]})
        game.advance(CARD_SECONDS)
        self.assertIn(game.log[-1]['card'], (3, 8))
        self.assertListEqual(game.waiting(), [0])
        game.advance(CARD_SECONDS + THINK_SECONDS)
        self.assertListEqual(game.waiting(), [1])
        self.assertIsNone(game.alarm)


    def test_log(self):
        game = self.create_case()
        for _ in range(MAX_LOG + 3):
            game.play(game.turn, {'ask': [0, 6, 12]})
            game.play(game.turn, {'done': True})
        self.assertEqual(len(game.view(None)['log']), MAX_LOG)


    def test_note(self):
        # Any time, about anything that they aren't sure of
        game = self.create_case()
        for mark in (NO, YES, UNSURE):
            game.play(1, {'note': 0, 'seat': 2})
            self.assertEqual(game.view(1)['notes'][0][2], mark)
        self.assertEqual(game.view(0)['notes'][0][2], UNSURE)
        self.assert_invalid(game, 1, {'note': 3, 'seat': 2})
        self.assert_invalid(game, 1, {'note': 0, 'seat': 3})
        self.assert_invalid(game, 1, {'note': CARDS, 'seat': 2})


    def test_accuse(self):
        game = self.create_case()
        self.assert_invalid(game, 0, {'accuse': [0, 6]})
        game.play(0, {'accuse': [0, 6, 13]})
        self.assertIsNone(game.winners)
        self.assertDictEqual(game.view(None)['log'][-1], {'asker': 0, 'cards': [0, 6, 13], 'wrong': True})
        self.assertListEqual(game.view(None)['misses'], [2, 0, 0])

        # They miss two turns
        turns = []
        for _ in range(6):
            turns.append(game.turn)
            game.play(game.turn, {'ask': [0, 6, 12]})
            game.play(game.turn, {'done': True})
        self.assertListEqual(turns, [1, 2, 1, 2, 1, 2])
        self.assertListEqual(game.waiting(), [0])

        # After a question, too
        game.play(0, {'ask': [0, 6, 12]})
        game.play(0, {'accuse': [0, 6, 12]})
        self.assertListEqual(game.winners, [0])
        self.assertTrue(game.summary.startswith(f'It was {game.cards[0][1]}, in the {game.cards[12][1]}, with the {game.cards[6][1]} - '))
        self.assertListEqual(game.view(None)['secret'], [0, 6, 12])


    def test_leave(self):
        # A detective that left still shows their cards
        game = self.create_case()
        game.leave(1)
        game.play(0, {'ask': [3, 8, 12]})
        self.assertEqual(game.log[-1]['shower'], 1)
        self.assertEqual(game.log[-1]['card'], 3)
        self.assertListEqual(game.waiting(), [0])
        game.leave(0)
        self.assertListEqual(game.winners, [2])

        # It's their turn, or they're choosing a card
        game = self.create_case()
        game.leave(0)
        self.assertListEqual(game.waiting(), [1])
        self.assertIsNone(game.winners)
        game = self.create_case()
        game.play(0, {'ask': [3, 8, 12]})
        game.leave(1)
        self.assertEqual(game.log[-1]['card'], 3)
        self.assertListEqual(game.waiting(), [0])
        game = self.create_case()
        game.play(0, {'ask': [3, 8, 12]})
        game.leave(2)
        self.assertListEqual(game.waiting(), [1])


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
        self.assertEqual(game.status(None), 'Slide!')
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
            'round': 1, 'rounds': ROUNDS, 'multiple': 1, 'guessing': True, 'word': None, 'guesses': [{'word': 'PAPER', 'marks': 'yygyx'}]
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
        self.assertEqual(game.phase, 'look')
        self.assertEqual(game.view(0)['word'], 'APPLE')
        self.assertEqual(game.status(0), 'Take a look!')
        self.assertIn('Tap Next', game.state(None)['prompt'])
        self.assertNotIn('prompt', game.state(0))
        self.assert_invalid(game, 0, {'word': 'ghost'})

        # The next word starts once everyone has had a look
        for seat in range(3):
            self.assertEqual(game.round, 1)
            game.play(seat, {'next': True})
        self.assertEqual(game.round, 2)
        self.assertListEqual(game.waiting(), [0, 1, 2])
        self.assertIsNone(game.view(0)['word'])


    def test_solo(self):
        # A player that's alone can look for as long as they like
        game = create_game(WordRace, 1)
        game.play(0, {'word': game.words[0]})
        game.advance(1000)
        self.assertEqual(game.phase, 'look')
        self.assertIsNone(game.deadline)
        game.play(0, {'next': True})
        self.assertEqual(game.round, 2)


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
            game.advance(game.now + LOOK_SECONDS)
        self.assertListEqual(game.winners, [1])
        self.assertListEqual(game.scores, [0, LAST_MULTIPLE * (WORD_POINTS + GUESS_POINTS * (GUESSES - 1) + FIRST_POINTS)])
