# Licensed under the MIT License
# https://github.com/craigahobbs/mobstiq/blob/main/LICENSE

"""
Battleship
"""

from ..game import InvalidMove, TurnGame, move_int


SIZE = 10

# The ships' lengths
SHIPS = (5, 4, 3, 3, 2)


class Battleship(TurnGame):
    INFO = {
        'name': 'battleship',
        'title': 'Battleship',
        'emoji': '🚢',
        'color': '#01579b',
        'group': 'Classics',
        'minPlayers': 2,
        'maxPlayers': 2,
        'computer': True,
        'description': 'Your fleet is a secret on your phone. Hunt down theirs.',
        'rules': [
            'Shuffle your fleet until you like where it\'s hiding, then tap Ready. Don\'t show anyone your phone!',
            'Take turns firing at their ocean. If you hit a ship, fire again.',
            'Sink all five ships to win.'
        ]
    }
    SCORED = False


    def __init__(self, names, now, rand):
        super().__init__(names, now, rand)
        self.fleets = [self.place_ships(), self.place_ships()]
        self.ready = set()
        self.turn = None

        # The shots at each player's ocean
        self.shots = [[], []]

        # The last shot - the ocean's seat and the cell
        self.last = None


    def place_ships(self):
        """Get a random fleet - a list of the cells of each ship"""
        ships = []
        used = set()
        for length in SHIPS:
            ship = None
            while ship is None or used.intersection(ship):
                row, column = self.rand.randrange(SIZE), self.rand.randrange(SIZE - length + 1)
                ship = [row * SIZE + column + offset for offset in range(length)]
                if self.rand.randrange(2):
                    ship = [cell % SIZE * SIZE + cell // SIZE for cell in ship]
            used.update(ship)
            ships.append(ship)
        return ships


    def waiting(self):
        return super().waiting() if self.turn is not None else [seat for seat in (0, 1) if seat not in self.ready]


    def status(self, seat):
        if self.turn is None and seat not in self.ready:
            return 'Hide your fleets!' if seat is None else 'Hide your fleet!'
        return super().status(seat)


    def move(self, seat, move):
        # Playing?
        if self.turn is not None:
            super().move(seat, move)
            return

        # Hiding the fleets
        if seat in self.ready:
            raise InvalidMove('The fleet is ready')
        if move.get('ready'):
            self.ready.add(seat)
            self.event('success')
            if len(self.ready) == 2:
                self.turn = 0
        else:
            self.fleets[seat] = self.place_ships()


    def take_turn(self, move):
        cell = move_int(move, 'cell', SIZE * SIZE)
        other = self.next_seat(self.turn)
        shots = self.shots[other]
        if cell in shots:
            raise InvalidMove('The cell was fired at already')
        shots.append(cell)
        self.last = [other, cell]
        ship = next((ship for ship in self.fleets[other] if cell in ship), None)
        if ship is None:
            self.event('drumSnare')
            self.turn = other
        elif len(self.sunk_ships(other)) == len(SHIPS):
            self.finish([self.turn], f'{self.names[self.turn]} sank the fleet in {len(shots)} shots')
        elif all(ship_cell in shots for ship_cell in ship):
            self.event('explosion', f'{self.names[self.turn]} sank a ship!')
        else:
            self.event('explosion')


    def sunk_ships(self, seat):
        """Get a player's sunk ships"""
        return [ship for ship in self.fleets[seat] if all(cell in self.shots[seat] for cell in ship)]


    def prompt(self, seat):
        if seat is None:
            return 'Hide your ships on your phone' if self.turn is None else 'Sink all five ships to win. If you hit one, fire again.'
        other = self.names[1 - seat]
        if self.turn is None:
            return f'Waiting for {other}...' if seat in self.ready else 'Shuffle until you like it, and don\'t let anyone see!'
        if seat != self.turn:
            return None
        left = len(SHIPS) - len(self.sunk_ships(1 - seat))
        ships = f'{left} ship{"" if left == 1 else "s"} to go.'
        if self.last is not None and self.last[0] != seat:
            return f'You hit one! Fire again. {ships}'
        return f'Tap {other}\'s ocean to fire at it. {ships}'


    def view(self, seat):
        oceans = []
        for ocean_seat, fleet in enumerate(self.fleets):
            cells = {cell for ship in fleet for cell in ship}
            is_shown = ocean_seat == seat or self.winners is not None
            oceans.append({
                'hits': [cell for cell in self.shots[ocean_seat] if cell in cells],
                'misses': [cell for cell in self.shots[ocean_seat] if cell not in cells],
                'ships': fleet if is_shown else self.sunk_ships(ocean_seat)
            })
        return {
            'placing': self.turn is None,
            'ready': seat in self.ready,
            'last': self.last,
            'oceans': oceans
        }
