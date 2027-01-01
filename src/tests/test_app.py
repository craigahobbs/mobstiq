# Licensed under the MIT License
# https://github.com/craigahobbs/mobstiq/blob/main/LICENSE

import json
import os
import socket
import unittest
import unittest.mock

from schema_markdown import validate_type

from mobstiq.app import MOBSTIQ_TYPES, Mobstiq
from mobstiq.computers import NEXT_SECONDS, THINK_SECONDS
from mobstiq.games import GAMES
from mobstiq.party import AWAY_SECONDS, HERE_SECONDS, SAVE_SECONDS

from .util import create_test_files


# The names of the back-end's requests
REQUEST_NAMES = [
    'gameAddComputer',
    'gameAddPlayer',
    'gameAgain',
    'gameHint',
    'gameMove',
    'gameRemovePlayer',
    'gameSetup',
    'gameStart',
    'gameState',
    'gameStop',
    'games/adventure.bare',
    'games/backgammon.bare',
    'games/battleship.bare',
    'games/bingo.bare',
    'games/checkers.bare',
    'games/chess.bare',
    'games/conquest.bare',
    'games/contraption.bare',
    'games/crazyEights.bare',
    'games/derby.bare',
    'games/doodle.bare',
    'games/dots.bare',
    'games/echo.bare',
    'games/fibs.bare',
    'games/fourInARow.bare',
    'games/hiveMind.bare',
    'games/hotPotato.bare',
    'games/impostor.bare',
    'games/liarsDice.bare',
    'games/mancala.bare',
    'games/memory.bare',
    'games/mines.bare',
    'games/mystery.bare',
    'games/quickDraw.bare',
    'games/reversi.bare',
    'games/snakes.bare',
    'games/ticTacToe.bare',
    'games/trivia.bare',
    'games/twenty48.bare',
    'games/wordRace.bare',
    'games/yacht.bare',
    'getGameList',
    'getServiceURL',
    'index.html',
    'mobstiq.bare',
    'mobstiq.css',
    'mobstiq.js',
    'partyMusic',
    'play',
    'playerRegister',
    'playerUpdate',
    'song.js',
    'songs/adventure.md',
    'songs/backgammon.md',
    'songs/battleship.md',
    'songs/bingo.md',
    'songs/checkers.md',
    'songs/chess.md',
    'songs/conquest.md',
    'songs/contraption.md',
    'songs/crazyEights.md',
    'songs/derby.md',
    'songs/doodle.md',
    'songs/dots.md',
    'songs/fibs.md',
    'songs/fourInARow.md',
    'songs/gameover.md',
    'songs/hiveMind.md',
    'songs/hotPotato.md',
    'songs/impostor.md',
    'songs/liarsDice.md',
    'songs/lobby.md',
    'songs/mancala.md',
    'songs/memory.md',
    'songs/mines.md',
    'songs/mystery.md',
    'songs/quickDraw.md',
    'songs/reversi.md',
    'songs/snakes.md',
    'songs/ticTacToe.md',
    'songs/trivia.md',
    'songs/twenty48.md',
    'songs/winner.md',
    'songs/wordRace.md',
    'songs/yacht.md',
    'ui.bare'
]


class TestApp(unittest.TestCase):

    def assert_request_names(self, app):
        self.assertListEqual(
            sorted(request.name for request in app.requests.values() if request.doc_group.startswith('mobstiq ')), REQUEST_NAMES
        )


    def test_init(self):
        players = {'id-1': {'id': 'id-1', 'name': 'Ann', 'avatar': '🦊', 'wins': 3}}
        with create_test_files([('mobstiq.json', json.dumps({'players': players}))]) as temp_dir:
            config_path = os.path.join(temp_dir, 'mobstiq.json')
            app = Mobstiq(config_path)
            self.assertEqual(app.party.config_path, config_path)
            with app.party() as party:
                self.assertDictEqual(party.players, players)
            self.assert_request_names(app)


    def test_init_missing_config(self):
        with unittest.mock.patch('os.path.isfile', return_value=False) as mock_isfile:
            app = Mobstiq('mobstiq.json')
            mock_isfile.assert_called_once_with('mobstiq.json')
            self.assertEqual(app.party.config_path, 'mobstiq.json')
            with app.party() as party:
                self.assertDictEqual(party.players, {})
            self.assert_request_names(app)


    def test_init_old_config(self):
        # The configuration file is from when it had the game, and players had no avatar or wins
        config = {'players': {'id-1': {'id': 'id-1', 'name': 'Ann'}}, 'game': {'name': 'Tic Tac Toe', 'players': ['id-1']}}
        with create_test_files([(('mobstiq.json',), json.dumps(config))]) as temp_dir:
            app = Mobstiq(os.path.join(temp_dir, 'mobstiq.json'))
            with app.party() as party:
                self.assertDictEqual(party.players, {'id-1': {'id': 'id-1', 'name': 'Ann', 'avatar': '🙂', 'wins': 0}})
                self.assertIsNone(party.game_class)


    def test_statics(self):
        app = Mobstiq('missing.json')
        for path, content_type in (
                ('/', 'text/html; charset=utf-8'), ('/mobstiq.css', 'text/css; charset=utf-8'), ('/games/chess.bare', None),
                ('/songs/chess.md', None), ('/picosong/lib/play.js', 'text/javascript; charset=utf-8')
        ):
            status, headers, content = app.request('GET', path)
            self.assertEqual(status, '200 OK')
            self.assertGreater(len(content), 0)
            if content_type is not None:
                self.assertEqual(dict(headers)['Content-Type'], content_type)


    def test_songs(self):
        # Each game has a song, unless it's quiet
        app = Mobstiq('missing.json')
        for game_class in GAMES:
            status, _, content = app.request('GET', f'/songs/{game_class.INFO["name"]}.md')
            self.assertEqual(status, '404 Not Found' if game_class.INFO.get('quiet') else '200 OK')
            self.assertEqual(content.startswith(b'# Song: '), not game_class.INFO.get('quiet'))


    def test_play(self):
        status, headers, _ = Mobstiq('missing.json').request('GET', '/play')
        self.assertEqual(status, '302 Found')
        self.assertEqual(dict(headers)['Location'], "/#var.vView='control'")


class TestAPI(unittest.TestCase):

    def setUp(self):
        self.config_path = os.path.join(self.enterContext(create_test_files([])), 'mobstiq.json')
        self.app = Mobstiq(self.config_path)

        # The clock only moves when the test moves it
        self.now = 1000
        self.enterContext(unittest.mock.patch('time.time', side_effect=lambda: self.now))


    def request(self, api, body=None, query='', status='200 OK'):
        """Call an API and return its response"""
        response_status, headers, content = self.app.request(
            'GET' if body is None else 'POST', f'/{api}', query_string=query,
            wsgi_input=b'' if body is None else json.dumps(body).encode('utf-8'), environ={'SERVER_PORT': '8080'}
        )
        self.assertEqual(response_status, status, content)
        self.assertListEqual(headers, [('Content-Type', 'application/json')])
        return json.loads(content.decode('utf-8'))


    def post(self, api, player_id, **body):
        """Call an API and return the player's state"""
        return self.request(api, {'id': player_id, **body})['state']


    def error(self, api, player_id, **body):
        """Call an API and return its error"""
        return self.request(api, {'id': player_id, **body}, status='400 Bad Request')['error']


    def register(self, *names):
        """Register players, and return their IDs"""
        player_ids = [self.request('playerRegister', {'name': name, 'avatar': '🦊'})['id'] for name in names]
        self.here(*player_ids)
        return player_ids


    def here(self, *player_ids):
        """The players' phones ask for the state"""
        for player_id in player_ids:
            self.request('gameState', query=f'id={player_id}')


    def start(self, name, *player_ids):
        """Start a game"""
        self.post('gameSetup', player_ids[0], name=name)
        for player_id in player_ids[1:]:
            self.post('gameAddPlayer', player_id)
        return self.post('gameStart', player_ids[0])


    def config(self):
        """Get the saved players' names and wins"""
        with open(self.config_path, 'r', encoding='utf-8') as fh_config:
            config = json.load(fh_config)
        validate_type(MOBSTIQ_TYPES, 'MobstiqConfig', config)
        return {player['name']: player['wins'] for player in config['players'].values()}


    def test_get_service_url(self):
        with unittest.mock.patch('socket.socket') as mock_socket_class:
            mock_sock = mock_socket_class.return_value
            mock_sock.__enter__.return_value = mock_sock
            mock_sock.getsockname.return_value = ('192.168.1.100', 54321)
            self.assertDictEqual(self.request('getServiceURL'), {'url': 'http://192.168.1.100:8080/play'})
            mock_socket_class.assert_called_once_with(socket.AF_INET, socket.SOCK_DGRAM)
            mock_sock.connect.assert_called_once_with(('10.255.255.255', 1))
            mock_sock.getsockname.assert_called_once()
        self.assertFalse(os.path.exists(self.config_path))


    def test_get_game_list(self):
        games = self.request('getGameList')['games']
        self.assertGreaterEqual(len(games), 20)
        self.assertListEqual([game['name'] for game in games], [game_class.INFO['name'] for game_class in GAMES])
        self.assertEqual(len({game['title'] for game in games}), len(games))
        self.assertTrue(all(game['minPlayers'] <= game['maxPlayers'] for game in games))


    def test_state(self):
        state = self.request('gameState')
        self.assertDictEqual(state, {'now': 1000000, 'tag': state['tag'], 'state': {'players': [], 'music': True}})

        # The state is only returned if it's changed
        self.assertDictEqual(self.request('gameState', query=f'tag={state["tag"]}'), {'now': 1000000, 'tag': state['tag']})
        ann_id, = self.register('Ann')
        ann = {'name': 'Ann', 'avatar': '🦊', 'wins': 0, 'here': True}
        self.assertDictEqual(self.request('gameState', query=f'tag={state["tag"]}')['state'], {'players': [ann], 'music': True})
        self.assertDictEqual(
            self.request('gameState', query=f'id={ann_id}')['state'], {'players': [ann], 'music': True, 'self': ann}
        )

        # A player that's not registered has no "self"
        self.assertDictEqual(self.request('gameState', query='id=nobody')['state'], {'players': [ann], 'music': True})

        # A player whose phone stops asking isn't here
        self.now += HERE_SECONDS
        self.assertDictEqual(self.request('gameState')['state'], {'players': [], 'music': True})


    def test_music(self):
        # The main screen can turn the music off, and so can any phone. It stays off when mobstiq is restarted.
        ann_id, = self.register('Ann')
        self.assertEqual(self.request('partyMusic', {'music': False})['state']['music'], False)
        self.assertEqual(self.request('gameState', query=f'id={ann_id}')['state']['music'], False)
        self.app = Mobstiq(self.config_path)
        self.assertEqual(self.request('gameState')['state']['music'], False)
        state = self.post('partyMusic', ann_id, music=True)
        self.assertEqual(state['music'], True)
        self.assertEqual(state['self']['name'], 'Ann')
        self.assertDictEqual(self.config(), {'Ann': 0})


    def test_register(self):
        ann_id, bob_id = self.register('  Ann   B ', 'Bob')
        self.assertDictEqual(self.config(), {'Ann B': 0, 'Bob': 0})
        self.assertEqual(self.request('playerRegister', {'name': ' ', 'avatar': '🦊'}, status='400 Bad Request')['error'], 'InvalidName')

        # Two players can't have the same name
        other_id, third_id = self.register('ann b', 'Ann B')
        self.assertDictEqual(self.config(), {'Ann B': 0, 'Bob': 0, 'ann b 2': 0, 'Ann B 3': 0})
        self.assertEqual(len({ann_id, bob_id, other_id, third_id}), 4)

        # A player that's been away can come back with another phone
        self.now += AWAY_SECONDS
        self.here(bob_id)
        self.assertEqual(self.request('playerRegister', {'name': 'ANN B', 'avatar': '🐸'})['id'], ann_id)
        self.assertNotEqual(self.request('playerRegister', {'name': 'Bob', 'avatar': '🐸'})['id'], bob_id)
        self.assertEqual(self.request('gameState', query=f'id={ann_id}')['state']['self']['avatar'], '🐸')


    def test_update(self):
        ann_id, _ = self.register('Ann', 'Bob')
        self.assertEqual(
            self.post('playerUpdate', ann_id, name=' bob ', avatar='🐸')['self'], {'name': 'bob 2', 'avatar': '🐸', 'wins': 0, 'here': True}
        )
        self.assertDictEqual(self.config(), {'bob 2': 0, 'Bob': 0})

        # A player can keep their name
        self.assertEqual(self.post('playerUpdate', ann_id, name='bob 2', avatar='🐸')['self']['name'], 'bob 2')
        self.assertEqual(self.error('playerUpdate', ann_id, name=' ', avatar='🐸'), 'InvalidName')
        self.assertEqual(self.error('playerUpdate', 'nobody', name='Cat', avatar='🐸'), 'InvalidPlayer')


    def test_setup(self):
        ann_id, bob_id, cat_id = self.register('Ann', 'Bob', 'Cat')
        self.assertEqual(self.error('gameSetup', 'nobody', name='chess'), 'InvalidPlayer')
        self.assertEqual(self.error('gameSetup', ann_id, name='nope'), 'InvalidGame')
        self.assertEqual(self.error('gameAddPlayer', ann_id), 'NotInSetup')
        self.assertEqual(self.error('gameStart', ann_id), 'NotInSetup')
        game = self.post('gameSetup', ann_id, name='chess')['game']
        self.assertDictEqual(game, {'id': 1, 'name': 'chess', 'phase': 'setup', 'seat': 0, 'players': [
            {'name': 'Ann', 'avatar': '🦊', 'wins': 0, 'here': True}
        ]})
        self.assertEqual(self.error('gameSetup', bob_id, name='chess'), 'GameInUse')
        self.assertEqual(self.error('gameStart', ann_id), 'TooFewPlayers')

        # Join - more than once is fine, even if the game is full
        self.assertEqual(self.error('gameAddPlayer', 'nobody'), 'InvalidPlayer')
        for _ in range(2):
            self.assertEqual(self.post('gameAddPlayer', bob_id)['game']['seat'], 1)
        self.assertEqual(self.error('gameAddPlayer', cat_id), 'TooManyPlayers')
        self.assertNotIn('seat', self.request('gameState', query=f'id={cat_id}')['state']['game'])
        self.assertEqual(self.error('gameStart', cat_id), 'InvalidPlayer')
        self.assertEqual(self.post('gameStart', bob_id)['game']['phase'], 'play')
        self.assertEqual(self.error('gameAddPlayer', cat_id), 'NotInSetup')
        self.assertEqual(self.error('gameSetup', cat_id, name='chess'), 'GameInUse')


    def test_setup_remove(self):
        ann_id, bob_id, cat_id = self.register('Ann', 'Bob', 'Cat')
        self.assertEqual(self.error('gameRemovePlayer', ann_id), 'InvalidSeat')
        self.post('gameSetup', ann_id, name='dots')
        self.post('gameAddPlayer', bob_id)
        self.assertEqual(self.error('gameRemovePlayer', cat_id), 'InvalidSeat')
        self.assertEqual(self.error('gameRemovePlayer', 'nobody'), 'InvalidPlayer')

        # Another player can only be removed if they're away
        self.assertEqual(self.error('gameRemovePlayer', cat_id, seat=0), 'InvalidSeat')
        self.assertEqual(self.error('gameRemovePlayer', cat_id, seat=2), 'InvalidSeat')
        self.now += HERE_SECONDS
        state = self.post('gameRemovePlayer', bob_id, seat=0)
        self.assertListEqual([player['name'] for player in state['game']['players']], ['Bob'])

        # There's no game once everyone leaves
        self.assertNotIn('game', self.post('gameRemovePlayer', bob_id))


    def test_move(self):
        ann_id, bob_id, cat_id = self.register('Ann', 'Bob', 'Cat')
        self.assertEqual(self.error('gameMove', ann_id, move={'cell': 0}), 'NotInPlay')
        self.start('ticTacToe', ann_id, bob_id)
        self.assertEqual(self.error('gameMove', cat_id, move={'cell': 0}), 'NotInPlay')
        self.assertEqual(self.error('gameMove', bob_id, move={'cell': 0}), 'InvalidMove')
        self.assertListEqual(self.post('gameMove', ann_id, move={'cell': 4})['game']['view']['cells'], [None] * 4 + [0] + [None] * 4)
        game = self.request('gameState')['state']['game']
        self.assertListEqual(game['waiting'], [1])
        self.assertEqual(game['status'], "Bob's turn")
        self.assertListEqual(game['events'], [{'id': 1, 'sound': 'blip', 'say': None}])


    def test_timer(self):
        # Asking for the state advances the game
        ann_id, = self.register('Ann')
        game = self.start('trivia', ann_id)['game']
        self.assertEqual(game['deadline'], 1018000)
        self.assertEqual(game['duration'], 18000)
        self.now += 18
        self.assertTrue(self.request('gameState')['state']['game']['view']['right'] is not None)


    def win(self, ann_id, bob_id):
        """Ann beats Bob at tic tac toe"""
        while True:
            game = self.request('gameState')['state']['game']
            if game['phase'] == 'over':
                return game
            if not game['waiting']:
                self.now += 2.5
                continue
            is_ann = game['players'][game['waiting'][0]]['name'] == 'Ann'
            cell = next(cell for cell in ((0, 1, 2) if is_ann else (3, 4, 8)) if game['view']['cells'][cell] is None)
            self.post('gameMove', ann_id if is_ann else bob_id, move={'cell': cell})


    def test_over(self):
        ann_id, bob_id, cat_id = self.register('Ann', 'Bob', 'Cat')
        self.start('ticTacToe', ann_id, bob_id)
        self.assertEqual(self.error('gameAgain', ann_id), 'NotOver')
        game = self.win(ann_id, bob_id)
        self.assertEqual(game['phase'], 'over')
        self.assertListEqual(game['winners'], [0])
        self.assertDictEqual(self.config(), {'Ann': 1, 'Bob': 0, 'Cat': 0})

        # A win only counts once
        self.here(ann_id, bob_id)
        self.assertDictEqual(self.config(), {'Ann': 1, 'Bob': 0, 'Cat': 0})
        self.assertEqual(self.error('gameMove', ann_id, move={'cell': 8}), 'InvalidMove')

        # Play again - the other player goes first
        self.assertEqual(self.error('gameAgain', 'nobody'), 'InvalidPlayer')
        game = self.post('gameAgain', ann_id)['game']
        self.assertEqual(game['phase'], 'setup')
        self.assertEqual(game['id'], 2)
        self.assertListEqual([player['name'] for player in game['players']], ['Bob', 'Ann'])
        self.post('gameStart', ann_id)
        self.win(ann_id, bob_id)
        self.assertDictEqual(self.config(), {'Ann': 2, 'Bob': 0, 'Cat': 0})

        # There's no room for a player that's watching, but they can still set up the game again
        game = self.post('gameAgain', cat_id)['game']
        self.assertListEqual([player['name'] for player in game['players']], ['Ann', 'Bob'])
        self.assertNotIn('seat', game)


    def test_over_again_away(self):
        # A player that's away sits out, and a player that was watching joins in
        ann_id, bob_id, cat_id = self.register('Ann', 'Bob', 'Cat')
        self.start('ticTacToe', ann_id, bob_id)
        self.win(ann_id, bob_id)
        self.now += HERE_SECONDS
        self.here(ann_id, cat_id)
        self.assertListEqual([player['name'] for player in self.post('gameAgain', cat_id)['game']['players']], ['Ann', 'Cat'])

        # Another game can be set up once one's over
        self.post('gameStart', ann_id)
        self.assertEqual(self.error('gameSetup', ann_id, name='chess'), 'GameInUse')
        self.post('gameRemovePlayer', ann_id)
        self.assertEqual(self.post('gameSetup', bob_id, name='chess')['game']['name'], 'chess')


    def test_leave(self):
        ann_id, bob_id, cat_id = self.register('Ann', 'Bob', 'Cat')
        self.start('dots', ann_id, bob_id, cat_id)
        game = self.post('gameRemovePlayer', ann_id)['game']
        self.assertEqual(game['phase'], 'play')
        self.assertListEqual([player.get('gone', False) for player in game['players']], [True, False, False])
        self.assertListEqual(game['waiting'], [1])
        self.assertEqual(self.error('gameMove', ann_id, move={'edge': 0}), 'InvalidMove')

        # Leaving again does nothing
        self.assertEqual(self.post('gameRemovePlayer', ann_id)['game']['phase'], 'play')

        # The last player left wins
        game = self.post('gameRemovePlayer', bob_id)['game']
        self.assertEqual(game['phase'], 'over')
        self.assertListEqual(game['winners'], [2])
        self.assertDictEqual(self.config(), {'Ann': 0, 'Bob': 0, 'Cat': 1})

        # The players that left aren't in the next game
        self.assertListEqual([player['name'] for player in self.post('gameAgain', cat_id)['game']['players']], ['Cat'])


    def test_computer(self):
        ann_id, bob_id = self.register('Ann', 'Bob')
        self.assertEqual(self.error('gameAddComputer', 'nobody', level='easy'), 'InvalidPlayer')
        self.assertEqual(self.error('gameAddComputer', ann_id, level='easy'), 'NotInSetup')
        self.post('gameSetup', ann_id, name='trivia')
        self.assertEqual(self.error('gameAddComputer', ann_id, level='easy'), 'NoComputer')
        self.post('gameStop', ann_id)
        self.post('gameSetup', ann_id, name='ticTacToe')
        self.assertListEqual(self.post('gameAddComputer', ann_id, level='hard')['game']['players'], [
            {'name': 'Ann', 'avatar': '🦊', 'wins': 0, 'here': True},
            {'name': 'Computer', 'avatar': '🤖', 'wins': 0, 'here': True, 'computer': 'hard'}
        ])
        self.assertEqual(self.error('gameAddComputer', ann_id, level='easy'), 'TooManyPlayers')

        # Anyone can remove a computer player, to change its level or to make room
        self.assertEqual(len(self.post('gameRemovePlayer', bob_id, seat=1)['game']['players']), 1)
        self.post('gameAddComputer', ann_id, level='easy')
        self.assertEqual(self.post('gameStart', ann_id)['game']['status'], 'Your turn!')

        # The computer player thinks for a while, and then it moves
        game = self.post('gameMove', ann_id, move={'cell': 4})['game']
        self.assertListEqual(game['waiting'], [1])
        self.app.party.party.thought.thread.join()
        self.assertListEqual(self.request('gameState')['state']['game']['waiting'], [1])
        self.now += THINK_SECONDS[1]
        game = self.request('gameState')['state']['game']
        self.assertListEqual(game['waiting'], [0])
        self.assertEqual(sum(cell is not None for cell in game['view']['cells']), 2)

        # A win with a computer player doesn't count. It's in the next game too, and it goes first.
        self.app.party.party.game.finish([0])
        self.here(ann_id)
        self.assertDictEqual(self.config(), {'Ann': 0, 'Bob': 0})
        game = self.post('gameAgain', ann_id)['game']
        self.assertListEqual([player['name'] for player in game['players']], ['Computer', 'Ann'])
        self.assertListEqual(self.post('gameStart', ann_id)['game']['waiting'], [0])

        # It goes away with the game
        self.post('gameStop', ann_id)
        self.assertNotIn('game', self.request('gameState')['state'])
        self.assertDictEqual(self.app.party.party.computers, {})
        self.assertIsNone(self.app.party.party.thought)


    def test_computer_fill(self):
        # The computer plays the detectives that are missing
        ann_id, bob_id = self.register('Ann', 'Bob')
        self.post('gameSetup', ann_id, name='mystery')
        game = self.post('gameStart', ann_id)['game']
        self.assertEqual(game['phase'], 'play')
        self.assertListEqual([player.get('computer') for player in game['players']], [None, 'medium', 'medium'])
        self.post('gameStop', ann_id)

        # They're like the one that was added
        self.post('gameSetup', ann_id, name='mystery')
        self.post('gameAddComputer', ann_id, level='hard')
        game = self.post('gameStart', ann_id)['game']
        self.assertListEqual([player.get('computer') for player in game['players']], [None, 'hard', 'hard'])
        self.post('gameStop', ann_id)
        self.post('gameSetup', ann_id, name='mystery')
        self.post('gameAddPlayer', bob_id)
        game = self.post('gameStart', ann_id)['game']
        self.assertListEqual([player['name'] for player in game['players']], ['Ann', 'Bob', 'Computer'])


    def test_computer_next(self):
        # The computer player is quicker to make another move in the same turn
        ann_id, = self.register('Ann')
        self.post('gameSetup', ann_id, name='conquest')
        self.post('gameAddComputer', ann_id, level='hard')
        self.post('gameStart', ann_id)
        party = self.app.party.party
        party.game.turn = 1
        self.request('gameState')
        party.thought.thread.join()
        self.assertGreaterEqual(party.thought.time, self.now + THINK_SECONDS[0])
        self.now += THINK_SECONDS[1]
        self.assertListEqual(self.request('gameState')['state']['game']['waiting'], [1])
        self.assertLessEqual(party.thought.time, self.now + NEXT_SECONDS[1])
        party.thought.thread.join()


    def test_computer_slow(self):
        # Nothing happens until the computer player has thought of its move
        ann_id, = self.register('Ann')
        self.post('gameSetup', ann_id, name='ticTacToe')
        self.post('gameAddComputer', ann_id, level='easy')
        self.post('gameStart', ann_id)
        with unittest.mock.patch('threading.Thread'):
            self.post('gameMove', ann_id, move={'cell': 4})
            self.now += 60
            self.assertListEqual(self.request('gameState')['state']['game']['waiting'], [1])


    def test_computer_leave(self):
        # Computer players don't play without any people
        ann_id, bob_id = self.register('Ann', 'Bob')
        self.post('gameSetup', ann_id, name='dots')
        self.post('gameAddComputer', ann_id, level='easy')
        state = self.post('gameAddComputer', ann_id, level='medium')
        self.assertListEqual([player['name'] for player in state['game']['players']], ['Ann', 'Computer', 'Computer 2'])
        self.assertNotIn('game', self.post('gameRemovePlayer', ann_id))

        self.post('gameSetup', ann_id, name='dots')
        self.post('gameAddComputer', ann_id, level='easy')
        self.post('gameAddComputer', ann_id, level='medium')
        self.post('gameAddPlayer', bob_id)
        self.post('gameStart', ann_id)
        self.assertEqual(self.error('gameHint', ann_id), 'NoHint')
        self.assertEqual(self.post('gameRemovePlayer', bob_id)['game']['phase'], 'play')
        self.post('gameHint', ann_id)
        game = self.post('gameRemovePlayer', ann_id)['game']
        self.assertEqual(game['phase'], 'over')
        self.assertListEqual(game['winners'], [1, 2])


    def test_hint(self):
        ann_id, bob_id = self.register('Ann', 'Bob')
        self.assertEqual(self.error('gameHint', ann_id), 'NotInPlay')

        # There are no hints when you're playing with another person
        self.start('ticTacToe', ann_id, bob_id)
        self.assertEqual(self.error('gameHint', ann_id), 'NoHint')
        self.post('gameStop', ann_id)

        self.post('gameSetup', ann_id, name='ticTacToe')
        self.post('gameAddComputer', ann_id, level='hard')
        self.assertEqual(self.error('gameHint', ann_id), 'NotInPlay')
        self.post('gameStart', ann_id)
        self.assertEqual(self.error('gameHint', bob_id), 'NotInPlay')
        party = self.app.party.party
        party.game.cells = [None, None, None, 1, 1, None, None, 0, 0]
        self.post('gameHint', ann_id)
        thought = party.hint
        thought.thread.join()

        # Asking again doesn't think again. The hint is only on the player's phone.
        self.assertDictEqual(self.post('gameHint', ann_id)['game']['hint'], {'cell': 6})
        self.assertIs(party.hint, thought)
        self.assertNotIn('hint', self.request('gameState')['state']['game'])

        # It's for one move
        self.assertEqual(self.error('gameMove', ann_id, move={'cell': 3}), 'InvalidMove')
        self.assertIn('hint', self.request('gameState', query=f'id={ann_id}')['state']['game'])
        self.assertNotIn('hint', self.post('gameMove', ann_id, move={'cell': 0})['game'])
        self.assertEqual(self.error('gameHint', ann_id), 'NoHint')
        self.post('gameRemovePlayer', ann_id)
        self.assertEqual(self.error('gameHint', ann_id), 'NoHint')


    def test_saves(self):
        # The game is saved for its player when they leave, and there's no "game over"
        ann_id, bob_id = self.register('Ann', 'Bob')
        self.assertNotIn('saved', self.post('gameSetup', ann_id, name='adventure')['game'])
        self.assertIn('talk', self.post('gameStart', ann_id)['game']['view'])
        for _ in range(2):
            state = self.post('gameMove', ann_id, move={'choice': 0})
        self.assertEqual(state['game']['view']['cell'], 65)
        self.post('gameMove', ann_id, move={'step': 1})
        self.assertNotIn('game', self.post('gameRemovePlayer', ann_id))

        # Someone else has their own adventure
        self.assertNotIn('saved', self.post('gameSetup', bob_id, name='adventure')['game'])
        self.assertEqual(self.post('gameStart', bob_id)['game']['view']['cell'], 65)
        self.assertNotIn('game', self.post('gameStop', ann_id))

        # The player continues, even if mobstiq was stopped in the meantime. No one else gets to know their saved game.
        self.app = Mobstiq(self.config_path)
        state = self.post('gameSetup', ann_id, name='adventure')
        self.assertEqual(state['game']['saved'], 'Hearthwick - 0 of 3 gems, 0 of 10 stars')
        self.assertNotIn('saves', state['self'])
        self.assertEqual(self.post('gameStart', ann_id)['game']['view']['cell'], 66)

        # It's saved along the way, in case mobstiq is stopped
        def saved_cell():
            with open(self.config_path, encoding='utf-8') as config_file:
                return json.load(config_file)['players'][ann_id]['saves']['adventure']['cell']
        self.post('gameMove', ann_id, move={'step': 1})
        self.assertEqual(saved_cell(), 66)
        self.now += SAVE_SECONDS
        self.request('gameState')
        self.assertEqual(saved_cell(), 67)

        # If the player is away, anyone can end the game, and it's saved
        self.post('gameMove', ann_id, move={'step': 1})
        self.now += HERE_SECONDS
        self.here(bob_id)
        self.assertNotIn('game', self.post('gameRemovePlayer', bob_id, seat=0))
        self.assertEqual(saved_cell(), 68)


    def test_saves_fresh(self):
        # Start over instead of continuing
        ann_id, bob_id = self.register('Ann', 'Bob')
        self.start('adventure', ann_id)
        self.post('gameMove', ann_id, move={'choice': 0})
        self.post('gameMove', ann_id, move={'choice': 0})
        self.post('gameMove', ann_id, move={'step': 1})
        self.post('gameStop', ann_id)
        self.post('gameSetup', ann_id, name='adventure')
        state = self.post('gameStart', ann_id, fresh=True)
        self.assertEqual(state['game']['view']['cell'], 65)

        # Start over while playing - it's a new game to the screens. No one else can do that.
        self.post('gameMove', ann_id, move={'choice': 0})
        self.assertEqual(self.error('gameStart', bob_id, fresh=True), 'NotInSetup')
        self.assertEqual(self.error('gameStart', ann_id), 'NotInSetup')
        fresh_state = self.post('gameStart', ann_id, fresh=True)
        self.assertEqual(fresh_state['game']['view'], state['game']['view'])
        self.assertEqual(fresh_state['game']['id'], state['game']['id'] + 1)

        # The other games can't be started over
        self.post('gameStop', ann_id)
        self.start('ticTacToe', ann_id, bob_id)
        self.assertEqual(self.error('gameStart', ann_id, fresh=True), 'NotInSetup')


    def test_saves_over(self):
        # Once the game is over, there's nothing to continue
        ann_id, = self.register('Ann')
        self.start('adventure', ann_id)
        self.assertIn('adventure', self.app.party.party.players[ann_id]['saves'])
        self.app.party.party.game.bag['peace'] = 1
        self.post('gameMove', ann_id, move={'choice': 0})
        self.assertEqual(self.post('gameMove', ann_id, move={'choice': 0})['game']['phase'], 'over')
        self.assertDictEqual(self.app.party.party.players[ann_id]['saves'], {})
        self.assertDictEqual(self.config(), {'Ann': 0})
        self.assertNotIn('saved', self.post('gameAgain', ann_id)['game'])


    def test_saves_old(self):
        # A game that was saved by a version of mobstiq that's too different can't be continued
        ann_id, = self.register('Ann')
        self.app.party.party.players[ann_id]['saves'] = {'adventure': {'version': 0, 'level': 7}}
        self.assertNotIn('saved', self.post('gameSetup', ann_id, name='adventure')['game'])
        self.assertEqual(self.post('gameStart', ann_id)['game']['view']['cell'], 65)


    def test_saves_together(self):
        # A game that's played together is saved for the player that set it up
        ann_id, bob_id, cat_id = self.register('Ann', 'Bob', 'Cat')
        self.start('contraption', ann_id, bob_id)
        self.post('gameMove', bob_id, move={'size': 2})
        self.assertNotIn('saves', self.app.party.party.players[bob_id])

        # The others play on without a player that leaves. When everyone's left, the game is saved.
        state = self.post('gameRemovePlayer', bob_id)
        self.assertListEqual([player.get('gone', False) for player in state['game']['players']], [False, True])
        self.assertNotIn('game', self.post('gameRemovePlayer', ann_id))
        self.assertNotIn('saved', self.post('gameSetup', bob_id, name='contraption')['game'])
        self.post('gameStop', bob_id)
        self.assertEqual(self.post('gameSetup', ann_id, name='contraption')['game']['saved'], '0 of 10 stars, and a big machine to finish')

        # Anyone can help the player finish it, and start over - without the players that left
        self.post('gameAddPlayer', cat_id)
        self.post('gameAddPlayer', bob_id)
        self.assertEqual(self.post('gameStart', cat_id)['game']['view']['phase'], 'build')
        self.post('gameRemovePlayer', bob_id)
        state = self.post('gameStart', cat_id, fresh=True)
        self.assertEqual(state['game']['view']['phase'], 'workshop')
        self.assertListEqual([player['name'] for player in state['game']['players']], ['Ann', 'Cat'])

        # Everyone wins, so it isn't a win for anyone
        self.app.party.party.game.stars = 9
        self.post('gameMove', cat_id, move={'size': 0})
        game = self.app.party.party.game
        for index, part in enumerate(game.parts):
            while not part.is_solved():
                state = self.post('gameMove', cat_id, move={'part': index, **part.get_step()})
        self.assertListEqual(state['game']['winners'], [0, 1])
        self.assertDictEqual(self.config(), {'Ann': 0, 'Bob': 0, 'Cat': 0})
        self.assertDictEqual(self.app.party.party.players[ann_id]['saves'], {})


    def test_stop(self):
        # Anyone can stop the game
        ann_id, bob_id, cat_id = self.register('Ann', 'Bob', 'Cat')
        self.start('ticTacToe', ann_id, bob_id)
        self.assertEqual(self.error('gameStop', 'nobody'), 'InvalidPlayer')
        self.assertNotIn('game', self.post('gameStop', cat_id))
        self.assertDictEqual(self.config(), {'Ann': 0, 'Bob': 0, 'Cat': 0})


    def test_wins(self):
        # Winning on your own, or a tie, isn't a win
        ann_id, bob_id = self.register('Ann', 'Bob')
        self.start('trivia', ann_id)
        self.now += 1000
        self.assertListEqual(self.request('gameState')['state']['game']['winners'], [0])
        self.start('trivia', ann_id, bob_id)
        self.now += 1000
        self.assertListEqual(self.request('gameState')['state']['game']['winners'], [0, 1])
        self.assertDictEqual(self.config(), {'Ann': 0, 'Bob': 0})


    def test_underdogs(self):
        # A player that hasn't won in a while gets a bonus
        ann_id, bob_id = self.register('Ann', 'Bob')
        for _ in range(3):
            self.start('ticTacToe', ann_id, bob_id)
            self.assertNotIn('bonuses', self.request('gameState')['state']['game'])
            self.win(ann_id, bob_id)
        self.assertListEqual(self.start('trivia', bob_id, ann_id)['game']['bonuses'], [50, 0])

        # Until they win
        self.post('gameMove', bob_id, move={'choice': self.app.party.party.game.right})
        self.now += 1000
        self.assertListEqual(self.request('gameState')['state']['game']['winners'], [0])
        self.assertNotIn('bonuses', self.start('trivia', bob_id, ann_id)['game'])
