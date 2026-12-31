# Licensed under the MIT License
# https://github.com/craigahobbs/mobstiq/blob/main/LICENSE

from contextlib import contextmanager
import copy
import os
import random
from tempfile import TemporaryDirectory
import unittest

from mobstiq.game import InvalidMove


# Helper context manager to create a list of files in a temporary directory
@contextmanager
def create_test_files(file_defs):
    tempdir = TemporaryDirectory()
    try:
        for path_parts, content in file_defs:
            if isinstance(path_parts, str):
                path_parts = [path_parts]
            path = os.path.join(tempdir.name, *path_parts)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, 'w', encoding='utf-8') as file_:
                file_.write(content)
        yield tempdir.name
    finally:
        tempdir.cleanup()


# Helper function to create a game with the players "P0", "P1", and so on, at time zero
def create_game(game_class, count, seed=0):
    return game_class([f'P{seat}' for seat in range(count)], 0, random.Random(seed))


# Helper function to get everything about a game that its moves can change
def game_state(game):
    return copy.deepcopy({name: value for name, value in vars(game).items() if name != 'rand'})


# The game test case base class
class GameTestCase(unittest.TestCase):

    # Assert that a move is invalid, and that it doesn't change the game
    def assert_invalid(self, game, seat, move):
        before = game_state(game)
        with self.assertRaises(InvalidMove):
            game.play(seat, move)
        self.assertDictEqual(game_state(game), before)
