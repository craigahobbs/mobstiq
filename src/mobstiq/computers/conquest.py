# Licensed under the MIT License
# https://github.com/craigahobbs/mobstiq/blob/main/LICENSE

"""
The Conquest computer player

It plans a campaign - from one of its lands to the next, for as long as it's worth it - and makes the first attack. Then it plans again,
with whatever's left.
"""

from collections import namedtuple

from ..games.conquest import MAX_TAKEN, get_odds


# What things are worth, compared to a land:
#
# - troop - a troop
# - part - the part of a realm's bonus for having some of it
# - whole - the part of a realm's bonus for having all of it
# - spoil - the part of a realm's bonus for taking it from someone else
# - star - the first land that's taken in a turn
# - leader - taking a land from someone that's about to win
# - danger - how many troops it takes to hold a land, for each of an enemy's next door
# - hope - the lowest chance that's worth a try
Weights = namedtuple('Weights', ('troop', 'part', 'whole', 'spoil', 'star', 'leader', 'danger', 'hope'))
WEIGHTS = Weights(0.42, 1.27, 0.85, 1.16, 1.38, 2.2, 0.39, 0.26)

# The levels, from easy to hard - the number of lands in a campaign, and how often it does just anything
LEVELS = ((1, 0.6), (2, 0.15), (3, 0))


class Planner:
    """Plans a player's turn"""

    def __init__(self, game, seat, depth, weights=WEIGHTS):
        self.game = game
        self.seat = seat
        self.depth = min(depth, MAX_TAKEN - game.taken)
        self.weights = weights
        self.realms = {land: realm for realm in game.realms for land in realm['lands']}

        # Whose realms are whole, and how close everyone is to winning
        self.rulers = {realm['name']: game.get_realm_owner(realm) for realm in game.realms}
        self.closeness = [(score / game.goal) ** 2 for score in game.scores]


    def get_threat(self, land, taken=()):
        """Get the most troops of an enemy next door"""
        game = self.game
        return max((
            game.troops[other] for other in game.borders[land] if game.owners[other] != self.seat and other not in taken
        ), default=0)


    def get_hold(self, land, troops, taken=()):
        """Get the chance that the player still has a land when their next turn starts"""
        danger = self.weights.danger * (self.get_threat(land, taken) - 1)
        return troops / (troops + danger) if danger > 0 else 1


    def get_worth(self, land):
        """Get what holding a land is worth"""
        realm = self.realms[land]
        return 1 + (self.weights.whole * realm['bonus'] / 2 if self.rulers[realm['name']] == self.seat else 0)


    def get_prize(self, land, taken):
        """Get what taking a land is worth, once the player has taken some others - and what it's worth if they hold it, too"""
        game, weights = self.game, self.weights
        realm = self.realms[land]
        size = len(realm['lands'])
        have = sum(game.owners[other] == self.seat or other in taken for other in realm['lands'])
        prize = 0 if taken or game.taken else weights.star
        ruler = self.rulers[realm['name']]
        if ruler is not None and not set(taken) & set(realm['lands']):
            prize += weights.spoil * realm['bonus']
        if game.owners[land] is not None:
            prize += weights.leader * self.closeness[game.owners[land]]
        return prize, 1 + realm['bonus'] * (weights.whole if have == size - 1 else weights.part * have / size)


    def plan(self, source, troops, taken=()):
        """
        Get what the best campaign from a land is worth, and its first target. It's worth nothing, with no target, if it's best to stay.
        """
        game = self.game
        best, best_target = 0, None
        if len(taken) < self.depth and troops > 1:
            hold = self.get_hold(source, troops, taken)
            for target in sorted(game.borders[source]):
                if game.owners[target] != self.seat and target not in taken:
                    chance, left, _ = get_odds(round(troops), game.troops[target])
                    if chance >= self.weights.hope:
                        after = (*taken, target)
                        arrived = max(1, left / chance - 1)
                        prize, worth = self.get_prize(target, taken)
                        more = self.plan(target, arrived, after)[0]
                        value = chance * (prize + worth * self.get_hold(target, arrived, after) + more)

                        # Only one troop stays behind
                        value -= self.weights.troop * (troops - left) + hold - self.get_hold(source, 1, after)
                        if value > best:
                            best, best_target = value, target
        return best, best_target


def choose(game, seat, level, rand, weights=WEIGHTS):
    """Choose a move for a player, at a level. If the level is None, it's the best move."""
    depth, wild = LEVELS[-1 if level is None else level]
    planner = Planner(game, seat, depth, weights)
    if level is not None and rand.random() < wild:
        return choose_wild(game, planner, rand)
    if game.phase == 'place':
        # Go where the troops can do the most, or where they're needed the most
        def get_gain(land):
            troops, more = game.troops[land], game.troops[land] + game.reserves
            return max(0, planner.plan(land, more)[0] - planner.plan(land, troops)[0]) + \
                planner.get_worth(land) * (planner.get_hold(land, more) - planner.get_hold(land, troops))
        return {'place': max(game.get_lands(seat), key=get_gain), 'count': game.reserves}
    if game.phase == 'attack':
        plans = {land: planner.plan(land, game.troops[land]) for land in game.get_attacks()}
        source = max(plans, key=lambda land: plans[land][0])
        target = plans[source][1]
        return {'done': True} if target is None else {'from': source, 'to': target, 'all': True}
    return choose_move(game, planner)


def choose_wild(game, planner, rand):
    """Choose anything that isn't hopeless"""
    if game.phase == 'place':
        lands = [land for land in game.get_lands(planner.seat) if planner.get_threat(land)]
        return {'place': rand.choice(lands), 'count': game.reserves}
    attacks = [
        {'from': land, 'to': target, 'all': True}
        for land, targets in game.get_attacks().items() for target, chance in targets.items() if chance > 0.4
    ] if game.phase == 'attack' else []
    return rand.choice([*attacks, {'done': True}])


def choose_move(game, planner):
    """Choose the troops to move - from where they aren't needed to where they are"""
    best, best_move = 0, {'done': True}
    for source, targets in game.get_moves().items():
        troops = game.troops[source]
        for count in sorted({troops - 1, troops // 2}):
            loss = planner.get_worth(source) * (planner.get_hold(source, troops) - planner.get_hold(source, troops - count))
            for target in targets:
                gain = planner.get_worth(target) * (
                    planner.get_hold(target, game.troops[target] + count) - planner.get_hold(target, game.troops[target])
                )
                if gain - loss > best:
                    best, best_move = gain - loss, {'from': source, 'to': target, 'count': count}
    return best_move
