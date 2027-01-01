# Licensed under the MIT License
# https://github.com/craigahobbs/mobstiq/blob/main/LICENSE

"""
Backgammon

Each player has their own list of how many of their checkers are on each point. The points are numbered the way that the player moves -
24 is the farthest, one is the last before their checkers are off the board, zero is off the board, and 25 is the bar. A player's
point is the other player's point 25 minus it.
"""

from ..game import COLORS, InvalidMove, TurnGame, move_int


# The points off the board, and the bar where a checker that's hit waits. A checker is home if it's on this point or lower.
OFF = 0
BAR = 25
HOME = 6

# The number of each player's checkers, and where they start
CHECKERS = 15
START = {24: 2, 13: 5, 8: 3, 6: 5}


def get_sources(own, other, die):
    """Get the points that a player can move a checker from with a die, from the farthest"""
    if own[BAR]:
        return [BAR] if other[die] < 2 else []
    points = [point for point in range(BAR - 1, OFF, -1) if own[point]]

    # A checker moves off the board only if they're all home. A die that's too high moves the farthest one.
    return [
        point for point in points
        if (other[BAR - point + die] < 2 if point > die else points[0] <= HOME and point in (die, points[0]))
    ]


def move_checker(own, other, source, die):
    """Get both players' checkers after a player moves one of theirs with a die, and whether it hit the other player's"""
    own, other = list(own), list(other)
    target = max(OFF, source - die)
    own[source] -= 1
    own[target] += 1
    is_hit = target != OFF and other[BAR - target] == 1
    if is_hit:
        other[BAR - target] = 0
        other[BAR] += 1
    return own, other, is_hit


def count_moves(own, other, dice, farthest=BAR):
    """
    Get the most of the dice that a player can use. The order of the moves of a double doesn't matter, so it's from the farthest
    checker to the nearest.
    """
    best = 0
    for index, die in enumerate(dice):
        if die not in dice[:index]:
            rest = dice[:index] + dice[index + 1:]
            for source in get_sources(own, other, die):
                if source <= farthest:
                    after = move_checker(own, other, source, die)
                    best = max(best, 1 + count_moves(after[0], after[1], rest, source if die in rest else BAR))
                    if best == len(dice):
                        return best
    return best


def legal_moves(own, other, dice):
    """
    Get a player's moves, as a map of point to the map of each point that a checker there can move to and the die that it takes. As
    many of the dice as possible must be used. If it's only one or the other, it must be the higher.
    """
    moves = []
    for die in sorted(set(dice)):
        rest = list(dice)
        rest.remove(die)
        for source in get_sources(own, other, die):
            after = move_checker(own, other, source, die)
            moves.append((1 + count_moves(after[0], after[1], rest), source, die))
    most = max((count for count, _, _ in moves), default=0)
    moves = [(source, die) for count, source, die in moves if count == most]
    if most == 1 and len(dice) > 1:
        highest = max(die for _, die in moves)
        moves = [(source, die) for source, die in moves if die == highest]

    # If either die moves a checker off the board, it's the lower
    targets = {}
    for source, die in moves:
        targets.setdefault(source, {}).setdefault(max(OFF, source - die), die)
    return targets


def count_pips(own):
    """Get how far a player's checkers have to go"""
    return sum(point * count for point, count in enumerate(own))


class Backgammon(TurnGame):
    INFO = {
        'name': 'backgammon',
        'title': 'Backgammon',
        'emoji': '🔺',
        'color': '#8e3b1f',
        'group': 'Classics',
        'minPlayers': 2,
        'maxPlayers': 2,
        'computer': True,
        'description': 'Roll the dice, race around the board, and send them back to the start.',
        'rules': [
            'Roll, and then move a checker for each of the dice. A double moves four times.',
            "You can't land where they have two or more. If they have just one there, you hit it, and it starts over from the bar.",
            "If you're on the bar, that checker has to come back in first.",
            'Get all of your checkers home, to your last six points, and then off the board. The first to get them all off wins.'
        ]
    }
    SCORED = False


    def __init__(self, names, now, rand):
        super().__init__(names, now, rand)

        #: The number of each player's checkers on each point, by seat
        self.checkers = [[START.get(point, 0) for point in range(BAR + 1)] for _ in names]

        #: The player that rolled last, their dice, those that they haven't used, and where they moved to
        self.roller = None
        self.dice = []
        self.left_dice = []
        self.last = []

        #: The player that couldn't move with the last roll, if any
        self.stuck = None

        #: The current player's moves, or empty if they haven't rolled
        self.moves = {}


    def take_turn(self, move):
        if not self.moves:
            if move.get('roll') is not True:
                raise InvalidMove('Roll the dice first')
            self.roll()
            return

        # Move the checker
        source, target = move_int(move, 'from', BAR + 1), move_int(move, 'to', BAR + 1)
        if target not in self.moves.get(source, ()):
            raise InvalidMove("The checker can't move there")
        own, other = self.turn, 1 - self.turn
        die = self.moves[source][target]
        self.left_dice.remove(die)
        self.checkers[own], self.checkers[other], is_hit = move_checker(self.checkers[own], self.checkers[other], source, die)
        self.last = [*self.last, target]
        self.event('hit' if is_hit else 'coin' if target == OFF else 'drumTomMid')
        if self.checkers[own][OFF] == CHECKERS:
            self.moves = {}
            self.finish([own], self.get_summary(other))
        else:
            self.find_moves()


    def roll(self):
        """The current player rolls the dice. The first roll of the game is never a double."""
        dice = self.rand.sample(range(1, 7), 2) if self.roller is None else [self.rand.randint(1, 6) for _ in range(2)]
        is_double = dice[0] == dice[1]
        self.roller = self.turn
        self.dice = dice * 2 if is_double else dice
        self.left_dice = list(self.dice)
        self.last = []
        self.stuck = None
        self.event('drumSnare', f'Double {("ones", "twos", "threes", "fours", "fives", "sixes")[dice[0] - 1]}!' if is_double else None)
        self.find_moves()


    def find_moves(self):
        """Find what the current player can do next. If it's nothing, it's the other player's turn."""
        self.moves = legal_moves(self.checkers[self.turn], self.checkers[1 - self.turn], self.left_dice)
        if not self.moves:
            if self.left_dice == self.dice:
                self.stuck = self.turn
                self.event('powerdown', f"{self.names[self.turn]} can't move!")
            self.turn = self.next_seat(self.turn)


    def get_summary(self, loser):
        """Get how badly a player lost"""
        checkers = self.checkers[loser]
        if checkers[OFF]:
            left = CHECKERS - checkers[OFF]
            return f'{self.names[loser]} had {left} checker{"" if left == 1 else "s"} left'
        if any(checkers[BAR - HOME:]):
            return f"It's a backgammon! {self.names[loser]} didn't get away in time."
        return f"It's a gammon! {self.names[loser]} didn't get a single checker off."


    def prompt(self, seat):
        if seat is None:
            return 'Get all of your checkers around the board, and off of it. Land on one that\'s alone to send it back.'
        stuck = f'{self.names[self.stuck]} can\'t move. ' if self.stuck is not None and self.stuck != seat else ''
        if seat != self.turn:
            return 'You can\'t move!' if self.stuck == seat else f'You\'re {COLORS[seat]}'
        if not self.moves:
            return f'{stuck}Roll the dice!'
        if self.checkers[seat][BAR]:
            return 'You were hit! That checker has to come back in first.'
        if any(OFF in targets for targets in self.moves.values()):
            return 'They\'re all home. Take them off the board!'
        return f'You\'re {COLORS[seat]}. Tap a checker, and then where it goes. Home is at the bottom right.'


    def view(self, seat):
        # A die that's used is dim
        unused = list(self.left_dice)
        dice = []
        for die in self.dice:
            dice.append([die, die not in unused])
            if die in unused:
                unused.remove(die)
        return {
            'checkers': self.checkers,
            'pips': [count_pips(checkers) for checkers in self.checkers],
            'roller': self.roller,
            'dice': dice,
            'last': self.last,
            'rolling': not self.moves,
            'moves': {str(source): list(targets) for source, targets in self.moves.items()} if seat == self.turn else {}
        }
