# Licensed under the MIT License
# https://github.com/craigahobbs/mobstiq/blob/main/LICENSE

"""
The Sun Thief - an adventure for one player. See adventure_world.py for its world.
"""

from collections import deque
import copy

from ..game import Game, InvalidMove, move_int
from .adventure_world import COLUMNS, ENDINGS, GOALS, ITEMS, MAPS, MONSTERS, PEOPLE, PLACES, ROWS, STARS, START


# The version of a saved game - change it if the older ones can't be loaded, and they're forgotten
SAVE_VERSION = 1

# What's saved
SAVED = (
    'place', 'cell', 'rest', 'hp', 'max_hp', 'bag', 'used', 'beaten', 'seen', 'monsters', 'blocks', 'touched', 'talk', 'steps'
)

# The hearts that the player starts with, and those that a potion gives back
START_HEARTS = 5
POTION_HEARTS = 3

# The time between the steps of a walk, in seconds. A walk stops when a monster is this close.
STEP_SECONDS = 0.16
NEAR = 3

# How far the lantern shines, squared
LANTERN = 11

# The cells beside each cell - up, right, down, and left - or None past the edge
STEPS = ((0, -1), (1, 0), (0, 1), (-1, 0))
CELLS = COLUMNS * ROWS
BESIDE = [
    [
        (row + row_step) * COLUMNS + column + column_step
        if 0 <= column + column_step < COLUMNS and 0 <= row + row_step < ROWS else None
        for column_step, row_step in STEPS
    ]
    for row in range(ROWS) for column in range(COLUMNS)
]

# What's picked up by walking over it
PICKUPS = {'*': 'star', 'k': 'key', 'm': 'mushroom'}

# What's in the way, what it takes to get past it, and what the player is told if they don't have it
OBSTACLES = {
    '~': ('canoe', "It's too deep to wade across. A boat would help."),
    'r': ('pickaxe', "It won't budge. You'd need something heavy and pointy."),
    'd': ('key', "It's locked."),
    'g': ('magic', "The gate won't open. There must be a trick to it."),
    '!': ('magic', "That's lava. No.")
}

# How the things that aren't in a place's "things" look
EMOJIS = {'r': '🪨', 'd': '🚪', 'c': '🎁', 'k': '🗝️', 'm': '🍄', '*': '⭐', 'f': '🔥', 'h': '🏠'}


def distance(one, two):
    """Get the number of steps between two cells, if there's nothing in the way"""
    return abs(one % COLUMNS - two % COLUMNS) + abs(one // COLUMNS - two // COLUMNS)


class Adventure(Game):
    INFO = {
        'name': 'adventure',
        'title': 'The Sun Thief',
        'emoji': '🐉',
        'color': '#b45309',
        'group': 'Adventure',
        'minPlayers': 1,
        'maxPlayers': 1,
        'saves': True,
        'description': "A dragon stole the sun. Go and get it back.",
        'rules': [
            'Tap where you want to go on the map, or steer with the pad. Walk into things to use them, and into people to talk.',
            "Monsters move when you do. Don't stand in the red - step aside, and hit them while they're dizzy.",
            'Rest by a fire to get your hearts back. The monsters come back, too.',
            "It's a big adventure, and it's saved for you as you go. Leave whenever you like, and come back to where you were."
        ]
    }
    POLL = 120
    SCORED = False


    def __init__(self, names, now, rand):
        super().__init__(names, now, rand)

        #: The place where the player is, and their cell there
        self.place, self.cell = START

        #: The place and the cell of the last campfire
        self.rest = list(START)

        self.hp = self.max_hp = START_HEARTS

        #: What the player has and what they've done, by name - see adventure_world.py
        self.bag = {}

        #: The things that are gone for good, the monsters that are gone until the player rests, and the places that they've seen
        self.used = []
        self.beaten = []
        self.seen = []

        #: The place's monsters, the cells of its blocks, and the statues that were touched in order
        self.monsters = []
        self.blocks = []
        self.touched = []

        #: What's being said, if anything
        self.talk = None

        #: The number of steps so far
        self.steps = 0

        #: What the screens show of the last step - a message, where the player was and their hearts, what they walked into (its columns
        #: and rows from them), the home of the monster that they hit, and the cells that monsters hit
        self.note = None
        self.last_cell = self.cell
        self.last_hp = self.hp
        self.bump = None
        self.hurt = None
        self.struck = []

        #: The directions of the rest of the player's walk
        self.path = []

        self.go(*START)
        self.speak('story')


    #
    # Saving
    #

    def save(self):
        return {'version': SAVE_VERSION, **{name: copy.deepcopy(getattr(self, name)) for name in SAVED}}


    def load(self, save):
        for name in SAVED:
            setattr(self, name, copy.deepcopy(save[name]))
        self.last_cell = self.cell
        self.events = []
        self.note = 'Welcome back!'


    @staticmethod
    def describe(save):
        if save['version'] != SAVE_VERSION:
            return None
        gems, stars = (save['bag'].get(name, 0) for name in ('gem', 'star'))
        return f'{PLACES[save["place"]].name} - {gems} of 3 gems, {stars} of {STARS} stars'


    #
    # The bag
    #

    def count(self, name):
        """Get how many of something the player has"""
        return self.bag.get(name, 0)


    def has(self, needs):
        """Does the player have what something needs? See adventure_world.py."""
        for need in needs.split():
            name, _, number = need.lstrip('!').partition('*')
            if (self.count(name) >= int(number or 1)) == need.startswith('!'):
                return False
        return True


    def give(self, gives):
        """Give the player something, or take it"""
        for gift in gives.split():
            name, _, number = gift.lstrip('-').partition('*')
            if name == 'heart':
                self.max_hp += 1
            if name in ('heart', 'heal'):
                self.hp = self.max_hp
            else:
                self.bag[name] = self.count(name) + int(number or 1) * (-1 if gift.startswith('-') else 1)


    def find(self, gives):
        """Give the player something, and tell them what it is"""
        self.give(gives)
        name, _, number = gives.partition('*')
        if name == 'heart':
            self.note = '💗 One more heart!'
        else:
            emoji, title, use = ITEMS[name]
            self.note = f'{emoji} {title}{" × " + number if number else ""} - {use}'
        self.event('coin')


    #
    # Places
    #

    def at(self, cell):
        """Get what's in a cell, other than a monster or a block - a character of the map, or one of the place's things"""
        char = MAPS[self.place][cell]
        thing = PLACES[self.place].things.get(char, char)
        if char == 'b' or thing[0] == 'monster' or f'{self.place}:{cell}' in self.used:
            return '.'
        if thing[0] == 'ember':
            return '.' if self.count('fight') else ('person', 'ember')
        return thing


    def cells(self, char):
        """Get the cells of the place's map that have a character"""
        return [cell for cell, other in enumerate(MAPS[self.place]) if other == char]


    def use(self, cell):
        """Something in the place is gone for good"""
        self.used.append(f'{self.place}:{cell}')


    def go(self, place, cell):
        """Go to a place"""
        self.place = place
        self.cell = self.last_cell = cell
        self.struck = []
        if place not in self.seen:
            self.seen.append(place)
        self.touched = []

        # The dragon only fights while the player is there
        self.bag.pop('fight', None)
        self.monsters = []
        self.add_monsters()

        # If the gate is open, the blocks are where they belong
        gates = self.cells('g')
        self.blocks = self.cells('o' if gates and self.at(gates[0]) == '.' else 'b')


    def add_monsters(self):
        """Add the place's monsters that aren't here yet"""
        for cell, char in enumerate(MAPS[self.place]):
            kind, *names = PLACES[self.place].things.get(char, (None,))
            name = 'dragon' if kind == 'ember' and self.count('fight') else names[0] if kind == 'monster' else None
            key = f'{self.place}:{cell}'
            if name and key not in self.used and key not in self.beaten:
                self.monsters.append({
                    'home': cell, 'name': name, 'cell': cell, 'last': cell, 'hp': MONSTERS[name].hp, 'aim': 0, 'strike': [], 'dizzy': 0
                })


    #
    # Talking
    #

    def speak(self, name):
        """Someone says the first of their lines whose needs are met"""
        _, gives, text, *choices = next(line for line in PEOPLE[name].lines if self.has(line[0]))
        self.give(gives)
        self.say(name, text, [list(choice) for choice in choices[0] if self.has(choice[1])] if choices else [])


    def say(self, name, text, choices=()):
        """Someone says something, and then the player may have a choice"""
        self.talk = {'name': name, 'pages': text.split('|'), 'choices': list(choices)}
        self.say_page()


    def say_page(self):
        self.event(None, self.talk['pages'][0], PEOPLE[self.talk['name']].voice)


    def choose(self, choice):
        """Go on to what's said next, or make a choice"""
        pages, choices, name = self.talk['pages'], self.talk['choices'], self.talk['name']
        if choice >= max(1, len(choices) if len(pages) == 1 else 0):
            raise InvalidMove("That's not a choice")
        if len(pages) > 1:
            pages.pop(0)
            self.say_page()
            return
        self.talk = None
        if choices:
            _, _, cost, gives, text = choices[choice]
            if not self.has(cost):
                self.say(name, "You don't have enough coins for that.")
            else:
                self.give(gives)
                if text:
                    self.say(name, text)
        if self.talk is None:
            self.event(None, '', PEOPLE[name].voice)
            self.end_talk()


    def end_talk(self):
        """No one is talking now - is it the end of the story, or the start of a fight?"""
        for ending, summary in ENDINGS.items():
            if self.count(ending):
                self.finish([0], f'{summary} You found {self.count("star")} of {STARS} fallen stars.')
                return
        if self.count('fight') and not self.monsters:
            self.add_monsters()


    #
    # The player's moves
    #

    def move(self, seat, move):
        if self.talk is not None:
            self.choose(move_int(move, 'choice', 9))
        elif 'step' in move:
            self.walk([move_int(move, 'step', 4)])
        elif 'to' in move:
            self.walk(self.find_path(move_int(move, 'to', CELLS)))
        elif move.get('potion') and self.count('potion') and self.hp < self.max_hp:
            self.start_turn()
            self.give('-potion')
            self.hp = min(self.max_hp, self.hp + POTION_HEARTS)
            self.event('powerup')
        elif move.get('home'):
            self.stop_timer()
            self.path = []
            self.start_turn()
            self.go(*self.rest)
            self.note = "You're back at your last campfire."
        else:
            raise InvalidMove("That's not a move")


    def walk(self, path):
        """Start a walk - or, if there's nowhere to go, wait for the monsters to move"""
        if path and self.is_wall(BESIDE[self.cell][path[0]]):
            raise InvalidMove("There's something in the way")
        self.stop_timer()
        self.path = path
        if path:
            self.timeout()
        else:
            self.start_turn()
            self.end_turn()


    def timeout(self):
        """Take the next step of the walk. The walk is over if anything happens."""
        place, hp = self.place, self.hp
        self.start_turn()
        self.step(self.path.pop(0))
        if self.talk is not None or self.note is not None or not self.is_calm() or (self.place, self.hp) != (place, hp):
            self.path = []
        if self.path:
            self.start_timer(STEP_SECONDS, False)


    def is_calm(self):
        """Is there no monster nearby?"""
        return all(distance(self.cell, monster['cell']) > NEAR for monster in self.monsters)


    def find_path(self, target):
        """Get the directions of the shortest walk to a cell, or as close to it as the player can get"""
        paths = {self.cell: []}
        queue = deque([self.cell])
        while queue:
            cell = queue.popleft()
            for direction, beside in enumerate(BESIDE[cell]):
                if beside is not None and beside not in paths and self.is_open(beside):
                    paths[beside] = [*paths[cell], direction]
                    queue.append(beside)

        # At the edge of the place, keep going
        if target in paths:
            return [*paths[target], *(direction for direction, beside in enumerate(BESIDE[target]) if beside is None)]

        # Walk up to something, and use it. Blocks and ice are tricky, so the player has to be beside them already.
        sides = [
            (len(paths[beside]), [*paths[beside], (direction + 2) % 4])
            for direction, beside in enumerate(BESIDE[target]) if beside in paths
        ]
        is_tricky = target in self.blocks or self.at(target) == '_'
        if sides and not self.is_wall(target) and (min(sides)[0] == 0 or not is_tricky):
            return min(sides)[1]

        # Get as close as possible - or, if this is it, take a step that way
        nearest = min(paths, key=lambda cell: (distance(cell, target), len(paths[cell])))
        if nearest != self.cell:
            return paths[nearest]
        columns, rows = target % COLUMNS - self.cell % COLUMNS, target // COLUMNS - self.cell // COLUMNS
        if abs(columns) > abs(rows):
            return [1 if columns > 0 else 3]
        return [2 if rows > 0 else 0]


    def is_wall(self, cell):
        """Is a cell something that the player can't ever do anything with? Past the edge of the place isn't."""
        return cell is not None and self.at(cell) in ('#', 'h')


    def is_open(self, cell):
        """Can the player walk to a cell?"""
        thing = self.at(cell)
        return (thing in ('.', 'o', *PICKUPS) or (thing == '~' and self.has('canoe'))) and self.is_free(cell)


    def is_free(self, cell):
        """Is there no block or monster in a cell?"""
        return cell not in self.blocks and not any(monster['cell'] == cell for monster in self.monsters)


    def start_turn(self):
        self.note = self.bump = self.hurt = None
        self.struck = []
        self.last_cell = self.cell
        self.last_hp = self.hp
        for monster in self.monsters:
            monster['last'] = monster['cell']


    def end_turn(self):
        """The player did something, so the monsters do, too"""
        self.steps += 1
        self.check_gates()
        self.move_monsters()


    def step(self, direction):
        """Take a step, or use what's there"""
        start = self.place, self.cell
        cell = BESIDE[self.cell][direction]
        monster = next((monster for monster in self.monsters if monster['cell'] == cell), None)
        if cell is None:
            self.cross(direction)
        elif monster is not None:
            self.hit(monster)
        elif cell in self.blocks:
            beyond = BESIDE[cell][direction]
            if beyond is not None and self.at(beyond) in ('.', 'o') and self.is_free(beyond) and None not in BESIDE[beyond]:
                self.blocks[self.blocks.index(cell)] = beyond
                self.cell = cell
                self.event('click')
                self.end_turn()
            else:
                self.note = "It's stuck."
        else:
            self.touch(cell, direction)
        if (self.place, self.cell) == start:
            self.bump = STEPS[direction]


    def get_beside(self, cell, direction):
        """Get the place that's past the edge of this one, and the cell there that's beside one of this place's"""
        area, column, row = self.place.split('/')
        columns, rows = STEPS[direction]
        cell_column, cell_row = (cell % COLUMNS + columns) % COLUMNS, (cell // COLUMNS + rows) % ROWS
        return f'{area}/{int(column) + columns}/{int(row) + rows}', cell_row * COLUMNS + cell_column


    def cross(self, direction):
        """Walk off the edge of the place, to the one beside it"""
        place, cell = self.get_beside(self.cell, direction)
        needs = PLACES[place].needs
        if needs is not None and not self.has(needs[0]):
            self.note = needs[1]
            self.event('error')
        else:
            self.go(place, cell)


    def touch(self, cell, direction):
        """Walk to a cell, or use what's there"""
        thing = self.at(cell)
        needs, refusal = OBSTACLES.get(thing, ('', None))
        if not self.has(needs):
            self.note = refusal
            self.event('error')
        elif thing[0] == 'person':
            self.speak(thing[1])
        elif thing[0] == 'sheep':
            self.use(cell)
            self.give('sheep')
            self.speak('sheep')
        elif thing[0] == 'statue':
            self.touch_statue(thing[1])
        elif thing[0] == 'door':
            self.open_door(*thing[2:])
        elif thing == 'f':
            self.hp = self.max_hp
            self.beaten = []
            self.rest = [self.place, self.cell]
            self.note = 'You rest by the fire. You feel much better! So do the monsters.'
            self.event('powerup')
        elif thing == 'c':
            self.use(cell)
            self.find(PLACES[self.place].chests[self.cells('c').index(cell)])
        elif thing in ('r', 'd'):
            self.use(cell)
            if thing == 'd':
                self.give('-key')
            self.event('hit' if thing == 'r' else 'click')
            self.end_turn()
        else:
            self.slide(cell, direction)
            self.end_turn()


    def slide(self, cell, direction):
        """Walk to a cell - and if it's icy, keep going"""
        self.cell = cell
        while True:
            if self.at(self.cell) in PICKUPS:
                item = PICKUPS[self.at(self.cell)]
                self.use(self.cell)
                self.find(item)
            beside = BESIDE[self.cell][direction]
            if self.at(self.cell) != '_' or not (self.at(beside) == '_' and self.is_free(beside) or self.is_open(beside)):
                break
            self.cell = beside


    def touch_statue(self, order):
        """Touch a statue - they must be touched in order"""
        self.touched = [*self.touched, order] if order == len(self.touched) + 1 else [1] if order == 1 else []
        if self.touched:
            self.note = 'It starts to hum.'
            self.event(('noteC4', 'noteE4', 'noteG4')[order - 1])
        else:
            self.note = 'It goes quiet. That must be the wrong order.'
            self.event('error')
        self.end_turn()


    def open_door(self, place, column, row, needs='', refusal=None):
        """Go through a door"""
        if self.has(needs):
            self.event('click')
            self.go(place, row * COLUMNS + column)
        else:
            self.note = refusal
            self.event('error')


    def check_gates(self):
        """Open the place's gates, if their puzzle is solved or their boss is beaten"""
        gates = [cell for cell in self.cells('g') if self.at(cell) == 'g']
        hollows = self.cells('o')
        is_beaten = any(
            f'{self.place}:{cell}' in self.used
            for char, thing in PLACES[self.place].things.items() if thing[0] == 'monster' and MONSTERS[thing[1]].is_boss
            for cell in self.cells(char)
        )
        if gates and (is_beaten or len(self.touched) == 3 or (hollows and set(hollows) <= set(self.blocks))):
            for cell in gates:
                self.use(cell)
            self.note = 'Something rumbles, and the way is open!'
            self.event('success')


    #
    # Monsters
    #

    def hit(self, monster):
        """Hit a monster"""
        if not self.count('sword'):
            self.note = 'You wave your arms at it. You could use a sword.'
            self.event('error')
            return
        monster['hp'] -= 2 if self.count('silver') else 1
        self.hurt = monster['home']
        self.event('hit')
        if monster['hp'] <= 0:
            kind = MONSTERS[monster['name']]
            self.monsters.remove(monster)
            (self.used if kind.is_boss else self.beaten).append(f'{self.place}:{monster["home"]}')
            if self.has('fight'):
                self.give(kind.gives)
                self.speak('loser')
                return
            self.find(kind.gives)
        self.end_turn()


    def move_monsters(self):
        """Each monster attacks, or gets ready to, or moves"""
        for monster in self.monsters:
            if monster['strike']:
                self.strike(monster)
                if self.hp <= 0:
                    self.faint()
                    break
            elif monster['dizzy']:
                monster['dizzy'] -= 1
            else:
                monster['strike'] = self.get_strike(monster)
                if monster['strike']:
                    monster['aim'] += 1
                else:
                    self.move_monster(monster)


    def strike(self, monster):
        """A monster attacks - it's dizzy for longer if it misses"""
        kind = MONSTERS[monster['name']]
        is_hit = self.cell in monster['strike']
        self.struck = sorted({*self.struck, *monster['strike']})
        if is_hit:
            self.hp -= kind.damage
            self.event('powerdown')
        if kind.aims[(monster['aim'] - 1) % len(kind.aims)] == 'charge':
            for cell in monster['strike']:
                if cell == self.cell or not self.is_free(cell) or None in BESIDE[cell]:
                    break
                monster['cell'] = cell
        monster['strike'] = []
        monster['dizzy'] = 1 if is_hit else 2


    def get_strike(self, monster):
        """Get the cells that a monster is about to attack, if the player is somewhere that it can"""
        kind = MONSTERS[monster['name']]
        aim = kind.aims[monster['aim'] % len(kind.aims)]
        cell = monster['cell']
        column, row = cell % COLUMNS, cell // COLUMNS
        own_column, own_row = self.cell % COLUMNS, self.cell // COLUMNS
        if aim == 'bite':
            strike = [self.cell] if self.cell in BESIDE[cell] else []
        elif aim == 'burst':
            strike = [
                other for other in range(CELLS)
                if max(abs(other % COLUMNS - column), abs(other // COLUMNS - row)) == 1 and not self.is_wall(other)
            ]
        elif aim == 'breath':
            columns = (own_column, own_column + self.rand.choice((-1, 1)))
            strike = [
                other for other in range(row * COLUMNS, CELLS)
                if other % COLUMNS in columns and other != cell and not self.is_wall(other)
            ]
        elif own_column == column or own_row == row:
            direction = (2 if own_row > row else 0) if own_column == column else (1 if own_column > column else 3)
            strike = []
            beside = BESIDE[cell][direction]
            while beside is not None and self.at(beside) in ('.', 'o', '_') and beside not in self.blocks:
                strike.append(beside)
                beside = BESIDE[beside][direction]
        else:
            strike = []
        return strike if self.cell in strike else []


    def move_monster(self, monster):
        """Move a monster - towards the player if it sees them"""
        cells = [
            cell for cell in BESIDE[monster['cell']]
            if self.at(cell) in ('.', 'o') and cell != self.cell and self.is_free(cell) and None not in BESIDE[cell]
        ]
        away = distance(monster['cell'], self.cell)
        sight = MONSTERS[monster['name']].sight
        if sight >= away:
            cells = [cell for cell in cells if distance(cell, self.cell) < away]
        if cells and sight and (sight >= away or self.rand.random() < 0.5):
            monster['cell'] = self.rand.choice(cells)


    def faint(self):
        """The player wakes up by the last campfire"""
        self.bag['coin'] = self.count('coin') - self.count('coin') // 4
        self.hp = self.max_hp
        self.beaten = []
        self.go(*self.rest)
        self.speak('faint')
        self.event('gameover')


    #
    # The screens
    #

    def waiting(self):
        return [0]


    def status(self, seat):
        return PLACES[self.place].name


    def is_seen(self, cell):
        """Can the player see a cell? The mine is dark."""
        columns, rows = cell % COLUMNS - self.cell % COLUMNS, cell // COLUMNS - self.cell // COLUMNS
        return PLACES[self.place].biome != 'mine' or columns * columns + rows * rows <= LANTERN


    def view(self, seat):
        # The ground, and what's on it
        ground = []
        things = []
        for cell in range(CELLS):
            thing = self.at(cell)
            if not self.is_seen(cell):
                ground.append('?')
            elif cell in self.blocks:
                ground.append('b')
            elif thing in ('#', '~', '!', '_', 'o', 'g'):
                ground.append(thing)
            else:
                ground.append('.')
                if thing != '.':
                    things.append([cell, self.get_emoji(thing)])

        view = {
            'biome': PLACES[self.place].biome,
            'columns': COLUMNS,
            'ground': ''.join(ground),
            'things': things,
            'monsters': [
                {
                    'cell': monster['cell'],
                    'step': self.get_step(monster['last'], monster['cell']),
                    'emoji': MONSTERS[monster['name']].emoji,
                    'hp': monster['hp'],
                    'maxHP': MONSTERS[monster['name']].hp,
                    'mood': 'angry' if monster['strike'] else 'dizzy' if monster['dizzy'] else None,
                    'hurt': self.hurt == monster['home'],
                    'boss': MONSTERS[monster['name']].name if MONSTERS[monster['name']].is_boss else None
                }
                for monster in self.monsters if self.is_seen(monster['cell'])
            ],
            'danger': sorted({cell for monster in self.monsters for cell in monster['strike']}),
            'struck': self.struck,
            'calm': self.is_calm(),
            'cell': self.cell,
            'step': self.get_step(self.last_cell, self.cell),
            'bump': self.bump,
            'hurt': self.hp < self.last_hp,
            'boat': self.at(self.cell) == '~',
            'hp': self.hp,
            'maxHP': self.max_hp,
            'coins': self.count('coin'),
            'potions': self.count('potion'),
            'bag': [
                [emoji, title, self.count(name), use] for name, (emoji, title, use) in ITEMS.items() if self.count(name) and name != 'coin'
            ],
            'goal': next(goal for needs, goal in GOALS if self.has(needs)),
            'map': self.get_map(),
            'note': self.note
        }
        if self.talk is not None:
            person = PEOPLE[self.talk['name']]
            is_last = len(self.talk['pages']) == 1
            view['talk'] = {
                'emoji': person.emoji,
                'name': person.name,
                'text': self.talk['pages'][0],
                'choices': [choice[0] for choice in self.talk['choices']] if is_last else [],
                'last': is_last
            }
        return view


    @staticmethod
    def get_emoji(thing):
        """Get a thing's emoji"""
        kind = thing[0]
        if kind == 'person':
            return PEOPLE[thing[1]].emoji
        if kind == 'door':
            return thing[1]
        if kind == 'statue':
            return thing[2]
        return '🐑' if kind == 'sheep' else EMOJIS[thing]


    @staticmethod
    def get_step(last, cell):
        """Get the columns and rows of a step - the screens show it"""
        return [cell % COLUMNS - last % COLUMNS, cell // COLUMNS - last // COLUMNS]


    def get_map(self):
        """Get the places in this area that the player has seen - each is its column, its row, its biome, and whether they're there"""
        area = self.place.split('/', maxsplit=1)[0]
        return [
            [*map(int, name.split('/')[1:]), PLACES[name].biome, name == self.place]
            for name in self.seen if name.split('/')[0] == area
        ]
