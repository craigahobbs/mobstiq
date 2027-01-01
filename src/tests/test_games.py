# Licensed under the MIT License
# https://github.com/craigahobbs/mobstiq/blob/main/LICENSE

import importlib.resources
import json
import os
import random
import unittest

from schema_markdown import validate_type

from mobstiq.app import MOBSTIQ_TYPES
from mobstiq.computers import COMPUTERS
from mobstiq.game import InvalidMove
from mobstiq.games import GAMES

from .fun import Simulation, get_skills
from .util import create_game, game_state


# The names and values of the junk moves - the names are those of the games' moves
JUNK_NAMES = (
    'accuse', 'all', 'ask', 'bid', 'bingo', 'card', 'cell', 'choice', 'clear', 'color', 'column', 'count', 'dial', 'dig', 'done', 'draw',
    'edge', 'face', 'fib', 'flag', 'foot', 'from', 'gear', 'guess', 'hint', 'hold', 'home', 'hook', 'lever', 'liar', 'mirror', 'ms', 'next',
    'note', 'option', 'pad', 'part', 'pass', 'peg', 'pipe', 'pit', 'place', 'points', 'potion', 'promote', 'ready', 'roll', 'score',
    'scrap', 'seat', 'show', 'size', 'slide', 'step', 'suit', 'throw', 'to', 'turn', 'undo', 'vote', 'weight', 'word'
)
JUNK_VALUES = (
    None, True, False, -1, 0, 1, 2, 3, 5, 40, 63, 1000, 1.5, '', ' ', 'a', '8S', 'S', 'ones', 'zzzzz', [], [1, 2], ['a', 1], {}, {'a': 1},
    '🎉' * 50
)


class TestGames(unittest.TestCase):

    def test_info(self):
        for game_class in GAMES:
            with self.subTest(game=game_class.INFO['name']):
                validate_type(MOBSTIQ_TYPES, 'GameInfo', game_class.INFO)
                self.assertTrue(importlib.resources.files('mobstiq.static').joinpath(f'games/{game_class.INFO["name"]}.bare').is_file())
                self.assertEqual(game_class.INFO.get('computer', False), game_class.INFO['name'] in COMPUTERS)


    # The checks that are marked "(test)" in SKILL.md, the checklist for games, are in the tests below


    def test_teach(self):
        # Someone that's never played a game can tell what it's about, and what to do. What the screens say is short.
        with open(os.path.join(os.path.dirname(__file__), '..', '..', 'README.md'), encoding='utf-8') as fh_readme:
            readme = fh_readme.read()
        for game_class in GAMES:
            with self.subTest(game=game_class.INFO['name']):
                rules = game_class.INFO['rules']
                self.assertTrue(2 <= len(rules) <= 7)
                self.assertLessEqual(sum(map(len, rules)), 700)
                self.assertLessEqual(len(game_class.INFO['description']), 70)
                self.assertIn(game_class.INFO['description'], readme)

                # The rules say how to win, and what the last round is worth in the same words
                self.assertRegex(' '.join(rules), r'(?i)\bwin(s|ner)?\b')
                self.assertNotRegex(' '.join(rules), r'times as (much|many)')
                count = game_class.INFO['minPlayers']
                game = create_game(game_class, count)
                states = [game.state(seat) for seat in (None, *range(count))]
                if count > 1:
                    self.assertIn('prompt', states[0])
                self.assertTrue(any('prompt' in state or state['status'] for state in states[1:]))
                self.assertLessEqual(max(len(state.get('prompt', '')) for state in states), 110)


    def test_party(self):
        # There's a lot to play, however many players there are
        for count, games in ((1, 7), (2, 15), (4, 12), (8, 12), (12, 5)):
            choices = [game_class for game_class in GAMES if game_class.INFO['minPlayers'] <= count <= game_class.INFO['maxPlayers']]
            self.assertGreaterEqual(len(choices), games, count)


    def test_junk(self):
        # Play each game while phones send junk and players leave. Nothing crashes, and an invalid move never changes the game.
        for game_class in GAMES:
            for seed in range(3):
                with self.subTest(game=game_class.INFO['name'], seed=seed):
                    self.play_junk(game_class, seed)


    def play_junk(self, game_class, seed):
        rand = random.Random(seed)
        count = rand.randint(game_class.INFO['minPlayers'], min(12, game_class.INFO['maxPlayers']))
        simulation = Simulation(game_class, get_skills(count), seed, [rand.randrange(6) for _ in range(count)])
        game = simulation.game
        now = 0
        while game.winners is None:
            now += rand.uniform(10, 60)
            simulation.run(now)
            for _ in range(10):
                move = {rand.choice(JUNK_NAMES): rand.choice(JUNK_VALUES) for _ in range(rand.randrange(4))}
                before = game_state(game)
                try:
                    game.play(rand.randrange(count), move)
                except InvalidMove:
                    self.assertDictEqual(game_state(game), before)
            if game.winners is None and rand.random() < 0.2:
                simulation.leave(rand.choice(game.seats()))
            for seat in (None, *range(count)):
                state = game.state(seat)
                json.dumps(state)

                # Everyone always knows what's happening
                if game.winners is None and seat not in game.gone:
                    self.assertTrue(state['status'])
                self.assertLessEqual(len(state.get('prompt', '')), 110)
                self.assertEqual('round' in state['view'], 'multiple' in state['view'])
        self.assertIsNone(game.alarm)
        self.assertTrue(set(game.winners) <= set(range(count)))

        # The end says why they won
        self.assertTrue(game.summary)
        self.assertNotIn('prompt', game.state(None))


    def test_everyone_leaves(self):
        for game_class in GAMES:
            with self.subTest(game=game_class.INFO['name']):
                count = game_class.INFO['minPlayers']
                game = create_game(game_class, count)
                for seat in range(count):
                    game.leave(seat)
                    json.dumps(game.state(None))
                self.assertIsNotNone(game.winners)
