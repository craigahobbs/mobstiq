# Licensed under the MIT License
# https://github.com/craigahobbs/mobstiq/blob/main/LICENSE

"""
The mobstiq party - the players and the game they're playing
"""

import hashlib
import json
import random
import time
import uuid

import chisel

from .computers import LEVELS, Thought
from .game import InvalidMove
from .games import GAMES


# A player is here if their phone asked for the state in the last few seconds. It stops asking when it's locked.
HERE_SECONDS = 8

# The level of the computer players that fill a game's empty seats
FILL_LEVEL = 'medium'

# How often a game that's saved is saved while it's being played, in seconds. It's always saved when they leave.
SAVE_SECONDS = 5

# A player that registers with the name of someone that's been away this long is that player (e.g., on a new phone)
AWAY_SECONDS = 60


class Party:
    """
    The party. Its players, and whether it has music, are kept in the configuration file. The game, if any, is only kept in memory.

    The game is in setup until it's started. A player ID is a secret - it's how a player's phone says who it is - so other
    players are identified by their seat in the game.
    """

    def __init__(self, players, music=True):
        #: The map of player ID to player
        self.players = players

        #: True if the main screen plays music
        self.music = music

        #: True if the players or the music changed and must be saved
        self.unsaved = False

        #: The map of player ID to the time that the player's phone last asked for the state
        self.seen = {}

        #: The map of player ID to the number of games in a row that the player hasn't won - see Game.set_underdogs
        self.droughts = {}

        #: The game's class, or None if there's no game
        self.game_class = None

        #: The game's player IDs, by seat
        self.seats = []

        #: The map of player ID to player, for the game's computer players - these also have a level
        self.computers = {}

        #: What a computer player is thinking of, if anything, and the hint that a player asked for, if any
        self.thought = None
        self.hint = None

        #: The game, or None if there's no game or it's in setup
        self.game = None

        #: The time that the game was last saved, if it's one that's saved
        self.save_time = 0

        #: The number of games so far - the front-end's state of a game (e.g., the selected square) is only for that game
        self.game_count = 0

        self.rand = random.Random()


    #
    # Players
    #

    def is_here(self, player_id):
        """Is the player here?"""
        return player_id in self.computers or self.away(player_id) < HERE_SECONDS


    def away(self, player_id):
        """Get the number of seconds since a player was here"""
        return time.time() - self.seen.get(player_id, 0)


    def check_player(self, player_id):
        """Raise an error if the player isn't registered"""
        if player_id not in self.players:
            raise chisel.ActionError('InvalidPlayer')


    def register(self, name, avatar):
        """Register a player and return its ID"""
        name = ' '.join(name.split())
        if not name:
            raise chisel.ActionError('InvalidName')

        # Is this a player that's been away?
        for player_id, player in self.players.items():
            if player['name'].lower() == name.lower() and self.away(player_id) >= AWAY_SECONDS:
                break
        else:
            player_id = str(uuid.uuid4())
            self.players[player_id] = {'id': player_id, 'name': self.unique_name(name, None), 'wins': 0}
        self.players[player_id]['avatar'] = avatar
        self.unsaved = True
        return player_id


    def update_player(self, player_id, name, avatar):
        """Change a player's name and avatar"""
        self.check_player(player_id)
        name = ' '.join(name.split())
        if not name:
            raise chisel.ActionError('InvalidName')
        self.players[player_id]['name'] = self.unique_name(name, player_id)
        self.players[player_id]['avatar'] = avatar
        self.unsaved = True


    def unique_name(self, name, player_id):
        """Add a number to a name if another player has it"""
        players = {**self.players, **self.computers}
        names = {player['name'].lower() for other_id, player in players.items() if other_id != player_id}
        unique, number = name, 2
        while unique.lower() in names:
            unique, number = f'{name} {number}', number + 1
        return unique


    def set_music(self, music):
        """Turn the main screen's music on or off"""
        self.music = music
        self.unsaved = True


    #
    # Games
    #

    def setup_game(self, player_id, name):
        """Choose a game to play - it's in setup until it's started"""
        self.check_player(player_id)
        game_class = next((game_class for game_class in GAMES if game_class.INFO['name'] == name), None)
        if game_class is None:
            raise chisel.ActionError('InvalidGame')
        if self.game_class is not None and (self.game is None or self.game.winners is None):
            raise chisel.ActionError('GameInUse')
        self.stop_game(player_id)
        self.game_class = game_class
        self.game_count += 1
        self.seats = [player_id]


    def check_setup(self):
        """Raise an error if there isn't a game in setup"""
        if self.game_class is None or self.game is not None:
            raise chisel.ActionError('NotInSetup')


    def add_player(self, player_id):
        """Add a player to the game in setup"""
        self.check_player(player_id)
        self.check_setup()
        if player_id not in self.seats:
            self.add_seat(player_id)


    def add_seat(self, player_id):
        """Add a seat to the game in setup, if there's room"""
        if len(self.seats) >= self.game_class.INFO['maxPlayers']:
            raise chisel.ActionError('TooManyPlayers')
        self.seats.append(player_id)


    def add_computer(self, player_id, level):
        """Add a computer player to the game in setup"""
        self.check_player(player_id)
        self.check_setup()
        if not self.game_class.INFO.get('computer'):
            raise chisel.ActionError('NoComputer')
        computer_id = str(uuid.uuid4())
        self.add_seat(computer_id)
        self.computers[computer_id] = {'name': self.unique_name('Computer', None), 'avatar': '🤖', 'wins': 0, 'level': level}


    def remove_player(self, player_id, seat):
        """
        Remove a player from the game - by default, the player themself. Others can only be removed if they're away, or if
        they're a computer player.
        """
        self.check_player(player_id)
        if seat is None and player_id in self.seats:
            seat = self.seats.index(player_id)
        if seat is None or not 0 <= seat < len(self.seats):
            raise chisel.ActionError('InvalidSeat')
        seat_id = self.seats[seat]
        if seat_id not in (player_id, *self.computers) and self.is_here(seat_id):
            raise chisel.ActionError('InvalidSeat')
        if self.game is None:
            del self.seats[seat]
            self.computers.pop(seat_id, None)
            if not self.humans():
                self.stop_game(player_id)
        elif self.game_class.INFO.get('saves') and self.humans() == [seat]:
            # The player can come back to it
            self.stop_game(player_id)
        elif seat not in self.game.gone:
            self.game.leave(seat)
            self.thought = self.hint = None

            # Computer players don't play on by themselves
            if self.game.winners is None and not self.humans():
                self.game.finish_scores()
            self.check_winners()


    def humans(self):
        """Get the seats of the players that aren't computer players, and are still in the game"""
        gone = self.game.gone if self.game is not None else ()
        return [seat for seat, seat_id in enumerate(self.seats) if seat_id not in self.computers and seat not in gone]


    def start_game(self, player_id, is_fresh):
        """
        Start the game in setup. If it's saved for the player that set it up, it's where they left it, unless it's a fresh start - which
        can be while it's being played, too.
        """
        if is_fresh and self.game is not None and self.game_class.INFO.get('saves') and player_id in self.seats:
            self.seats = [seat_id for seat, seat_id in enumerate(self.seats) if seat not in self.game.gone]
            self.game = None
            self.game_count += 1
        self.check_setup()
        if player_id not in self.seats:
            raise chisel.ActionError('InvalidPlayer')
        while len(self.seats) < self.game_class.INFO['minPlayers']:
            if not self.game_class.INFO.get('fill'):
                raise chisel.ActionError('TooFewPlayers')

            # The empty seats are computer players, like the last one that was added
            levels = [computer['level'] for computer in self.computers.values()]
            self.add_computer(player_id, levels[-1] if levels else FILL_LEVEL)
        self.game = self.game_class([self.get_player(seat_id)['name'] for seat_id in self.seats], time.time(), self.rand)
        self.game.set_underdogs([self.droughts.get(seat_id, 0) for seat_id in self.seats])
        if self.game_class.INFO.get('saves'):
            if not is_fresh and self.get_saved() is not None:
                self.game.load(self.players[self.seats[0]]['saves'][self.game_class.INFO['name']])
            self.save_game()


    def get_saved(self):
        """Get where the player that set up the game left off, or None if they don't have a saved game"""
        save = self.get_player(self.seats[0]).get('saves', {}).get(self.game_class.INFO['name'])
        return self.game_class.describe(save) if save is not None else None


    def save_game(self):
        """Save the game for the player that set it up, if it's one that's saved. Once it's over, there's nothing to come back to."""
        if self.game is not None and self.game_class.INFO.get('saves'):
            self.save_time = time.time()
            name = self.game_class.INFO['name']
            saves = self.players[self.seats[0]].setdefault('saves', {})
            before = saves.pop(name, None)
            if self.game.winners is None:
                saves[name] = self.game.save()
            self.unsaved = self.unsaved or saves.get(name) != before


    def move(self, player_id, move):
        """Make a player's move"""
        if self.game is None or player_id not in self.seats:
            raise chisel.ActionError('NotInPlay')
        self.advance(time.time())
        try:
            self.game.play(self.seats.index(player_id), move)
            self.hint = None
        except InvalidMove as exc:
            raise chisel.ActionError('InvalidMove', str(exc))
        finally:
            self.check_winners()


    def ask_hint(self, player_id):
        """Think of a hint for a player that's playing alone with the computer"""
        if self.game is None or player_id not in self.seats:
            raise chisel.ActionError('NotInPlay')
        self.advance(time.time())
        seat = self.seats.index(player_id)
        if not self.computers or self.humans() != [seat] or self.game.winners is not None or seat not in self.game.waiting():
            raise chisel.ActionError('NoHint')
        if self.hint is None:
            self.hint = Thought(self.game, seat, None, self.rand)


    def advance(self, now):
        """Advance the game's time, and make the computer players' moves"""
        self.game.advance(now)
        if now >= self.save_time + SAVE_SECONDS:
            self.save_game()
        last_seat = None
        if self.thought is not None and self.thought.move is not None and self.thought.time <= now:
            last_seat, move = self.thought.seat, self.thought.move
            self.thought = None
            self.game.play(last_seat, move)
        if self.thought is None and self.game.winners is None:
            seat = next((seat for seat in self.game.waiting() if self.seats[seat] in self.computers), None)
            if seat is not None:
                level = LEVELS.index(self.computers[self.seats[seat]]['level'])
                self.thought = Thought(self.game, seat, level, self.rand, seat == last_seat)
        self.check_winners()


    def again_game(self, player_id):
        """Set up the same game again once it's over. The next player goes first, and the players that are away sit out."""
        self.check_player(player_id)
        if self.game is None or self.game.winners is None:
            raise chisel.ActionError('NotOver')
        seats = [*self.seats[1:], self.seats[0]]
        gone = {self.seats[seat] for seat in self.game.gone}
        self.seats = [seat_id for seat_id in seats if seat_id == player_id or (seat_id not in gone and self.is_here(seat_id))]
        self.computers = {seat_id: computer for seat_id, computer in self.computers.items() if seat_id in self.seats}
        self.game = None
        self.thought = self.hint = None
        self.game_count += 1

        # A player that was watching joins in, if there's room
        if player_id not in self.seats and len(self.seats) < self.game_class.INFO['maxPlayers']:
            self.seats.append(player_id)


    def stop_game(self, player_id):
        """Stop the game. Anyone at the party can, so that a game that was walked away from can always be stopped."""
        self.check_player(player_id)
        self.save_game()
        self.game_class = None
        self.game = None
        self.seats = []
        self.computers = {}
        self.thought = self.hint = None


    def check_winners(self):
        """Count the winners' wins when the game is over. A win over no one, with everyone, or with a computer player doesn't count."""
        winners = self.game.winners
        if winners and not self.game.counted:
            self.game.counted = True
            self.save_game()
            if len(winners) < len(self.seats) and not self.computers:
                for seat, player_id in enumerate(self.seats):
                    if seat in winners:
                        self.players[player_id]['wins'] += 1
                        self.droughts[player_id] = 0
                    else:
                        self.droughts[player_id] = self.droughts.get(player_id, 0) + 1
                self.unsaved = True


    #
    # State
    #

    def state(self, player_id=None, tag=None):
        """
        Get the state for a player's phone, or for the main screen. If the state's tag is the one that the screen already
        has, only the time and the tag are returned.
        """

        now = time.time()
        if player_id in self.players:
            self.seen[player_id] = now
        if self.game is not None:
            self.advance(now)

        # Get the state and its tag
        state = {
            'players': [self.player_state(other_id) for other_id in self.players if self.is_here(other_id)],
            'music': self.music
        }
        if player_id in self.players:
            state['self'] = self.player_state(player_id)
        if self.game_class is not None:
            state['game'] = self.game_state(player_id)
        state_tag = hashlib.md5(json.dumps(state).encode('utf-8'), usedforsecurity=False).hexdigest()

        result = {'now': round(1000 * now), 'tag': state_tag}
        if state_tag != tag:
            result['state'] = state
        return result


    def get_player(self, player_id):
        """Get a player, or a computer player"""
        return self.computers.get(player_id) or self.players[player_id]


    def player_state(self, player_id):
        """Get what everyone can know about a player"""
        player = self.get_player(player_id)
        state = {
            'name': player['name'],
            'avatar': player['avatar'],
            'wins': player['wins'],
            'here': self.is_here(player_id)
        }
        if player_id in self.computers:
            state['computer'] = player['level']
        return state


    def game_state(self, player_id):
        """Get the game's state for a player's phone, or for the main screen"""
        seat = self.seats.index(player_id) if player_id in self.seats else None
        state = {
            'id': self.game_count,
            'name': self.game_class.INFO['name'],
            'players': [self.player_state(seat_id) for seat_id in self.seats]
        }
        if seat is not None:
            state['seat'] = seat
        if self.game is None:
            state['phase'] = 'setup'
            saved = self.get_saved()
            if saved is not None:
                state['saved'] = saved
        else:
            for gone_seat in self.game.gone:
                state['players'][gone_seat]['gone'] = True
            state['phase'] = 'play' if self.game.winners is None else 'over'
            state.update(self.game.state(seat))
            if self.hint is not None and self.hint.seat == seat and self.hint.move is not None:
                state['hint'] = self.hint.move
        return state
