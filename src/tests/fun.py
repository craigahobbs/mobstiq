# Licensed under the MIT License
# https://github.com/craigahobbs/mobstiq/blob/main/LICENSE

"""
How much fun are the games? Bots play them, and each player's fun is measured.

Fun is from zero to 100. It's the weighted geometric mean of these ingredients, so one that's missing spoils the rest:

- Involved - the player isn't left waiting. Only the part of a wait that's over a few seconds counts against it.
- Choices - the player gets to do things often
- Suspense - the player still has a chance, and the winner isn't decided yet. It's measured by playing the rest of the game many
  times, from several points in the game, and counting who wins.
- Glory - the player wins, or at least beats someone
- Pace - the game isn't over before it starts, and it doesn't drag

It's a stand-in for asking people. It's good at finding what isn't fun - long waits, early exits, foregone conclusions, and
players that never win. It can't tell if a joke is funny.
"""

import argparse
from concurrent.futures import ProcessPoolExecutor
import copy
from itertools import repeat
import math
import random

from mobstiq.game import InvalidMove
from mobstiq.games import GAMES

from .bots import Player, WATCH


# A player that has this much fun had fun
FUN = 60

# The ingredients' weights
WEIGHTS = {'involved': 3, 'choices': 1, 'suspense': 3, 'glory': 2, 'pace': 1}

# A wait that's longer than this is boring, in seconds. Watching something that matters is half as boring.
WAIT_SECONDS = 10
WATCH_WEIGHT = 0.5

# This many moves each minute is enough
MOVES_PER_MINUTE = 2

# A good game's length, in minutes. A game that's saved can be as long as it likes.
MINUTES = (1.5, 12)

# The points in a game, as a part of its length, at which the players' chances are measured
CHECKPOINTS = (0.25, 0.5, 0.75, 0.9)

# The longest that a game can take, in seconds
MAX_SECONDS = 2 * 60 * 60


class Simulation:
    """A simulated game"""

    def __init__(self, game_class, skills, seed, droughts):
        self.rand = random.Random(seed)
        self.game = game_class([f'P{seat}' for seat in range(len(skills))], 0, self.rand)
        self.game.set_underdogs(droughts)
        self.players = [Player(self.game, seat, skill, self.rand) for seat, skill in enumerate(skills)]

        # When each player moves next, or None if they're waiting, and whether they're only getting ready to
        self.moves_at = [None] * len(skills)
        self.is_ready = [False] * len(skills)

        # The length of each player's current wait and what's boring of their earlier ones, in seconds, and the number of moves
        # they've made
        self.waits = [0] * len(skills)
        self.boring = [0] * len(skills)
        self.moves = [0] * len(skills)


    def run(self, until=MAX_SECONDS):
        """Play the game until it's over, or until a time"""
        game = self.game
        while game.winners is None:
            # Get when the players that aren't doing something, but can, will move
            weights = [0] * len(self.players)
            for player in self.players:
                if self.moves_at[player.seat] is None and player.seat not in game.gone:
                    action = player.act()
                    if action is None or action is WATCH:
                        weights[player.seat] = 1 if action is None else WATCH_WEIGHT
                    else:
                        self.moves_at[player.seat] = game.now + action[0]
                        self.is_ready[player.seat] = action[1] is None
                        self.end_wait(player)

            # Go to the next move or the end of the timer
            times = [time for time in (*self.moves_at, game.alarm) if time is not None]
            assert times, f'{game.INFO["name"]} is stuck'
            now = min(times)
            assert now < MAX_SECONDS, f'{game.INFO["name"]} never ends'
            if now > until:
                return
            for player in self.players:
                self.waits[player.seat] += weights[player.seat] * (now - game.now)
            game.advance(now)
            for player in self.players:
                if self.moves_at[player.seat] is not None and self.moves_at[player.seat] <= now:
                    self.moves_at[player.seat] = None
                    if not self.is_ready[player.seat]:
                        self.play(player)
        for player in self.players:
            self.end_wait(player)


    def leave(self, seat):
        """A player leaves the game"""
        self.game.leave(seat)
        self.moves_at[seat] = None


    def end_wait(self, player):
        """A player is done waiting"""
        self.boring[player.seat] += max(0, self.waits[player.seat] - WAIT_SECONDS)
        self.waits[player.seat] = 0


    def play(self, player):
        """Make a player's move"""
        action = player.act() if self.game.winners is None else None
        if action and action[1] is not None:
            try:
                self.game.play(player.seat, action[1])
                self.moves[player.seat] += 1
            except InvalidMove:
                pass


    def chances(self, count):
        """Get each player's chance to win from here, by playing the rest of the game many times"""
        game = self.game
        game_name = game.INFO['name']
        wins = [0] * len(self.players)
        for seed in range(count):
            simulation = copy.deepcopy(self)
            simulation.rand.seed(seed)

            # No one knows what's next in the deck
            if game_name == 'bingo':
                balls = simulation.game.balls
                balls[game.calls:] = simulation.rand.sample(balls[game.calls:], len(balls) - game.calls)
            elif game_name == 'crazyEights':
                simulation.rand.shuffle(simulation.game.deck)
            simulation.run()
            for seat in simulation.game.winners:
                wins[seat] += 1 / len(simulation.game.winners)
        return [win / count for win in wins]


def measure_fun(game_class, skills, seed, count, droughts=None):
    """Play a game and return each player's fun and its ingredients"""
    droughts = droughts or [0] * len(skills)
    simulation = Simulation(game_class, skills, seed, droughts)
    simulation.run()
    game = simulation.game
    seconds = game.now

    # Play it again to measure the players' chances along the way
    chances = []
    if len(skills) > 1:
        replay = Simulation(game_class, skills, seed, droughts)
        for checkpoint in CHECKPOINTS:
            replay.run(checkpoint * seconds)
            chances.append(replay.chances(count))

    results = []
    for seat in range(len(skills)):
        is_winner = seat in game.winners
        beaten = sum(game.scores[seat] > score for score in game.scores)
        longest = math.inf if game.INFO.get('saves') else MINUTES[1]
        fun = {
            'involved': 1 - simulation.boring[seat] / seconds,
            'choices': min(1, simulation.moves[seat] / (MOVES_PER_MINUTE * seconds / 60)),
            'glory': 1 if is_winner else 0.4 + 0.4 * beaten / max(1, len(skills) - 1),
            'pace': min(1, seconds / 60 / MINUTES[0], max(0.3, longest / (seconds / 60)))
        }
        if chances:
            # A player with at least half of an even chance is in it
            hope = sum(min(1, 2 * len(skills) * chance[seat]) for chance in chances) / len(chances)
            is_open = sum(max(chance) < 0.8 for chance in chances) / len(chances)
            fun['suspense'] = (hope + is_open) / 2
        weight = sum(WEIGHTS[name] for name in fun)
        fun['fun'] = 100 * math.exp(sum(WEIGHTS[name] * math.log(max(0.01, value)) for name, value in fun.items()) / weight)
        fun['win'] = is_winner
        fun['minutes'] = seconds / 60
        results.append(fun)
    return results


def get_skills(count):
    """Get the skills of a party's players - from a beginner to an expert"""
    return [0.5] if count == 1 else [round(0.15 + 0.7 * index / (count - 1), 2) for index in range(count)]


def rate_game(game_class, count, games, rollouts):
    """Play a game several times with the same players in different seats, and return each player's average fun"""
    totals = [{} for _ in range(count)]
    for seed in range(games):
        skills = get_skills(count)
        order = random.Random(seed).sample(range(count), count)
        for index, fun in zip(order, measure_fun(game_class, [skills[index] for index in order], seed, rollouts)):
            for name, value in fun.items():
                totals[index][name] = totals[index].get(name, 0) + value / games
    return totals


def play_night(count, seed, games, rollouts):
    """Play a night of different games that everyone at the party can play, and return each player's fun in each game"""
    rand = random.Random(seed)
    choices = [game_class for game_class in GAMES if game_class.INFO['minPlayers'] <= count <= game_class.INFO['maxPlayers']]
    skills = get_skills(count)
    night = [[] for _ in range(count)]
    droughts = [0] * count
    for game_class in rand.sample(choices, min(games, len(choices))):
        order = rand.sample(range(count), count)
        funs = measure_fun(
            game_class, [skills[index] for index in order], rand.random(), rollouts, [droughts[index] for index in order]
        )
        for index, fun in zip(order, funs):
            night[index].append(fun)
            droughts[index] = 0 if fun['win'] else droughts[index] + 1
    return night


def game_counts(game_class):
    """Get the numbers of players to rate a game with - the fewest, a typical party, and the most"""
    low, high = game_class.INFO['minPlayers'], game_class.INFO['maxPlayers']
    return sorted({low, min(high, max(low, 5)), min(high, 10)})


def main(argv=None):
    """Print the fun of each game, and of nights of games"""
    parser = argparse.ArgumentParser(prog='fun', description='How much fun are the games?')
    parser.add_argument('-g', metavar='NAME', dest='names', action='append', help='a game to rate (default is all of them)')
    parser.add_argument('-n', metavar='N', dest='games', type=int, default=12, help='the number of times to play each game')
    parser.add_argument('-r', metavar='N', dest='rollouts', type=int, default=12, help='the number of times to play the rest of a game')
    parser.add_argument('-p', metavar='N', dest='nights', type=int, default=12, help='the number of nights to play')
    args = parser.parse_args(argv)
    game_classes = [game_class for game_class in GAMES if args.names is None or game_class.INFO['name'] in args.names]

    with ProcessPoolExecutor() as pool:
        # The games
        rates = [(game_class, count) for game_class in game_classes for count in game_counts(game_class)]
        print(f'{"Game":<14}{"Players":>8}{"Fun":>6}{"Worst":>7}{"Mins":>7}'
              f'{"Involved":>10}{"Choices":>9}{"Suspense":>10}{"Glory":>7}{"Pace":>6}  Wins, from beginner to expert')
        results = pool.map(
            rate_game, *zip(*rates), repeat(args.games), repeat(args.rollouts)
        )
        for (game_class, count), players in zip(rates, results):
            averages = {name: sum(player.get(name, 0) for player in players) / count for name in (*WEIGHTS, 'fun', 'minutes')}
            worst = min(player['fun'] for player in players)
            suspense = f'{averages["suspense"]:.2f}' if count > 1 else '-'
            wins = ' '.join(f'{100 * player["win"]:.0f}%' for player in players)
            print(f'{game_class.INFO["name"]:<14}{count:>8}{averages["fun"]:>6.0f}{worst:>7.0f}{averages["minutes"]:>7.1f}'
                  f'{averages["involved"]:>10.2f}{averages["choices"]:>9.2f}{suspense:>10}{averages["glory"]:>7.2f}'
                  f'{averages["pace"]:>6.2f}  {wins}')

        # The nights
        for count in (2, 4, 6, 8) if args.nights else ():
            nights = list(pool.map(play_night, repeat(count), range(args.nights), repeat(8), repeat(args.rollouts)))
            print(f'\n{args.nights} nights of 8 games with {count} players, from beginner to expert:')
            for index in range(count):
                funs = [fun for night in nights for fun in night[index]]
                night_funs = [sum(fun['fun'] for fun in night[index]) / len(night[index]) for night in nights]
                wins = [sum(fun['win'] for fun in night[index]) for night in nights]
                print(f'  Player {index + 1}: {sum(night_funs) / len(nights):.0f} fun, {min(night_funs):.0f} on their worst night, '
                      f'had fun in {100 * sum(fun["fun"] >= FUN for fun in funs) / len(funs):.0f}% of games, '
                      f'won {sum(wins) / len(nights):.1f} a night, {sum(win == 0 for win in wins)} nights with no win')


if __name__ == '__main__': # pragma: no cover
    main()
