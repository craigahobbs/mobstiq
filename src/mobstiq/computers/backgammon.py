# Licensed under the MIT License
# https://github.com/craigahobbs/mobstiq/blob/main/LICENSE

"""
The Backgammon computer player

It looks at everywhere that its dice could leave the board, and picks the one with the best chance to win. There's no use in looking
far ahead, because no one knows what the dice will do. The hard level looks at what the other player would do with each roll.
"""

import math
import operator

from ..games.backgammon import BAR, CHECKERS, HOME, OFF, get_sources, move_checker


# How often each level, from easy to hard, just moves anything
WILD = (0.35, 0.05, 0)

# The number of the best-looking plays that the hard level thinks more about
CLOSE_LOOKS = 6

# The rolls, and how many of the 36 ways that the dice can land are each
ROLLS = [((low, high), 2) for high in range(1, 7) for low in range(1, high)] + [((die,) * 4, 1) for die in range(1, 7)]

# The number of the 36 ways that the dice can land that hit a checker that's a distance away
SHOTS = (0, 11, 12, 14, 15, 15, 17, 6, 6, 5, 3, 2, 3, 0, 0, 1, 1, 0, 1, 0, 1, 0, 0, 0, 1, 0)

# The weights of what makes a position good, or bad, for the player that just moved - see "get_features". They're from the computer
# playing itself, thousands of times.
RACE_WEIGHTS = (-0.735, 0.956, 3.114)
WEIGHTS = (
    -0.048, 0.234,
    0.222, -0.236, 0.088, 0.024, 0.146, -0.215, 0.033, 0.016, -0.330, -0.151, -0.005, -0.182, -0.016,
    -0.226, 0.236, -0.114, -0.002, -0.149, 0.132, -0.027, -0.007, 0.371, 0.216, -0.007, 0.276, -0.022
)


def get_plays(checkers, others, dice):
    """
    Get the ways that a player can use their dice, as a map of both players' checkers after to the first move's point and die. If
    they can't move, it's only the position that it is now. See "legal_moves".
    """
    is_double = dice[0] == dice[-1]
    best = {}
    for order in (dice,) if is_double else (dice, dice[::-1]):
        # Take another move from each position, while there is one. A double's moves are from the farthest checker to the nearest.
        plays = {(tuple(checkers), tuple(others)): (None, BAR)}
        count = 0
        for die in order:
            after = {}
            for (play_own, play_other), (first, farthest) in plays.items():
                for source in get_sources(play_own, play_other, die):
                    if source <= farthest or not is_double:
                        after_own, after_other, _ = move_checker(play_own, play_other, source, die)
                        after.setdefault((tuple(after_own), tuple(after_other)), (first or (source, die), source))
            if not after:
                break
            plays = after
            count += 1

        # Use as many of the dice as possible - or if it's only one, the higher
        best.setdefault((count, order[0] if count == 1 else 0), {}).update(plays)
    return {position: first for position, (first, _) in best[max(best)].items()}


def get_side(checkers, others):
    """
    Get how far a player's checkers have to go, and what's good and bad about where they are, for a player that still has to get past
    the other's - the checkers that are off, and on the bar, the home points that are blocked, those that matter if there's a checker
    to keep on the bar, the blocked points that are the best to have, the longest wall in the other player's way, the checkers that
    are far behind, whether they have somewhere safe to land, the checkers that are piled up, and those that could be hit
    """
    pips = made = good = stacked = back = deep = anchor = run = prime = risk = loss = 0
    farthest = max(point for point in range(BAR + 1) if others[point])
    for point in range(1, BAR + 1):
        count = checkers[point]
        if not count:
            run = 0
            continue
        pips += point * count
        if point >= BAR - HOME:
            back += count
        if point == BAR:
            break
        if count > 1:
            run += 1
            if 4 <= point <= 8:
                good += 1
            if point <= HOME:
                made += 1
            elif point >= 22:
                deep = 1
            elif point >= 18:
                anchor = 1
            if count > 3:
                stacked += count - 3
            if run > prime and farthest > BAR - point:
                prime = run
        else:
            run = 0
            miss = 1
            for enemy in range(BAR - point + 1, farthest + 1):
                if others[enemy]:
                    miss *= 1 - SHOTS[enemy - BAR + point] / 36
            risk += 1 - miss
            loss += (1 - miss) * (BAR - point)
    return pips, (
        checkers[OFF], checkers[BAR], made, made * others[BAR], good, checkers[7] > 1, prime * prime, back, deep, anchor,
        stacked, risk, loss
    )


def get_features(own, other):
    """
    Get what matters about a position, as a tuple of whether it's a race - the players' checkers are past each other - and the values
    that are weighed
    """
    farthest = max(point for point in range(BAR + 1) if own[point])
    if farthest + max(point for point in range(BAR + 1) if other[point]) < BAR:
        own_pips = other_pips = 0
        for point in range(1, BAR):
            own_pips += point * own[point]
            other_pips += point * other[point]
        size = math.sqrt(own_pips + other_pips + 1)
        return True, (1, (other_pips - own_pips) / size, (own[OFF] - other[OFF]) / size)
    own_pips, own_side = get_side(own, other)
    other_pips, other_side = get_side(other, own)
    return False, (1, (other_pips - own_pips) / math.sqrt(own_pips + other_pips), *own_side, *other_side)


def get_chance(checkers, others):
    """Get the chance that a player wins, from zero to one, once they've moved and it's the other player's turn"""
    if checkers[OFF] == CHECKERS:
        return 1
    is_race, features = get_features(checkers, others)
    total = sum(map(operator.mul, RACE_WEIGHTS if is_race else WEIGHTS, features))
    return 1 / (1 + math.exp(-total))


def look_closer(own, other):
    """Get the chance that a player wins, once they've moved, from what the other player would do with each roll"""
    if own[OFF] == CHECKERS:
        return 1
    chance = 0
    for dice, ways in ROLLS:
        chance += ways * (1 - max(get_chance(after_other, after_own) for after_other, after_own in get_plays(other, own, dice)))
    return chance / 36


def choose(game, seat, level, rand):
    """Choose a move for a player, at a level. If the level is None, it's the best move."""
    if not game.moves:
        return {'roll': True}
    if level is not None and rand.random() < WILD[level]:
        source = rand.choice(list(game.moves))
        return {'from': source, 'to': rand.choice(list(game.moves[source]))}
    plays = get_plays(game.checkers[seat], game.checkers[1 - seat], tuple(game.left_dice))
    ranks = sorted(plays, key=lambda play: get_chance(*play), reverse=True)
    best = ranks[0]
    if level is None or level == len(WILD) - 1:
        best = max(ranks[:CLOSE_LOOKS], key=lambda play: look_closer(*play))
    source, die = plays[best]
    return {'from': source, 'to': max(OFF, source - die)}
