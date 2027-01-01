# Licensed under the MIT License
# https://github.com/craigahobbs/mobstiq/blob/main/LICENSE

"""
Show a game that bots have played part way, to see how its screens look

Time is stopped, so that there's all the time in the world to look (only the timer's bar runs down), but the phones work.
"""

import argparse
import math
import os
from tempfile import TemporaryDirectory
import time

import chisel
import waitress

from mobstiq.app import Mobstiq
from mobstiq.games import GAMES
from mobstiq.main import SERVER_ARGS

from .fun import Simulation, get_skills


# The players - if a screen has room for these names, it has room for anyone's
NAMES = ('Alexandria', 'Bo', 'Grandma Josephine', 'Christopher', 'Dex', 'Konstantinos', 'Finn', 'Maximilian')
AVATARS = ('🦊', '🐸', '🐱', '🐼', '🦄', '🐙', '🐝', '🐧')

# The page that makes the browser a player's phone
PHONE_PAGE = '''\
<!DOCTYPE html>
<script>
localStorage.setItem('PlayerID', '{player_id}');
location.replace("/#var.vView='control'");
</script>
'''


def create_stage(config_path, game_class, count, percent, seed=0):
    """Create the application, with a game that bots have played part way - at 100 percent, it's over"""
    app = Mobstiq(config_path)
    with app.party() as party:
        names = [f'{NAMES[seat % 8]}{" " + str(seat // 8 + 1) if seat >= 8 else ""}' for seat in range(count)]
        party.seats = [party.register(name, AVATARS[seat % 8]) for seat, name in enumerate(names)]
        party.seen = dict.fromkeys(party.seats, math.inf)

        # Play the game once to find out how long it is
        whole, simulation = (Simulation(game_class, get_skills(count), seed, [0] * count) for _ in range(2))
        whole.run()
        simulation.game.names[:] = names
        simulation.run(whole.game.now * percent / 100)
        party.game_class = game_class
        party.game = game = simulation.game

        # Stop the time, now
        now = time.time()
        if game.deadline is not None:
            game.deadline += now - game.now
        game.now = now
        game.advance = lambda _: None

    for seat, player_id in enumerate(party.seats):
        page = PHONE_PAGE.format(player_id=player_id).encode('utf-8')
        app.add_request(chisel.StaticRequest(f'phone{seat + 1}', page, content_type='text/html; charset=utf-8'))
    return app


def main(argv=None):
    """Host a game's screens"""
    parser = argparse.ArgumentParser(prog='stage', description="See a game's screens, part way through it")
    parser.add_argument('-g', metavar='NAME', dest='name', required=True, choices=[game_class.INFO['name'] for game_class in GAMES],
                        help='the game')
    parser.add_argument('-n', metavar='N', dest='count', type=int, help='the number of players (default is the most)')
    parser.add_argument('-t', metavar='N', dest='percent', type=int, default=50, help='the percent of the game to play (default is 50)')
    parser.add_argument('-s', metavar='N', dest='seed', type=int, default=0, help='the random seed (default is 0)')
    parser.add_argument('-p', metavar='N', dest='port', type=int, default=8081, help='the port (default is 8081)')
    args = parser.parse_args(argv)
    game_class = next(game_class for game_class in GAMES if game_class.INFO['name'] == args.name)
    count = args.count or game_class.INFO['maxPlayers']

    with TemporaryDirectory() as config_dir:
        app = create_stage(os.path.join(config_dir, 'mobstiq.json'), game_class, count, args.percent, args.seed)
        game = app.party.party.game
        waiting = game.state(None)['waiting']
        url = f'http://127.0.0.1:{args.port}'
        lines = [f'{url}/ - the main screen']
        for seat, name in enumerate(game.names):
            lines.append(f'{url}/phone{seat + 1} - {name}{" (the game is waiting for them)" if seat in waiting else ""}')
        print('\n'.join(lines), flush=True)
        waitress.serve(app, port=args.port, **SERVER_ARGS)


if __name__ == '__main__': # pragma: no cover
    main()
