# Licensed under the MIT License
# https://github.com/craigahobbs/mobstiq/blob/main/LICENSE

"""
The mobstiq back-end application
"""

from contextlib import contextmanager
import importlib.resources
import json
import os
import socket
import tarfile
import threading

import chisel
import schema_markdown

from .games import GAMES
from .party import Party


# The mobstiq API type model
with importlib.resources.files('mobstiq.static').joinpath('mobstiq.smd').open('r', encoding='utf-8') as cm_smd:
    MOBSTIQ_TYPES = schema_markdown.parse_schema_markdown(cm_smd.read())


# The mobstiq back-end API WSGI application class
class Mobstiq(chisel.Application):
    __slots__ = ('party',)


    def __init__(self, config_path):
        super().__init__()
        self.party = PartyManager(config_path)

        # Back-end documentation and MarkdownUp
        self.add_requests(chisel.create_doc_requests())

        # Back-end APIs
        self.add_request(game_add_computer)
        self.add_request(game_add_player)
        self.add_request(game_again)
        self.add_request(game_hint)
        self.add_request(game_move)
        self.add_request(game_remove_player)
        self.add_request(game_setup)
        self.add_request(game_start)
        self.add_request(game_state)
        self.add_request(game_stop)
        self.add_request(get_game_list)
        self.add_request(get_service_url)
        self.add_request(party_music)
        self.add_request(player_register)
        self.add_request(player_update)

        # The short URL for phones
        self.add_request(chisel.RedirectRequest(
            (('GET', '/play'),), "/#var.vView='control'", permanent=False, name='play', doc_group='mobstiq Statics'
        ))

        # Front-end statics
        self.add_static('index.html', urls=(('GET', None), ('GET', '/')))
        self.add_static('mobstiq.bare')
        self.add_static('mobstiq.css')
        self.add_static('mobstiq.js')
        self.add_static('song.js')
        self.add_static('ui.bare')
        for game_class in GAMES:
            self.add_static(f'games/{game_class.INFO["name"]}.bare')

        # The songs, and picosong, which plays them
        for song in ('gameover', 'lobby', 'winner', *(game_class.INFO['name'] for game_class in GAMES if not game_class.INFO.get('quiet'))):
            self.add_static(f'songs/{song}.md')
        with importlib.resources.files('mobstiq.static').joinpath('picosong.tgz').open('rb') as tgz:
            with tarfile.open(fileobj=tgz, mode='r:gz') as tar:
                for member in tar.getmembers():
                    if member.name.startswith('package/lib/'):
                        name = member.name.replace('package', 'picosong', 1)
                        self.add_request(chisel.StaticRequest(name, tar.extractfile(member).read(), doc_group='picosong Statics'))


    def add_static(self, filename, urls=(('GET', None),), doc_group='mobstiq Statics'):
        with importlib.resources.files('mobstiq.static').joinpath(filename).open('rb') as fh:
            self.add_request(chisel.StaticRequest(filename, fh.read(), urls=urls, doc_group=doc_group))


# The party context manager - it has the party's lock, and it saves the players and the music in the configuration file if they changed
class PartyManager:
    __slots__ = ('config_path', 'lock', 'party')


    def __init__(self, config_path):
        self.config_path = config_path
        self.lock = threading.Lock()

        # Load the configuration file, if there is one. A file from before games were kept in memory may have a game, and its
        # players may have no avatar or wins.
        config = {'players': {}}
        if os.path.isfile(config_path):
            with open(config_path, 'r', encoding='utf-8') as fh_config:
                config = json.load(fh_config)
            config.pop('game', None)
            for player in config['players'].values():
                player.setdefault('avatar', '🙂')
                player.setdefault('wins', 0)
            config = schema_markdown.validate_type(MOBSTIQ_TYPES, 'MobstiqConfig', config)
        self.party = Party(config['players'], config.get('music', True))


    @contextmanager
    def __call__(self):
        with self.lock:
            try:
                yield self.party
            finally:
                if self.party.unsaved:
                    self.party.unsaved = False

                    # Replace the file all at once, so that no one's saved game is lost if mobstiq is stopped part way through
                    new_path = f'{self.config_path}.new'
                    with open(new_path, 'w', encoding='utf-8') as fh_config:
                        json.dump({'players': self.party.players, 'music': self.party.music}, fh_config, indent=4)
                    os.replace(new_path, self.config_path)


@chisel.action(name='getServiceURL', types=MOBSTIQ_TYPES)
def get_service_url(ctx, unused_req):
    # Create a UDP socket and connect to a private IP (no actual connection is made)
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        sock.connect(('10.255.255.255', 1))
        local_ip = sock.getsockname()[0]
    return {'url': f'http://{local_ip}:{ctx.environ["SERVER_PORT"]}/play'}


@chisel.action(name='getGameList', types=MOBSTIQ_TYPES)
def get_game_list(unused_ctx, unused_req):
    return {'games': [game_class.INFO for game_class in GAMES]}


@chisel.action(name='gameState', types=MOBSTIQ_TYPES)
def game_state(ctx, req):
    with ctx.app.party() as party:
        return party.state(req.get('id'), req.get('tag'))


@chisel.action(name='partyMusic', types=MOBSTIQ_TYPES)
def party_music(ctx, req):
    with ctx.app.party() as party:
        party.set_music(req['music'])
        return party.state(req.get('id'))


@chisel.action(name='playerRegister', types=MOBSTIQ_TYPES)
def player_register(ctx, req):
    with ctx.app.party() as party:
        return {'id': party.register(req['name'], req['avatar'])}


@chisel.action(name='playerUpdate', types=MOBSTIQ_TYPES)
def player_update(ctx, req):
    with ctx.app.party() as party:
        party.update_player(req['id'], req['name'], req['avatar'])
        return party.state(req['id'])


@chisel.action(name='gameSetup', types=MOBSTIQ_TYPES)
def game_setup(ctx, req):
    with ctx.app.party() as party:
        party.setup_game(req['id'], req['name'])
        return party.state(req['id'])


@chisel.action(name='gameAddPlayer', types=MOBSTIQ_TYPES)
def game_add_player(ctx, req):
    with ctx.app.party() as party:
        party.add_player(req['id'])
        return party.state(req['id'])


@chisel.action(name='gameAddComputer', types=MOBSTIQ_TYPES)
def game_add_computer(ctx, req):
    with ctx.app.party() as party:
        party.add_computer(req['id'], req['level'])
        return party.state(req['id'])


@chisel.action(name='gameRemovePlayer', types=MOBSTIQ_TYPES)
def game_remove_player(ctx, req):
    with ctx.app.party() as party:
        party.remove_player(req['id'], req.get('seat'))
        return party.state(req['id'])


@chisel.action(name='gameStart', types=MOBSTIQ_TYPES)
def game_start(ctx, req):
    with ctx.app.party() as party:
        party.start_game(req['id'], req.get('fresh', False))
        return party.state(req['id'])


@chisel.action(name='gameMove', types=MOBSTIQ_TYPES)
def game_move(ctx, req):
    with ctx.app.party() as party:
        party.move(req['id'], req['move'])
        return party.state(req['id'])


@chisel.action(name='gameHint', types=MOBSTIQ_TYPES)
def game_hint(ctx, req):
    with ctx.app.party() as party:
        party.ask_hint(req['id'])
        return party.state(req['id'])


@chisel.action(name='gameAgain', types=MOBSTIQ_TYPES)
def game_again(ctx, req):
    with ctx.app.party() as party:
        party.again_game(req['id'])
        return party.state(req['id'])


@chisel.action(name='gameStop', types=MOBSTIQ_TYPES)
def game_stop(ctx, req):
    with ctx.app.party() as party:
        party.stop_game(req['id'])
        return party.state(req['id'])
