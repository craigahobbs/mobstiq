# Licensed under the MIT License
# https://github.com/craigahobbs/mobstiq/blob/main/LICENSE

"""
The parts of the machines in The Contraption

Each part is a puzzle that's made up at random. A part's state is JSON, so that it can be saved. It's always made from its solution, so
there always is one, and "get_step" is the next move toward it.
"""

from dataclasses import dataclass
import math
from operator import mul

from ..game import InvalidMove, move_choice, move_int


@dataclass
class Part:
    """A part of a machine"""

    # The part's kind - it's the name that the front-end knows it by
    KIND = None

    state: dict


    @staticmethod
    def create(level, rand):
        """Make up a part, and get its state. The level is from one, and higher is harder."""


    def move(self, move):
        """The player does something. It raises InvalidMove if they can't."""


    def is_solved(self):
        """Does the part work?"""


    def get_step(self):
        """Get a move that's toward the solution"""


    def view(self):
        """Get what the screens show"""


#
# Gears
#


# The size of the gears' board, and the radii of the gears. A gear has four teeth for each three of its radius, so they always mesh.
GEARS_WIDTH = 100
GEARS_HEIGHT = 84
RADII = (6, 9, 12)

# Gears turn each other if their distance is their radii, give or take
MESH = 0.5

# The least space between gears that shouldn't touch
SPACE = 2


def get_teeth(radius):
    """Get the number of a gear's teeth"""
    return radius * 4 // 3


class Gears(Part):
    """
    Put gears on pegs, so that the gear that turns turns the last one - in the right direction. The first gear is the one that turns, and
    the second is the last. The others have a peg, or None if they're in the box.
    """

    KIND = 'gears'


    @staticmethod
    def create(level, rand):
        count = min(6, 2 + (level + 1) // 2)
        while True:
            # Build the gears that work, one next to the other
            chain = [(12, rand.randint(20, GEARS_HEIGHT - 20), 9)]
            for _ in range(count + 1):
                x, y, last = chain[-1]
                radius = rand.choice(RADII)
                angle = math.radians(rand.uniform(-80, 80))
                x, y = round(x + (last + radius) * math.cos(angle), 2), round(y + (last + radius) * math.sin(angle), 2)
                if not (radius + 1 < x < GEARS_WIDTH - radius - 1 and radius + 1 < y < GEARS_HEIGHT - radius - 1) or any(
                        math.dist((x, y), (other_x, other_y)) < radius + other + SPACE for other_x, other_y, other in chain[:-1]
                ):
                    break
                chain.append((x, y, radius))
            if len(chain) < count + 2 or chain[-1][0] < GEARS_WIDTH * 0.7:
                continue

            # Add some pegs, and some gears, that aren't needed
            pegs = [[x, y] for x, y, _ in chain[1:-1]]
            ends = [chain[0], chain[-1]]
            for _ in range(200):
                peg = [rand.randint(8, GEARS_WIDTH - 8), rand.randint(8, GEARS_HEIGHT - 8)]
                if len(pegs) < count + 1 + level // 2 and all(math.dist(peg, other) > 7 for other in pegs) and all(
                        math.dist(peg, end[:2]) > end[2] + 7 for end in ends
                ):
                    pegs.append(peg)
            radii = [radius for _, _, radius in chain[1:-1]] + [rand.choice(RADII) for _ in range(1 + level // 4)]
            order = rand.sample(range(len(radii)), len(radii))
            peg_order = rand.sample(range(len(pegs)), len(pegs))
            return {
                'pegs': [pegs[peg] for peg in peg_order],
                'gears': [[radii[gear], None] for gear in order],
                'ends': [list(end) for end in ends],
                'direction': 1 if len(chain) % 2 else -1,
                'solution': [peg_order.index(gear) if gear < count else None for gear in order]
            }


    def get_places(self):
        """Get where each gear is - its x, y, and radius, or None if it's in the box. The ends are first."""
        state = self.state
        return [*state['ends'], *(
            None if peg is None else [*state['pegs'][peg], radius] for radius, peg in state['gears']
        )]


    def can_fit(self, gear, peg):
        """Is there room for a gear on a peg?"""
        x, y = self.state['pegs'][peg]
        radius = self.state['gears'][gear][0]
        return not any(
            math.dist((x, y), place[:2]) < radius + place[2] - MESH
            for other, place in enumerate(self.get_places()) if place is not None and other != gear + 2
        )


    def get_turns(self):
        """
        Get how each gear turns - 1 for clockwise, -1, or zero - and the angle that it starts at, in degrees, so that the teeth mesh. If
        they're jammed, it's None.
        """
        places = self.get_places()
        turns = [0] * len(places)
        angles = [0] * len(places)
        turns[0] = 1
        edge = [0]
        while edge:
            gear = edge.pop()
            x, y, radius = places[gear]
            for other, place in enumerate(places):
                if place is not None and other != gear and abs(math.dist((x, y), place[:2]) - radius - place[2]) < MESH:
                    if turns[other] == turns[gear]:
                        return None
                    if not turns[other]:
                        turns[other] = -turns[gear]
                        edge.append(other)

                        # Where it's touched, one has a tooth and the other has a gap
                        touch = math.degrees(math.atan2(place[1] - y, place[0] - x))
                        tooth, other_tooth = 360 / get_teeth(radius), 360 / get_teeth(place[2])
                        part = (touch - angles[gear]) / tooth
                        angles[other] = round((touch + 180 + (part - 0.5) * other_tooth) % 360, 1)
        return list(zip(turns, angles))


    def move(self, move):
        gears = self.state['gears']
        gear = move_int(move, 'gear', len(gears))
        if 'peg' not in move:
            if gears[gear][1] is None:
                raise InvalidMove('The gear is in the box')
            gears[gear][1] = None
            return
        peg = move_int(move, 'peg', len(self.state['pegs']))
        if peg in (other for _, other in gears) or not self.can_fit(gear, peg):
            raise InvalidMove("The gear doesn't fit")
        gears[gear][1] = peg


    def is_solved(self):
        turns = self.get_turns()
        return turns is not None and turns[1][0] == self.state['direction']


    def get_step(self):
        gears, solution = self.state['gears'], self.state['solution']

        # Gears of the same size are the same
        needs = sorted((gears[gear][0], peg) for gear, peg in enumerate(solution) if peg is not None)
        for gear, (radius, peg) in enumerate(gears):
            if peg is not None:
                if (radius, peg) not in needs:
                    return {'gear': gear}
                needs.remove((radius, peg))
        radius, peg = needs[0]
        return {'gear': next(gear for gear, (other, at) in enumerate(gears) if other == radius and at is None), 'peg': peg}


    def view(self):
        turns = self.get_turns()
        state = self.state
        pegs = range(len(state['pegs']))
        taken = {peg for _, peg in state['gears']}
        return {
            'width': GEARS_WIDTH,
            'height': GEARS_HEIGHT,
            'pegs': state['pegs'],
            'gears': [
                {
                    'radius': radius,
                    'peg': peg,
                    'fits': [other for other in pegs if other not in taken and self.can_fit(gear, other)]
                }
                for gear, (radius, peg) in enumerate(state['gears'])
            ],
            'ends': state['ends'],
            'direction': state['direction'],
            'turns': turns,
            'wrong': turns is not None and turns[1][0] == -state['direction']
        }


#
# Pipes
#


# The directions - up, right, down, and left. A pipe is the sum of the bits of the directions that it goes in.
STEPS = ((-1, 0), (0, 1), (1, 0), (0, -1))


def turn_pipe(pipe):
    """Turn a pipe a quarter turn, clockwise"""
    return (pipe << 1 | pipe >> 3) & 15


class Pipes(Part):
    """Turn the pipes until there's steam in all of them. It comes in at the left of a row."""

    KIND = 'pipes'


    @staticmethod
    def create(level, rand):
        columns, rows = min(6, 3 + (level + 2) // 3), min(7, 4 + level // 3)
        pipes = [0] * (rows * columns)
        source = rand.randrange(rows) * columns

        # Grow a tree from the source that goes everywhere, with no more than three ways out of a pipe
        grown = [source]
        pipes[source] = 8
        while len(grown) < len(pipes):
            cell = rand.choice(grown)
            direction = rand.randrange(4)
            other = Pipes.get_near(cell, direction, rows, columns)
            if other is not None and not pipes[other] and bin(pipes[cell]).count('1') < 3:
                pipes[cell] |= 1 << direction
                pipes[other] |= 1 << (direction + 2) % 4
                grown.append(other)

        # Turn most of them - the rest are stuck, which helps
        stuck = sorted(rand.sample(range(len(pipes)), len(pipes) // 8))
        solution = list(pipes)
        part = Pipes({'rows': rows, 'columns': columns, 'source': source, 'pipes': pipes, 'stuck': stuck, 'solution': solution})
        while part.is_solved():
            for cell, _ in enumerate(pipes):
                if cell not in stuck:
                    for _ in range(rand.randrange(4)):
                        pipes[cell] = turn_pipe(pipes[cell])
        return part.state


    @staticmethod
    def get_near(cell, direction, rows, columns):
        """Get the cell next to another, or None if it's off of the board"""
        row, column = cell // columns + STEPS[direction][0], cell % columns + STEPS[direction][1]
        return row * columns + column if 0 <= row < rows and 0 <= column < columns else None


    def get_steam(self):
        """Get the pipes that have steam in them"""
        rows, columns, pipes, source = (self.state[name] for name in ('rows', 'columns', 'pipes', 'source'))
        steam = {source} if pipes[source] & 8 else set()
        edge = list(steam)
        while edge:
            cell = edge.pop()
            for direction in range(4):
                other = Pipes.get_near(cell, direction, rows, columns)
                if pipes[cell] >> direction & 1 and other not in steam and other is not None and pipes[other] >> (direction + 2) % 4 & 1:
                    steam.add(other)
                    edge.append(other)
        return steam


    def move(self, move):
        pipes = self.state['pipes']
        cell = move_int(move, 'pipe', len(pipes))
        if cell in self.state['stuck']:
            raise InvalidMove('The pipe is stuck')
        pipes[cell] = turn_pipe(pipes[cell])


    def is_solved(self):
        return len(self.get_steam()) == len(self.state['pipes'])


    def get_step(self):
        pipes, solution = self.state['pipes'], self.state['solution']
        return {'pipe': next(cell for cell, pipe in enumerate(pipes) if pipe != solution[cell])}


    def view(self):
        return {**{name: value for name, value in self.state.items() if name != 'solution'}, 'steam': sorted(self.get_steam())}


#
# Levers
#


class Levers(Part):
    """Pull the levers until all of the bolts are open. Each lever moves some of the bolts, and the player has to find out which."""

    KIND = 'levers'


    @staticmethod
    def create(level, rand):
        count = min(7, 3 + (level + 1) // 2)
        while True:
            links = [sorted(rand.sample(range(count), rand.randint(1 if lever < count // 2 else 2, 3))) for lever in range(count)]
            part = Levers({'links': links, 'bolts': [1] * count, 'levers': [0] * count, 'left': [], 'pulled': []})
            for lever in rand.sample(range(count), rand.randint(2, count - 1)):
                part.move({'lever': lever})
            part.state['levers'] = [0] * count
            part.state['pulled'] = []

            # Each lever does something else, each bolt can be moved, and it's not almost done
            if len(set(map(tuple, links))) == count and len({bolt for bolts in links for bolt in bolts}) == count and \
               sum(part.state['bolts']) < count - 1:
                return part.state


    def move(self, move):
        state = self.state
        lever = move_int(move, 'lever', len(state['levers']))
        state['levers'][lever] ^= 1
        for bolt in state['links'][lever]:
            state['bolts'][bolt] ^= 1

        # The levers that still have to be pulled, and those that the player knows about
        state['left'] = sorted(set(state['left']) ^ {lever})
        state['pulled'] = sorted({*state['pulled'], lever})


    def is_solved(self):
        return all(self.state['bolts'])


    def get_step(self):
        return {'lever': self.state['left'][0]}


    def view(self):
        state = self.state
        return {
            'bolts': state['bolts'],
            'levers': state['levers'],
            'links': [links if lever in state['pulled'] else None for lever, links in enumerate(state['links'])]
        }


#
# Mirrors
#


# The direction that light goes in after each kind of mirror - "/" and "\\" - from the direction that it was going in, as in STEPS
BOUNCES = ((1, 0, 3, 2), (3, 2, 1, 0))


class Mirrors(Part):
    """Turn the mirrors so that the light goes through all of the crystals. It comes in at the left of a row."""

    KIND = 'mirrors'


    @staticmethod
    def create(level, rand):
        count, columns, rows = min(7, 3 + level // 2), min(7, 5 + level // 3), min(7, 5 + level // 4)
        cells = rows * columns
        while True:
            # Follow the light, and put a mirror in its way each time that it's gone a while
            row = rand.randrange(rows)
            mirrors = [None] * cells
            part = Mirrors({
                'rows': rows, 'columns': columns, 'row': row, 'mirrors': mirrors, 'crystals': [], 'walls': [], 'solution': mirrors
            })
            for _ in range(count):
                lit, _ = part.get_light()
                last = max((step for step, cell in enumerate(lit) if mirrors[cell] is not None), default=-1)
                spots = [step for step in range(last + 2, len(lit)) if lit.count(lit[step]) == 1]
                if not spots:
                    break
                mirrors[lit[rand.choice(spots)]] = rand.randrange(2)
            lit, _ = part.get_light()
            turns = [step for step, cell in enumerate(lit) if mirrors[cell] is not None]
            if len(turns) < count or turns[-1] == len(lit) - 1:
                continue

            # The last crystal is at the end, and the others are anywhere along the way
            crystals = [cell for cell in lit[turns[0]:turns[-1]] if mirrors[cell] is None]
            crystals = {lit[-1], *rand.sample(crystals, min(len(crystals), level // 3))}

            # Add some mirrors, and some walls, that are only in the way
            dark = [cell for cell in range(cells) if cell not in lit]
            dark = rand.sample(dark, min(len(dark), 4 + level // 2))
            solution = [rand.randrange(2) if cell in dark[2:] else mirror for cell, mirror in enumerate(mirrors)]
            part = Mirrors({
                **part.state,
                'mirrors': [None if mirror is None else rand.randrange(2) for mirror in solution],
                'crystals': sorted(crystals),
                'walls': sorted(dark[:2]),
                'solution': solution
            })
            if not crystals & set(part.get_light()[0]):
                return part.state


    def get_light(self):
        """Get the cells that the light goes through, and its corners - from the side of the board to where it ends"""
        rows, columns, mirrors, walls = (self.state[name] for name in ('rows', 'columns', 'mirrors', 'walls'))
        cell, direction = self.state['row'] * columns, 1
        cells, corners = [], [[0, self.state['row'] + 0.5]]
        while cell is not None and cell not in walls:
            cells.append(cell)
            row, column = divmod(cell, columns)
            if mirrors[cell] is not None:
                corners.append([column + 0.5, row + 0.5])
                direction = BOUNCES[mirrors[cell]][direction]
            end = [column + 0.5 + STEPS[direction][1] / 2, row + 0.5 + STEPS[direction][0] / 2]
            cell = Pipes.get_near(cell, direction, rows, columns)
        return cells, [*corners, end]


    def move(self, move):
        mirrors = self.state['mirrors']
        cell = move_int(move, 'mirror', len(mirrors))
        if mirrors[cell] is None:
            raise InvalidMove("There's no mirror there")
        mirrors[cell] ^= 1


    def is_solved(self):
        return set(self.state['crystals']) <= set(self.get_light()[0])


    def get_step(self):
        # The first mirror that the light gets to
        mirrors, solution = self.state['mirrors'], self.state['solution']
        return {'mirror': next(cell for cell in self.get_light()[0] if mirrors[cell] != solution[cell])}


    def view(self):
        cells, corners = self.get_light()
        return {
            **{name: value for name, value in self.state.items() if name != 'solution'},
            'lit': [crystal for crystal in self.state['crystals'] if crystal in cells],
            'light': corners
        }


#
# Scale
#


class Scale(Part):
    """Hang all of the weights so that the beam is level. A weight pulls harder the further out it is."""

    KIND = 'scale'


    @staticmethod
    def create(level, rand):
        size, count = min(5, 3 + level // 3), min(5, 2 + (level + 1) // 2)
        places = [place for place in range(-size, size + 1) if place]
        while True:
            fixed, *hooks = rand.sample(places, count + 1)
            weight, *weights = rand.choices(range(1, 10), k=count + 1)
            if len(set(weights)) == count and weight * fixed + sum(map(mul, weights, hooks)) == 0:
                others = [place for place in places if place != fixed]
                return {
                    'size': size,
                    'fixed': [weight, fixed],
                    'hooks': others,
                    'weights': [[weight, None] for weight in weights],
                    'solution': [others.index(hook) for hook in hooks]
                }


    def get_pull(self):
        """Get how hard the weights pull to the right - or to the left, if it's less than zero"""
        weight, place = self.state['fixed']
        return weight * place + sum(
            weight * self.state['hooks'][hook] for weight, hook in self.state['weights'] if hook is not None
        )


    def move(self, move):
        weights = self.state['weights']
        weight = move_int(move, 'weight', len(weights))
        if 'hook' not in move:
            if weights[weight][1] is None:
                raise InvalidMove('The weight is in the box')
            weights[weight][1] = None
            return
        hook = move_int(move, 'hook', len(self.state['hooks']))
        if hook in (other for _, other in weights):
            raise InvalidMove("The hook isn't free")
        weights[weight][1] = hook


    def is_solved(self):
        return self.get_pull() == 0 and all(hook is not None for _, hook in self.state['weights'])


    def get_step(self):
        hooks = [hook for _, hook in self.state['weights']]
        solution = self.state['solution']
        wrong = next((weight for weight, hook in enumerate(hooks) if hook not in (None, solution[weight])), None)
        if wrong is not None:
            return {'weight': wrong}
        weight = hooks.index(None)
        return {'weight': weight, 'hook': solution[weight]}


    def view(self):
        return {**{name: value for name, value in self.state.items() if name != 'solution'}, 'pull': self.get_pull()}


#
# Lock
#


# The symbols on the lock's dials
SYMBOLS = ('🌙', '⭐', '🔔', '🍀', '💎', '🔥', '🍄', '⚓')

# The highest digit on a dial
DIGITS = 9


class Lock(Part):
    """
    Set the dials. There's a clue on each of the machine's other parts, that's found when it works, for one of the dials. It's either its
    digit, or how to get it from others.
    """

    KIND = 'lock'


    @staticmethod
    def create(level, rand, count=2):
        symbols = rand.sample(SYMBOLS, count)
        digits, clues = [], []
        for symbol in symbols:
            # Each clue that isn't the digit itself is about the ones before it
            ways = []
            for other, digit in zip(symbols, digits):
                more = rand.randint(1, 5)
                ways.extend(((digit + more, f'{other} + {more}'), (digit - more, f'{other} − {more}'), (2 * digit, f'{other} + {other}')))
                ways.extend(
                    way for another, another_digit in zip(symbols, digits) if another != other for way in (
                        (digit + another_digit, f'{other} + {another}'), (digit - another_digit, f'{other} − {another}')
                    )
                )
            ways = [(digit, text) for digit, text in ways if 0 < digit <= DIGITS and digit not in digits]
            if level < 3 or not ways:
                digit = rand.choice([digit for digit in range(1, DIGITS + 1) if digit not in digits])
                ways = [(digit, str(digit))]
            digit, text = rand.choice(ways)
            digits.append(digit)
            clues.append(f'{symbol} = {text}')
        order = rand.sample(range(count), count)
        return {
            'symbols': [symbols[dial] for dial in order],
            'dials': [0] * count,
            'clues': rand.sample(clues, count),
            'solution': [digits[dial] for dial in order]
        }


    def move(self, move):
        dials = self.state['dials']
        dial = move_int(move, 'dial', len(dials))
        dials[dial] = (dials[dial] + move_choice(move, 'turn', (-1, 1))) % (DIGITS + 1)


    def is_solved(self):
        return self.state['dials'] == self.state['solution']


    def get_step(self):
        dials, solution = self.state['dials'], self.state['solution']
        dial = next(dial for dial, digit in enumerate(dials) if digit != solution[dial])
        return {'dial': dial, 'turn': 1 if (solution[dial] - dials[dial]) % (DIGITS + 1) <= DIGITS // 2 else -1}


    def view(self):
        return {'symbols': self.state['symbols'], 'dials': self.state['dials']}


# The kinds of parts, by name - the lock is always last, and the others can be in any order
PARTS = {part.KIND: part for part in (Gears, Pipes, Levers, Mirrors, Scale, Lock)}
