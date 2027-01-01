# Licensed under the MIT License
# https://github.com/craigahobbs/mobstiq/blob/main/LICENSE

"""
Conquest
"""

from functools import lru_cache
from itertools import product

from ..game import InvalidMove, TurnGame, move_int
from .conquest_map import create_map


# The number of lands, the points that it takes to win, and the extra troops that a player starts with for each player that goes before
# them - or after them, if it's negative - so that it's fair, by the number of players
SIZES = {2: (20, 100, 13), 3: (24, 75, -2), 4: (24, 60, -2), 5: (30, 55, -2), 6: (30, 45, -2)}

# The troops that each land starts with, on average
START_TROOPS = 3

# Each turn, a player gets one new troop for this many lands, and at least a few
LANDS_PER_TROOP = 2
MIN_TROOPS = 3

# Three stars are worth more troops each time that anyone has them
STARS = 3
STAR_TROOPS = (4, 6, 8, 10, 12, 15)

# The most lands that a player can take in a turn
MAX_TAKEN = 3

# The troops of a player that comes back
REBELS = 6

# The most dice that each side rolls
ATTACK_DICE = 3
DEFEND_DICE = 2


@lru_cache(maxsize=None)
def get_losses(attack_dice, defend_dice):
    """Get the chance of each number of troops that the attacker can lose in a roll - the defender loses the rest"""
    count = min(attack_dice, defend_dice)
    ways = [0] * (count + 1)
    for dice in product(range(1, 7), repeat=attack_dice + defend_dice):
        ways[count_losses(dice[:attack_dice], dice[attack_dice:])] += 1
    return [way / sum(ways) for way in ways]


def count_losses(attack, defend):
    """Compare the dice, from the highest, and get the number of troops that the attacker loses. The defender wins a tie."""
    return sum(high <= other for high, other in zip(sorted(attack, reverse=True), sorted(defend, reverse=True)))


@lru_cache(maxsize=None)
def get_odds(attackers, defenders):
    """
    Get the chance that an attack takes a land if it goes on until the end, and the average number of attackers, and of defenders,
    that are left. The attackers include the one that has to stay.
    """
    if not defenders:
        return 1, attackers, 0
    if attackers < 2:
        return 0, attackers, defenders
    attack_dice, defend_dice = min(ATTACK_DICE, attackers - 1), min(DEFEND_DICE, defenders)
    count = min(attack_dice, defend_dice)
    totals = [0, 0, 0]
    for lost, chance in enumerate(get_losses(attack_dice, defend_dice)):
        for index, value in enumerate(get_odds(attackers - lost, defenders - count + lost)):
            totals[index] += chance * value
    return tuple(totals)


class Conquest(TurnGame):
    INFO = {
        'name': 'conquest',
        'title': 'Conquest',
        'emoji': '🏰',
        'color': '#3e6b2f',
        'group': 'Table',
        'minPlayers': 2,
        'maxPlayers': 6,
        'computer': True,
        'description': 'Raise an army, roll the dice, and take over a very silly world.',
        'rules': [
            f'Each turn starts with a point for each land that you rule, and a bonus if you rule all of a realm. You get new troops, too - '
            f'one for every {LANDS_PER_TROOP} lands, and the bonus.',
            f'Then attack your neighbors, until you\'ve taken {MAX_TAKEN} lands or had enough, and move some troops.',
            f'The attacker rolls up to {ATTACK_DICE} dice, and the defender up to {DEFEND_DICE}. The highest dice fight, and then the '
            'next. The defender wins ties. One troop always stays home.',
            f'Take a land in your turn, and you get a star. {STARS} stars are worth extra troops - more each time that anyone has them.',
            'The first to enough points wins - the big screen says how many. Lost it all? You come back as rebels!'
        ]
    }


    def __init__(self, names, now, rand):
        super().__init__(names, now, rand)
        count, self.goal, extra = SIZES[len(names)]

        #: The map - its box, its lands, its realms, and the neighbors of each land
        self.box, self.lands, self.realms, self.borders = create_map(count, rand)

        #: The owner's seat of each land - None if they left the game - and its troops
        self.owners = [seat % len(names) for seat in range(count)]
        while any(self.get_realm_owner(realm) is not None for realm in self.realms):
            rand.shuffle(self.owners)
        self.troops = [1] * count
        for seat in range(len(names)):
            for _ in range(count // len(names) * (START_TROOPS - 1) + max(extra * seat, extra * (seat + 1 - len(names)))):
                self.troops[rand.choice(self.get_lands(seat))] += 1

        #: What the player is doing in their turn - "place", "attack", or "move"
        self.phase = 'place'

        #: The number of troops that the player still has to place
        self.reserves = 0

        #: The stars, by seat, the number of lands that the player has taken in this turn, and the number of times that stars were traded
        self.stars = [0] * len(names)
        self.taken = 0
        self.trades = 0

        #: The last attack
        self.battle = None

        self.start_turn()


    def get_lands(self, seat):
        """Get a player's lands"""
        return [land for land, owner in enumerate(self.owners) if owner == seat]


    def get_realm_owner(self, realm):
        """Get the seat of the player that rules all of a realm, or None"""
        owners = {self.owners[land] for land in realm['lands']}
        return owners.pop() if len(owners) == 1 else None


    def get_income(self, seat):
        """Get the points, and the troops, that a player gets if it's the start of their turn"""
        lands = self.owners.count(seat)
        bonus = sum(realm['bonus'] for realm in self.realms if self.get_realm_owner(realm) == seat)
        return lands + bonus, max(MIN_TROOPS, lands // LANDS_PER_TROOP) + bonus


    #
    # Turns
    #

    def start_turn(self):
        """Start the current player's turn"""
        seat = self.turn
        self.phase = 'place'
        self.taken = 0
        self.battle = None

        # A player with no land takes the weakest land of the player with the most
        if seat not in self.owners:
            leader = max(self.seats(), key=self.owners.count)
            land = min(self.get_lands(leader), key=lambda land: self.troops[land])
            self.owners[land] = seat
            self.troops[land] = REBELS
            self.event('explosion', f'{self.names[seat]}\'s rebels rise up in {self.lands[land]["name"]}!')

        points, self.reserves = self.get_income(seat)
        self.scores[seat] += points
        if self.scores[seat] >= self.goal:
            self.finish([seat], f'{self.names[seat]} got to {self.goal} points first')
            return
        if self.stars[seat] >= STARS:
            self.stars[seat] -= STARS
            self.reserves += STAR_TROOPS[min(self.trades, len(STAR_TROOPS) - 1)]
            self.trades += 1


    def end_turn(self):
        """End the current player's turn"""
        if self.taken:
            self.stars[self.turn] += 1
        self.turn = self.next_seat(self.turn)
        self.start_turn()


    def left(self, seat):
        # No one rules the player's lands, but their troops are still there
        self.owners = [None if owner == seat else owner for owner in self.owners]
        if seat == self.turn:
            self.taken = 0
            self.end_turn()


    def take_turn(self, move):
        if self.phase == 'place':
            self.place(move)
        elif move.get('done') is True:
            if self.phase == 'attack' and self.get_moves():
                self.phase = 'move'
            else:
                self.end_turn()
        elif self.phase == 'attack':
            self.attack(move)
        else:
            self.move_troops(move)


    def place(self, move):
        """Place some of the new troops"""
        land = move_int(move, 'place', len(self.lands))
        count = move_int(move, 'count', self.reserves + 1)
        if self.owners[land] != self.turn or not count:
            raise InvalidMove("The troops can't go there")
        self.troops[land] += count
        self.reserves -= count
        self.event('blip')
        if not self.reserves:
            self.phase = 'attack'
            self.check_attacks()


    def get_attacks(self):
        """Get the lands that the current player can attack, as a map of land to the map of each neighbor to the chance to take it"""
        attacks = {}
        for land in self.get_lands(self.turn):
            if self.troops[land] > 1 and self.taken < MAX_TAKEN:
                targets = {
                    other: get_odds(self.troops[land], self.troops[other])[0]
                    for other in sorted(self.borders[land]) if self.owners[other] != self.turn
                }
                if targets:
                    attacks[land] = targets
        return attacks


    def check_attacks(self):
        """Go on if the current player can't attack"""
        if not self.get_attacks():
            self.take_turn({'done': True})


    def attack(self, move):
        """Attack a neighbor, once or until it's over"""
        source, target = move_int(move, 'from', len(self.lands)), move_int(move, 'to', len(self.lands))
        if target not in self.get_attacks().get(source, ()):
            raise InvalidMove("The land can't be attacked")
        seat, enemy = self.turn, self.owners[target]
        start = self.troops[source], self.troops[target]
        while True:
            attack = sorted((self.rand.randint(1, 6) for _ in range(min(ATTACK_DICE, self.troops[source] - 1))), reverse=True)
            defend = sorted((self.rand.randint(1, 6) for _ in range(min(DEFEND_DICE, self.troops[target]))), reverse=True)
            lost = count_losses(attack, defend)
            self.troops[source] -= lost
            self.troops[target] -= min(len(attack), len(defend)) - lost
            if move.get('all') is not True or self.troops[source] == 1 or not self.troops[target]:
                break
        is_taken = not self.troops[target]
        self.battle = {
            'from': source,
            'to': target,
            'seats': [seat, enemy],
            'dice': [attack, defend],
            'lost': [start[0] - self.troops[source], start[1] - self.troops[target]],
            'taken': is_taken
        }
        self.event('explosion' if is_taken else 'hit')
        if is_taken:
            self.take_land(source, target, enemy)
        self.check_attacks()


    def take_land(self, source, target, enemy):
        """The current player takes a land. Everyone but one goes there."""
        seat = self.turn
        self.owners[target] = seat
        self.troops[target] = self.troops[source] - 1
        self.troops[source] = 1
        self.taken += 1
        realm = next(realm for realm in self.realms if target in realm['lands'])
        if self.get_realm_owner(realm) == seat:
            self.event('powerup', f'{self.names[seat]} rules {realm["name"]}!')
        elif enemy is not None and enemy not in self.owners:
            self.event('gameover', f'{self.names[enemy]} has nowhere left to go!')


    def get_moves(self):
        """Get where the current player's troops can go, as a map of land to the lands that it's connected to by their own"""
        moves = {}
        lands = self.get_lands(self.turn)
        for land in lands:
            if self.troops[land] > 1:
                near = {land}
                edge = [land]
                while edge:
                    edge = [other for other in lands if other not in near and self.borders[other] & set(edge)]
                    near.update(edge)
                if len(near) > 1:
                    moves[land] = sorted(near - {land})
        return moves


    def move_troops(self, move):
        """Move troops from one land to another, which ends the turn"""
        source, target = move_int(move, 'from', len(self.lands)), move_int(move, 'to', len(self.lands))
        count = move_int(move, 'count', self.troops[source])
        if target not in self.get_moves().get(source, ()) or not count:
            raise InvalidMove("The troops can't go there")
        self.troops[source] -= count
        self.troops[target] += count
        self.event('blip')
        self.end_turn()


    #
    # State
    #

    def prompt(self, seat):
        if seat is None:
            return 'Your lands and realms score points at the start of your turn, so hold on to them'
        points, _ = self.get_income(seat)
        return None if seat == self.turn else f'You\'ll get {points} points at the start of your turn, if you hold what you have'


    def view(self, seat):
        view = {
            'box': self.box,
            'lands': [
                {**land, 'owner': owner, 'troops': troops} for land, owner, troops in zip(self.lands, self.owners, self.troops)
            ],
            'realms': [{**realm, 'owner': self.get_realm_owner(realm)} for realm in self.realms],
            'goal': self.goal,
            'phase': self.phase,
            'turn': self.turn,
            'reserves': self.reserves,
            'incomes': [self.get_income(other) for other in range(len(self.names))],
            'stars': self.stars,
            'battle': self.battle
        }

        # What the current player can do
        if seat == self.turn and self.winners is None:
            if self.phase == 'attack':
                view['left'] = MAX_TAKEN - self.taken
                view['attacks'] = {
                    str(land): {str(other): round(100 * chance) for other, chance in targets.items()}
                    for land, targets in self.get_attacks().items()
                }
            elif self.phase == 'move':
                view['moves'] = {str(land): targets for land, targets in self.get_moves().items()}
        return view
