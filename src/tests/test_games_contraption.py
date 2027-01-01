# Licensed under the MIT License
# https://github.com/craigahobbs/mobstiq/blob/main/LICENSE

import json
import random
import re

from mobstiq.game import InvalidMove
from mobstiq.games.contraption import INVENTIONS, SIZES, STARS, Contraption
from mobstiq.games.contraption_parts import DIGITS, PARTS, SYMBOLS, Gears, Levers, Lock, Mirrors, Pipes, Scale, turn_pipe

from .util import GameTestCase, create_game


class TestParts(GameTestCase):

    def assert_invalid_moves(self, part, *moves):
        """Assert that moves are invalid, and that they don't change the part"""
        before = json.dumps(part.state)
        for move in moves:
            with self.assertRaises(InvalidMove):
                part.move(move)
            self.assertEqual(json.dumps(part.state), before)


    def test_create(self):
        # Every part that's made up can be solved, whatever's been done to it, and doesn't work until it is
        rand = random.Random(1)
        for kind, part_class in PARTS.items():
            for level in range(1, 9):
                for _ in range(6):
                    with self.subTest(kind=kind, level=level):
                        part = part_class(part_class.create(level, rand))
                        self.assertFalse(part.is_solved())
                        self.assertNotIn('solution', json.dumps(part.view()))

                        # A part is saved as JSON, and it's the same part
                        part = part_class(json.loads(json.dumps(part.state)))
                        self.mess_up(part, rand)
                        steps = 0
                        while not part.is_solved():
                            part.move(part.get_step())
                            steps += 1
                        self.assertLess(steps, 150)


    def mess_up(self, part, rand):
        """Do some random things, unless they solve it"""
        for _ in range(12):
            move = {
                'gears': lambda: {'gear': rand.randrange(len(part.state['gears'])), 'peg': rand.randrange(len(part.state['pegs']))},
                'pipes': lambda: {'pipe': rand.randrange(len(part.state['pipes']))},
                'levers': lambda: {'lever': rand.randrange(len(part.state['levers']))},
                'mirrors': lambda: {'mirror': rand.randrange(len(part.state['mirrors']))},
                'scale': lambda: {'weight': rand.randrange(len(part.state['weights'])), 'hook': rand.randrange(len(part.state['hooks']))},
                'lock': lambda: {'dial': rand.randrange(len(part.state['dials'])), 'turn': rand.choice((-1, 1))}
            }[part.KIND]()
            try:
                part.move(move)
            except InvalidMove:
                pass


    def test_gears(self):
        # The gears are in a row, so a gear at the middle turns the last one the same way as the first
        part = Gears({
            'pegs': [[30, 40], [30, 12], [44, 40]], 'gears': [[9, None], [9, None], [12, None]], 'ends': [[12, 40, 9], [48, 40, 9]],
            'direction': 1, 'solution': [0, None, None]
        })
        view = part.view()
        self.assertListEqual([turn for turn, _ in view['turns']], [1, 0, 0, 0, 0])
        self.assertListEqual([gear['fits'] for gear in view['gears']], [[0, 1], [0, 1], [1]])
        self.assertEqual(view['wrong'], False)
        self.assertDictEqual(part.get_step(), {'gear': 0, 'peg': 0})
        self.assert_invalid_moves(part, {}, {'gear': 3}, {'gear': 0}, {'gear': 0, 'peg': 3}, {'gear': 0, 'peg': 2}, {'gear': 2, 'peg': 0})

        # A gear that's not needed is only in the way. Gears of the same size are the same.
        part.move({'gear': 2, 'peg': 1})
        self.assertDictEqual(part.get_step(), {'gear': 2})
        part.move({'gear': 2})
        part.move({'gear': 1, 'peg': 0})
        self.assertTrue(part.is_solved())
        self.assertListEqual([turn for turn, _ in part.view()['turns']], [1, 1, 0, -1, 0])
        self.assert_invalid_moves(part, {'gear': 0, 'peg': 0})

        # It can turn the wrong way
        part.state['direction'] = -1
        self.assertFalse(part.is_solved())
        self.assertEqual(part.view()['wrong'], True)


    def test_gears_jam(self):
        # Three gears that all touch each other can't turn
        part = Gears({
            'pegs': [[30, 40], [21, 55.6]], 'gears': [[9, 0], [9, 1]], 'ends': [[12, 40, 9], [48, 40, 9]], 'direction': 1,
            'solution': [0, None]
        })
        self.assertIsNone(part.get_turns())
        self.assertFalse(part.is_solved())
        self.assertIsNone(part.view()['turns'])
        self.assertEqual(part.view()['wrong'], False)
        part.move(part.get_step())
        self.assertTrue(part.is_solved())


    def test_pipes(self):
        self.assertListEqual([turn_pipe(pipe) for pipe in (1, 8, 5, 9, 14)], [2, 1, 10, 3, 13])

        # The steam comes in at the left, goes right, and then down
        part = Pipes({'rows': 2, 'columns': 2, 'source': 0, 'pipes': [10, 6, 2, 9], 'stuck': [2], 'solution': [10, 12, 2, 9]})
        self.assertListEqual(part.view()['steam'], [0])
        self.assertDictEqual(part.get_step(), {'pipe': 1})
        self.assert_invalid_moves(part, {}, {'pipe': 4}, {'pipe': 2})
        part.move({'pipe': 1})
        self.assertListEqual(part.view()['steam'], [0, 1, 2, 3])
        self.assertTrue(part.is_solved())
        part.move({'pipe': 0})
        self.assertListEqual(part.view()['steam'], [])


    def test_levers(self):
        part = Levers({'links': [[0], [0, 1], [1, 2]], 'bolts': [1, 0, 1], 'levers': [0, 0, 0], 'left': [0, 1], 'pulled': []})
        self.assertListEqual(part.view()['links'], [None, None, None])
        self.assert_invalid_moves(part, {}, {'lever': 3})

        # What a lever does is known once it's been pulled
        part.move({'lever': 2})
        self.assertDictEqual(part.view(), {'bolts': [1, 1, 0], 'levers': [0, 0, 1], 'links': [None, None, [1, 2]]})
        part.move({'lever': 2})
        self.assertDictEqual(part.view(), {'bolts': [1, 0, 1], 'levers': [0, 0, 0], 'links': [None, None, [1, 2]]})
        part.move(part.get_step())
        part.move(part.get_step())
        self.assertTrue(part.is_solved())


    def test_mirrors(self):
        # The light comes in at the left of the first row, and the mirror sends it down, or up
        part = Mirrors({
            'rows': 3, 'columns': 3, 'row': 0, 'mirrors': [None, 0, None, None, None, None, None, None, None],
            'crystals': [4, 7], 'walls': [], 'solution': [None, 1, None, None, None, None, None, None, None]
        })
        self.assertListEqual(part.view()['light'], [[0, 0.5], [1.5, 0.5], [1.5, 0]])
        self.assertListEqual(part.view()['lit'], [])
        self.assert_invalid_moves(part, {}, {'mirror': 9}, {'mirror': 0})
        self.assertDictEqual(part.get_step(), {'mirror': 1})
        part.move({'mirror': 1})
        self.assertListEqual(part.view()['light'], [[0, 0.5], [1.5, 0.5], [1.5, 3]])
        self.assertListEqual(part.view()['lit'], [4, 7])
        self.assertTrue(part.is_solved())

        # A wall stops it
        part.state['walls'] = [7]
        self.assertListEqual(part.view()['light'], [[0, 0.5], [1.5, 0.5], [1.5, 2]])
        self.assertListEqual(part.view()['lit'], [4])
        self.assertFalse(part.is_solved())


    def test_scale(self):
        part = Scale({
            'size': 2, 'fixed': [3, -2], 'hooks': [-1, 1, 2], 'weights': [[4, None], [1, None]], 'solution': [1, 2]
        })
        self.assertEqual(part.view()['pull'], -6)
        self.assert_invalid_moves(part, {}, {'weight': 2, 'hook': 0}, {'weight': 0, 'hook': 3}, {'weight': 0})
        part.move({'weight': 0, 'hook': 0})
        self.assertEqual(part.view()['pull'], -10)
        self.assert_invalid_moves(part, {'weight': 1, 'hook': 0})
        self.assertDictEqual(part.get_step(), {'weight': 0})
        part.move({'weight': 0})
        for _ in range(2):
            self.assertFalse(part.is_solved())
            part.move(part.get_step())
        self.assertEqual(part.view()['pull'], 0)
        self.assertTrue(part.is_solved())


    def test_lock(self):
        part = Lock({'symbols': ['🌙', '⭐'], 'dials': [0, 0], 'clues': ['🌙 = 9', '⭐ = 2'], 'solution': [9, 2]})
        self.assertDictEqual(part.view(), {'symbols': ['🌙', '⭐'], 'dials': [0, 0]})
        self.assert_invalid_moves(part, {}, {'dial': 0}, {'dial': 2, 'turn': 1}, {'dial': 0, 'turn': 2})

        # The hint turns the dial the short way
        self.assertDictEqual(part.get_step(), {'dial': 0, 'turn': -1})
        part.move({'dial': 0, 'turn': -1})
        self.assertListEqual(part.state['dials'], [9, 0])
        self.assertDictEqual(part.get_step(), {'dial': 1, 'turn': 1})


    def test_lock_clues(self):
        # The clues are enough to get every digit, and they're right
        rand = random.Random(3)
        for level in range(1, 9):
            for count in range(2, 6):
                state = Lock.create(level, rand, count)
                digits = {}
                clues = [clue.split(' = ') for clue in state['clues']]
                self.assertCountEqual([symbol for symbol, _ in clues], state['symbols'])
                for _ in range(count):
                    for symbol, text in clues:
                        text = re.sub('|'.join(SYMBOLS), lambda match, digits=digits: str(digits.get(match[0], '?')), text)
                        if '?' not in text:
                            first, *rest = text.split()
                            digits[symbol] = int(first) + (int(rest[1]) * (1 if rest[0] == '+' else -1) if rest else 0)
                self.assertListEqual([digits[symbol] for symbol in state['symbols']], state['solution'])
                self.assertEqual(len(set(state['solution'])), count)
                self.assertTrue(all(0 < digit <= DIGITS for digit in state['solution']))


class TestContraption(GameTestCase):

    def solve(self, game, *indexes):
        """Get parts to work"""
        for index in indexes:
            while not game.parts[index].is_solved():
                game.play(0, {'part': index, **game.parts[index].get_step()})


    def test_machine(self):
        game = create_game(Contraption, 2)
        self.assertEqual(game.status(None), f'⭐ 0 of {STARS}')
        self.assertListEqual(game.waiting(), [0, 1])
        view = game.view(None)
        self.assertEqual(view['phase'], 'workshop')
        self.assertListEqual([size['name'] for size in view['sizes']], ['Small', 'Medium', 'Big', 'Ridiculous'])
        self.assertListEqual([size['parts'] for size in view['sizes']], [3, 4, 5, 6])
        self.assert_invalid(game, 0, {'part': 0})
        self.assert_invalid(game, 0, {'size': 4})
        self.assertNotIn('prompt', game.state(None))

        # The lock can't be opened until everything else works, and no one knows what the machine does
        game.play(1, {'size': 1})
        self.assertEqual(game.status(0), '0 of 4 parts work')
        self.assertIn('Every part is a puzzle', game.state(None)['prompt'])
        self.assertNotIn('prompt', game.state(0))
        view = game.view(0)
        self.assertNotIn('invention', view)
        self.assertListEqual([part['open'] for part in view['parts']], [True, True, True, False])
        self.assertEqual(view['parts'][-1]['kind'], 'lock')
        self.assertEqual(len({part['kind'] for part in view['parts']}), 4)
        self.assertListEqual([part['clue'] for part in view['parts']], [None] * 4)
        self.assert_invalid(game, 0, {'part': 3, 'dial': 0, 'turn': 1})
        self.assert_invalid(game, 0, {'part': 4})
        self.assert_invalid(game, 0, {'size': 1})

        # A part that works has a clue, and it's done
        self.solve(game, 1)
        view = game.view(0)
        self.assertListEqual([part['works'] for part in view['parts']], [False, True, False, False])
        self.assertEqual(view['parts'][1]['clue'], game.parts[-1].state['clues'][1])
        self.assertEqual(view['parts'][1]['worker'], 0)

        # Its player stays there until they go to the next one
        self.assertListEqual([game.view(seat)['place'] for seat in (0, 1, None)], [1, None, None])
        self.assert_invalid(game, 0, {'part': 1, 'hint': True})
        self.assertEqual(game.events[-1]['say'], 'That works!')

        # The machine works
        self.solve(game, 0, 2, 3)
        self.assertEqual(game.stars, 2)
        view = game.view(None)
        self.assertEqual(view['phase'], 'done')
        self.assertIn(view['invention'], INVENTIONS)
        self.assertListEqual(view['shelf'], [view['invention'][0]])
        self.assertEqual(game.events[-1]['say'], view['invention'][1])
        self.assert_invalid(game, 0, {})
        self.assert_invalid(game, 0, {'part': 0})
        game.play(1, {'next': True})
        self.assertEqual(game.phase, 'workshop')


    def test_kinds(self):
        # The next machine has the parts that this one doesn't
        game = create_game(Contraption, 1)
        for _ in range(10):
            before = {part.KIND for part in game.parts}
            game.play(0, {'size': 0})
            kinds = {part.KIND for part in game.parts}
            self.assertEqual(kinds & before, {'lock'} & before)
            game.play(0, {'scrap': True})
            self.assertEqual(game.phase, 'workshop')


    def test_hint(self):
        game = create_game(Contraption, 1)
        game.play(0, {'size': 0})
        game.play(0, {'part': 0, 'hint': True})
        step = game.view(0)['parts'][0]['step']
        self.assertDictEqual(step, game.parts[0].get_step())
        self.assert_invalid(game, 0, {'part': 0, 'hint': True})
        self.assert_invalid(game, 0, {'part': 2, 'hint': True})

        # It's there until the part changes
        game.play(0, {'part': 0, **step})
        self.assertIsNone(game.view(0)['parts'][0]['step'])
        self.assertEqual(game.hint_count, 1)


    def test_win(self):
        for hint_count, text in ((0, '1 machine and no hints at all!'), (1, '1 machine and 1 hint!'), (2, '1 machine and 2 hints!')):
            game = create_game(Contraption, 3)
            game.stars = STARS - SIZES[0][3]
            game.hint_count = hint_count
            game.play(0, {'size': 0})
            self.solve(game, 0, 1, 2)
            self.assertListEqual(game.winners, [0, 1, 2])
            self.assertTrue(game.summary.endswith(text), game.summary)
            self.assertDictEqual(game.events[-1], {'id': game.events[-1]['id'], 'sound': 'success', 'say': game.summary})
        game = create_game(Contraption, 1)
        game.shelf = [0]
        game.stars = STARS
        game.play(0, {'size': 0})
        self.assertNotEqual(game.machine['invention'], 0)
        self.solve(game, 0, 1, 2)
        self.assertIn('with 2 machines and', game.summary)


    def test_save(self):
        game = create_game(Contraption, 1)
        self.assertEqual(Contraption.describe(game.save()), f'0 of {STARS} stars')
        game.play(0, {'size': 3})
        self.solve(game, 0)
        save = json.loads(json.dumps(game.save()))
        self.assertEqual(Contraption.describe(save), f'0 of {STARS} stars, and a ridiculous machine to finish')
        other = create_game(Contraption, 1, seed=9)
        other.load(save)
        self.assertDictEqual(
            json.loads(json.dumps(other.view(0))), json.loads(json.dumps({
                **game.view(0), 'number': 0, 'place': None, 'parts': [{**part, 'worker': None} for part in game.view(0)['parts']]
            }))
        )

        # What's saved doesn't change with the game
        self.solve(other, 1)
        self.assertNotEqual(other.save(), save)
        self.assertDictEqual(json.loads(json.dumps(game.save())), save)

        # In the workshop, there's no machine to load
        fresh = create_game(Contraption, 1)
        game.load(fresh.save())
        self.assertListEqual(game.parts, [])
        self.assertIsNone(Contraption.describe({'version': 0}))
