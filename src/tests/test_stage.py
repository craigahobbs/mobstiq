# Licensed under the MIT License
# https://github.com/craigahobbs/mobstiq/blob/main/LICENSE

from io import StringIO
import os
import unittest
import unittest.mock

from mobstiq.games import GAMES
from mobstiq.games.chess import Chess
from mobstiq.games.trivia import Trivia
from mobstiq.main import SERVER_ARGS

from .stage import create_stage, main
from .util import create_test_files


class TestStage(unittest.TestCase):

    def test_create_stage(self):
        with create_test_files([]) as test_dir:
            app = create_stage(os.path.join(test_dir, 'mobstiq.json'), Trivia, 9, 0)
            party = app.party.party
            self.assertEqual(party.game.names[8], 'Alexandria 2')

            # Time is stopped
            before = party.game.now
            for player_id in (None, *party.seats):
                state = party.state(player_id)['state']
                self.assertEqual(state['game']['phase'], 'play')
                self.assertTrue(all(player['here'] for player in state['game']['players']))
            self.assertEqual(party.game.now, before)
            self.assertGreater(party.game.deadline, before)

            # A browser can be a player's phone
            status, _, content = app.request('GET', '/phone9')
            self.assertEqual(status, '200 OK')
            self.assertIn(f"localStorage.setItem('PlayerID', '{party.seats[8]}');", content.decode('utf-8'))
            self.assertEqual(app.request('GET', '/phone10')[0], '404 Not Found')


    def test_create_stage_over(self):
        with create_test_files([]) as test_dir:
            app = create_stage(os.path.join(test_dir, 'mobstiq.json'), Chess, 2, 100)
            self.assertEqual(app.party.party.state()['state']['game']['phase'], 'over')


    def test_main(self):
        with unittest.mock.patch('sys.stdout', StringIO()) as stdout, \
             unittest.mock.patch('waitress.serve') as mock_serve:
            main(['-g', 'chess', '-t', '0'])
        self.assertEqual(stdout.getvalue(), '''\
http://127.0.0.1:8081/ - the main screen
http://127.0.0.1:8081/phone1 - Alexandria (the game is waiting for them)
http://127.0.0.1:8081/phone2 - Bo
''')
        mock_serve.assert_called_once_with(unittest.mock.ANY, port=8081, **SERVER_ARGS)


    def test_main_most_players(self):
        game_class = next(game_class for game_class in GAMES if game_class.INFO['name'] == 'dots')
        with unittest.mock.patch('sys.stdout', StringIO()) as stdout, \
             unittest.mock.patch('waitress.serve'):
            main(['-g', 'dots', '-p', '9000'])
        self.assertEqual(len(stdout.getvalue().splitlines()), 1 + game_class.INFO['maxPlayers'])
