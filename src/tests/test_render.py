# Licensed under the MIT License
# https://github.com/craigahobbs/mobstiq/blob/main/LICENSE

import copy
from functools import partial
import json
import os
import random
import unittest

from bare_script import barescript_parse_script, execute_script, fetch_read_only, url_file_relative

import mobstiq
from mobstiq.computers import COMPUTERS
from mobstiq.game import InvalidMove
from mobstiq.games import GAMES

from .fun import Simulation, get_skills


# The games whose phones have controls that aren't always a legal move - e.g., you can run a red light, or walk into a tree
MISTAKES = ('adventure', 'bingo', 'derby', 'snakes', 'twenty48')


# The arguments that MarkdownUp adds to a click on an SVG image. A handler must ignore them.
CLICK_ARGS = [14, 7, 30, 30]


class TestRender(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        # Run the front-end, but not its main function
        path = os.path.join(os.path.dirname(mobstiq.__file__), 'static', 'test.bare')
        cls.logs = []
        cls.globals = {}
        cls.options = {
            'debug': True, 'fetchFn': fetch_read_only, 'globals': cls.globals, 'logFn': cls.logs.append,
            'urlFn': partial(url_file_relative, path)
        }
        execute_script(
            barescript_parse_script("include <markdownUp.bare>\ninclude <elementModel.bare>\ninclude 'mobstiq.bare'"), cls.options
        )


    def call(self, name, *args):
        """Call a front-end function"""
        return self.globals[name](list(args), self.options)


    def test_games(self):
        # Play each game, and render what's on the main screen and the players' phones along the way
        for game_class in GAMES:
            low, high = game_class.INFO['minPlayers'], game_class.INFO['maxPlayers']
            for seed, count in enumerate(sorted({low, min(high, low + 2), min(high, 9)})):
                with self.subTest(game=game_class.INFO['name'], count=count):
                    self.play(game_class, count, seed)


    def play(self, game_class, count, seed):
        whole = Simulation(game_class, get_skills(count), seed, [0] * count)
        whole.run()
        simulation = Simulation(game_class, get_skills(count), seed, [0] * count)
        rand = random.Random(seed)
        for part in (0, 0.05, 0.2, 0.4, 0.6, 0.8, 0.95, None):
            if part is None:
                simulation.run()
            else:
                simulation.run(part * whole.game.now)

            # A player leaves
            if part == 0.6 and count > game_class.INFO['minPlayers']:
                simulation.leave(count - 1)
            self.render(game_class, simulation.game, None, {}, rand)
            for seat in {0, count - 1, *simulation.game.waiting()[:1]}:
                self.render(game_class, simulation.game, seat, {}, rand)
        self.assertIsNotNone(simulation.game.winners)


    def render(self, game_class, game, seat, local, rand, depth=0):
        """Render a screen, and try some of its controls"""
        is_playing = seat is not None and seat not in game.gone and game.winners is None
        moves = []
        locals_ = []
        players = [{'name': name, 'avatar': '🦊', 'here': True, 'gone': other in game.gone} for other, name in enumerate(game.names)]
        front_end_game = {
            'id': 1,
            'name': game_class.INFO['name'],
            'phase': 'play' if game.winners is None else 'over',
            'players': players,
            **json.loads(json.dumps(game.state(seat))),
            'info': game_class.INFO,
            'now': round(1000 * game.now),
            'local': local,
            'localFn': lambda args, _: locals_.append(args[:2]),
            **({'seat': seat} if seat is not None else {}),
            **({'moveFn': lambda args, _: moves.append(args[0])} if is_playing else {})
        }
        self.logs.clear()
        elements = self.call('mobstiqRenderGame', front_end_game)
        if elements is None:
            # Only a phone can have nothing to show, and only once the game is over
            self.assertTrue(seat is not None and game.winners is not None)
        else:
            self.assertIsNotNone(self.call('elementModelValidate', elements))
        self.assertListEqual(self.logs, [])

        # A hint is something that the player can see
        if is_playing and seat in game.waiting() and game_class.INFO.get('computer') and depth == 0:
            hint = COMPUTERS[game_class.INFO['name']](game, seat, 0, rand)
            hint_elements = self.call('mobstiqRenderGame', {**front_end_game, 'hint': hint})
            self.assertRegex(self.call('jsonStringify', hint_elements), r'"class":"[^"]* advice\b', hint)

        # A player that the game's waiting on has something to do. No one else can make a move that's not theirs to make.
        controls = list(find_controls(elements))
        if not is_playing:
            self.assertListEqual(controls, [])
        elif seat in game.waiting() and depth == 0:
            self.assertGreater(len(controls), 0)
        for event, control in rand.sample(controls, min(len(controls), 6)):
            self.press(event, control)
            self.assertListEqual(self.logs, [])
            self.assertEqual(len(moves) + len(locals_), 0 if event == 'keyup' else 1)
            if moves:
                move = json.loads(self.call('jsonStringify', moves.pop()))
                try:
                    copy.deepcopy(game).play(seat, move)
                except InvalidMove:
                    self.assertIn(game_class.INFO['name'], MISTAKES)
            elif locals_:
                name, value = locals_.pop()
                if depth < 2:
                    self.render(game_class, game, seat, {**local, name: value}, rand, depth + 1)


    def press(self, event, control):
        """Press a button or a pad, type a key, draw a stroke, or swipe"""
        value = {'keyup': 'a fib', 'press': 1, 'stroke': '[1, 2, 3, 4]', 'swipe': 1}.get(event, 'a fib')
        self.globals['documentInputValue'] = lambda *_: value
        control([65] if event == 'keyup' else CLICK_ARGS, self.options)


def find_controls(elements):
    """Yield the event name and the handler of each of the controls in an element model"""
    if isinstance(elements, list):
        for element in elements:
            yield from find_controls(element)
    elif elements is not None:
        yield from (elements.get('callback') or {}).items()
        yield from find_controls(elements.get('elem'))
