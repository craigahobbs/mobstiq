# Licensed under the MIT License
# https://github.com/craigahobbs/mobstiq/blob/main/LICENSE

"""
Bots that play the games like people do - see fun.py

A bot is a function that's called with a player and the state that the player's phone shows. It returns how long the player takes,
in seconds, and the player's move, if any. If there's nothing for the player to do it returns None - or WATCH, if what the other
players are doing matters to the player. A player's skill is from zero to one. What people know from the real world (e.g., a trivia
answer) the bots get from the game itself.
"""

from collections import deque
import copy

from mobstiq.computers.conquest import choose as choose_conquest
from mobstiq.computers.mystery import choose as choose_mystery
from mobstiq.games.adventure import BESIDE, OBSTACLES
from mobstiq.games.adventure_world import COLUMNS, MAPS, PLACES
from mobstiq.games.chess import is_attacked, move_piece
from mobstiq.games.dots import HORIZONTAL, SIZE, box_edges
from mobstiq.games.bingo import LINES
from mobstiq.games.fibs import FACTS
from mobstiq.games.mines import near_cells
from mobstiq.games.tic_tac_toe import LINES as TIC_TAC_TOE_LINES
from mobstiq.games.snakes import STEPS
from mobstiq.games.word_race import WORDS, mark_guess
from mobstiq.games.yacht import CATEGORIES


# There's nothing for the player to do but watch, or listen to, the other players
WATCH = (None, None)


class Player:
    """A simulated player"""

    def __init__(self, game, seat, skill, rand):
        self.game = game
        self.seat = seat
        self.skill = skill
        self.rand = rand

        # What the player remembers
        self.memory = {}


    def luck(self, low, high):
        """Something that's more likely the more skilled the player is - low and high are the odds with no skill and the most"""
        return self.rand.random() < low + (high - low) * self.skill


    def think(self, fast, slow):
        """How long the player takes to do something - skilled players are faster"""
        return self.rand.uniform(0.7, 1.3) * (slow + (fast - slow) * self.skill)


    def act(self):
        """Get what the player does next"""
        state = self.game.state(self.seat)
        return BOTS[self.game.INFO['name']](self, state['view'], self.seat in state['waiting'])


def line_cell(cells, lines, seat):
    """Get the empty cell of a line that a player has all of the rest of"""
    for line in lines:
        empty = [cell for cell in line if cells[cell] is None]
        if len(empty) == 1 and all(cells[cell] == seat for cell in line if cell not in empty):
            return empty[0]
    return None


#
# Classics
#


def tic_tac_toe(player, view, is_turn):
    if not is_turn:
        return None
    cells = view['cells']
    cell = None
    if player.luck(0.3, 1):
        for seat in (player.seat, 1 - player.seat):
            cell = line_cell(cells, TIC_TAC_TOE_LINES, seat) if cell is None else cell
    if cell is None:
        cell = player.rand.choice([cell for cell, seat in enumerate(cells) if seat is None])
    return player.think(2, 5), {'cell': cell}


FOUR_LINES = tuple(
    tuple((row + index * row_step) * 7 + column + index * column_step for index in range(4))
    for row_step, column_step in ((0, 1), (1, 0), (1, 1), (1, -1))
    for row in range(6) for column in range(7)
    if row + 3 * row_step < 6 and 0 <= column + 3 * column_step < 7
)


def four_in_a_row(player, view, is_turn):
    if not is_turn:
        return None
    cells = view['cells']
    drops = [
        max(row * 7 + column for row in range(6) if cells[row * 7 + column] is None)
        for column in range(7) if cells[column] is None
    ]
    best = None
    if player.luck(0.3, 1):
        for seat in (player.seat, 1 - player.seat):
            for line in FOUR_LINES:
                cell = line_cell(cells, (line,), seat)
                best = cell if best is None and cell in drops else best
    if best is None:
        best = player.rand.choices(drops, [4 - abs(drop % 7 - 3) for drop in drops])[0]
    return player.think(3, 7), {'column': best % 7}


def reversi(player, view, is_turn):
    if not is_turn:
        return None
    corners = [cell for cell in view['moves'] if cell in (0, 7, 56, 63)]
    edges = [cell for cell in view['moves'] if cell % 8 in (0, 7) or cell // 8 in (0, 7)]
    cells = view['moves']
    if player.luck(0.2, 1):
        cells = corners or edges or cells
    return player.think(4, 8), {'cell': player.rand.choice(cells)}


def checkers(player, view, is_turn):
    if not is_turn:
        return None
    moves = [(int(source), target) for source, targets in view['moves'].items() for target in targets]
    if player.luck(0.2, 1):
        # Don't step beside an enemy piece, if possible
        forward = -1 if player.seat == 0 else 1

        def is_safe(target):
            row, column = divmod(target, 8)
            return not any(
                0 <= row + forward < 8 and 0 <= column + side < 8 and view['cells'][(row + forward) * 8 + column + side] is not None and
                view['cells'][(row + forward) * 8 + column + side] % 2 != player.seat for side in (-1, 1)
            )
        moves = [move for move in moves if is_safe(move[1])] or moves
    source, target = player.rand.choice(moves)
    return player.think(4, 9), {'from': source, 'to': target}


PIECE_VALUES = {'.': 0, 'p': 1, 'n': 3, 'b': 3, 'r': 5, 'q': 9, 'k': 0}


def chess(player, view, is_turn):
    if not is_turn:
        return None
    board = list(view['board'])
    is_white = player.seat == 0
    best, best_value = None, None
    is_careful = player.luck(0.3, 1)
    for source, targets in view['moves'].items():
        for target in targets:
            # Win pieces, don't lose them, and push the pawns
            piece = board[int(source)].lower()
            value = player.rand.random() + PIECE_VALUES[board[target].lower()] + (0.5 if piece == 'p' else 0)
            if is_careful:
                board_after = move_piece(board, int(source), target)
                enemy_king = board_after.index('k' if is_white else 'K')
                if is_attacked(board_after, target, not is_white):
                    value -= PIECE_VALUES[piece]
                if is_attacked(board_after, enemy_king, is_white):
                    value += 0.7
            if best is None or value > best_value:
                best, best_value = {'from': int(source), 'to': target}, value
    return player.think(8, 14), best


def battleship(player, view, is_turn):
    if not is_turn:
        return None
    if view['placing']:
        return player.think(4, 10), {'ready': True} if player.rand.random() < 0.4 else {'shuffle': True}
    ocean = view['oceans'][1 - player.seat]
    shots = {*ocean['hits'], *ocean['misses']}
    sunk = {cell for ship in ocean['ships'] for cell in ship}
    targets = []
    if player.luck(0.6, 1):
        for cell in set(ocean['hits']) - sunk:
            row, column = divmod(cell, 10)
            for near_row, near_column in ((row - 1, column), (row + 1, column), (row, column - 1), (row, column + 1)):
                if 0 <= near_row < 10 and 0 <= near_column < 10 and near_row * 10 + near_column not in shots:
                    targets.append(near_row * 10 + near_column)
    targets = targets or [cell for cell in range(100) if cell not in shots]
    return player.think(2, 5), {'cell': player.rand.choice(targets)}


def mancala(player, view, is_turn):
    if not is_turn:
        return None
    pits = view['pits'][player.seat * 7:player.seat * 7 + 6]
    choices = [pit for pit in range(6) if pits[pit]]
    again = [pit for pit in choices if pit + pits[pit] == 6]
    if again and player.luck(0.2, 1):
        choices = [max(again)]
    return player.think(4, 8), {'pit': player.rand.choice(choices)}


def backgammon(player, view, is_turn):
    if not is_turn:
        return None
    if view['rolling']:
        return player.think(0.8, 1.5), {'roll': True}

    # Hit, make a point, and don't leave a checker alone
    own, other = view['checkers'][player.seat], view['checkers'][1 - player.seat]
    moves = {}
    for source, targets in view['moves'].items():
        for target in targets:
            good = 1 if target == 0 else 2 * (other[25 - target] == 1) + 2 * (own[target] == 1) - (own[target] == 0)
            moves[int(source), target] = good - 1.5 * (own[int(source)] == 2) + player.rand.gauss(0, 3 * (1 - player.skill))
    source, target = max(moves, key=moves.get)
    return player.think(2, 4), {'from': source, 'to': target}


#
# Table
#


def conquest(player, _, is_turn):
    if not is_turn:
        # An attack on the player's land is worth watching
        return WATCH
    game = player.game
    level = min(2, int(3 * (player.skill + player.rand.uniform(-0.3, 0.3))))
    return player.think(*((1.5, 3) if game.phase == 'attack' else (2, 5))), choose_conquest(game, player.seat, max(0, level), player.rand)


def mystery(player, view, is_turn):
    if not is_turn:
        # Someone's question is a clue, too
        return WATCH
    level = 0 if player.skill < 0.3 else 1 if player.skill < 0.8 else 2
    seconds = player.think(6, 14) if view['phase'] == 'ask' else player.think(2, 5)
    return seconds, choose_mystery(player.game, player.seat, level, player.rand)


def dots(player, view, is_turn):
    if not is_turn:
        return None
    edges = view['edges']
    drawn = {box: sum(edges[edge] is not None for edge in box_edges(box)) for box in range(SIZE * SIZE)}
    free = [edge for edge in range(2 * HORIZONTAL) if edges[edge] is None]
    closing = [edge for edge in free if any(drawn[box] == 3 and edge in box_edges(box) for box in drawn)]
    safe = [edge for edge in free if not any(drawn[box] == 2 and edge in box_edges(box) for box in drawn)]
    if player.luck(0.6, 1):
        free = closing or safe or free
    return player.think(2, 5), {'edge': player.rand.choice(free)}


def crazy_eights(player, view, is_turn):
    if not is_turn:
        return None
    if view['plays']:
        cards = [card for card in view['plays'] if card[0] != '8'] or view['plays']
        card = player.rand.choice(cards)
        suits = [other[-1] for other in view['hand']]
        return player.think(2, 5), {'card': card, 'suit': max(suits, key=suits.count)}
    return player.think(1, 2), {'draw': True}


def liars_dice(player, view, is_turn):
    if not is_turn:
        return WATCH if player.game.scores[player.seat] else None
    mine = view['dice'][player.seat]
    others = view['total'] - len(mine)
    face = player.rand.choice([die for die in mine if die != 1] or [6])
    count = 1
    if view['bid'] is not None:
        count, bid_face = view['bid']
        believed = sum(die in (1, bid_face) for die in mine) + others / 3 + player.rand.gauss(0.8, 1.5 - player.skill)
        if count > believed or count == view['total']:
            return player.think(4, 8), {'liar': True}
        if face <= bid_face:
            count += 1
    return player.think(4, 8), {'count': count, 'face': face}


def yacht(player, view, unused_is_turn):
    if not view['rolling']:
        return None
    if not view['dice']:
        return player.think(1, 2), {'roll': True}
    dice = view['dice']
    best = max(view['options'], key=lambda category: (view['options'][category], -CATEGORIES.index(category)))
    if not view['rolls'] or view['options'][best] >= 25:
        return player.think(3, 6), {'score': best}
    face = max(dice, key=lambda die: (dice.count(die), die))
    for index, die in enumerate(dice):
        if (die == face) != (index in view['held']):
            return player.think(0.4, 0.9), {'hold': index}
    return player.think(1, 2), {'roll': True}


#
# Puzzles
#


def memory(player, view, is_turn):
    # Remember some of the cards that are shown
    for card, face in enumerate(view['cards']):
        if face is not None and card not in player.memory and card not in player.memory.setdefault('missed', set()):
            if player.luck(0.25, 0.8):
                player.memory[card] = face
            else:
                player.memory['missed'].add(card)
    if not is_turn:
        player.memory.setdefault('missed', set()).clear()
        return WATCH
    hidden = [card for card, face in enumerate(view['cards']) if face is None]
    flipped = [card for card, face in enumerate(view['cards']) if face is not None and view['owners'][card] is None]
    known = {card: player.memory[card] for card in hidden if card in player.memory}
    if flipped:
        matches = [card for card, face in known.items() if face == view['cards'][flipped[0]]]
    else:
        matches = [card for card, face in known.items() if list(known.values()).count(face) == 2]
    unknown = [card for card in hidden if card not in known]
    return player.think(1.5, 3), {'card': player.rand.choice(matches or unknown or hidden)}


def twenty48(player, view, unused_is_turn):
    if player.game.is_stuck(player.seat):
        return None
    slides = [2, 3, 1, 0] if player.luck(0.5, 1) else player.rand.sample(range(4), 4)
    slide = player.memory.get('slide', 0)
    if player.memory.get('board') != view['board']:
        slide = 0
    player.memory = {'board': view['board'], 'slide': (slide + 1) % 4}
    return player.think(0.4, 0.9), {'slide': slides[slide]}


def mines(player, view, is_turn):
    if view['looking']:
        return (player.think(3, 8), {'next': True}) if is_turn else None
    if view['resting']:
        return player.game.stuns[player.seat] - player.game.now, None
    cells = view['cells']
    safe, bad = set(), set()
    for cell, count in enumerate(cells):
        if isinstance(count, int) and count:
            near = near_cells(cell)
            hidden = [other for other in near if cells[other] is None]
            found = sum(cells[other] in ('flag', 'mine') for other in near)
            if hidden and count == found:
                safe.update(hidden)
            elif hidden and count == found + len(hidden):
                bad.update(hidden)
    if safe and player.luck(0.7, 1):
        return player.think(1.5, 4), {'dig': player.rand.choice(sorted(safe))}
    if bad and player.luck(0.7, 1):
        return player.think(1.5, 4), {'flag': player.rand.choice(sorted(bad))}
    hidden = [cell for cell, count in enumerate(cells) if count is None and cell not in bad]
    if hidden:
        return player.think(3, 6), {'dig': player.rand.choice(hidden)}

    # A flag must be wrong
    return player.think(3, 6), {'flag': player.rand.choice([cell for cell, count in enumerate(cells) if count == 'flag'])}


def word_race(player, view, is_turn):
    if not is_turn:
        return None
    if view['word'] is not None:
        return player.think(3, 8), {'next': True}
    words = WORDS
    if player.luck(0.6, 1):
        words = [
            word for word in WORDS
            if all(mark_guess(word, guess['word']) == guess['marks'] for guess in view['guesses'])
        ]
    return player.think(10, 28), {'word': player.rand.choice(words)}


#
# Adventure
#


# What the player of The Sun Thief does, in order - each is when it's done (see "is_done"), a place, and what to walk to there. It's
# a character of the place's map, or it's a cell to follow some steps from.
QUESTS = (
    ('met', 'land/1/2', 'E'),
    ('sword', 'land/1/2', 'G'),
    ('lantern', 'land/1/2', 'R'),
    ('mushroom', 'land/0/2', 'm'),
    ('land/0/2 g', 'land/0/2', 17, 'RRRRDDDDRDLLDLLUULLLLLDRR'),
    ('land/0/2 c', 'land/0/2', 'c'),
    ('riddle', 'land/3/2', 'T'),
    ('riddle*2', 'land/3/2', 'T'),
    ('riddle*3', 'land/3/2', 'T'),
    ('ring', 'land/3/3', 'c'),
    ('land/3/1 f', 'land/3/1', 'f'),
    ('key', 'mine/1/1', 'k'),
    ('pickaxe', 'mine/0/0', 'c'),
    ('mine/1/0 Q', 'mine/1/0', 'Q'),
    ('gem', 'mine/1/0', 'c'),
    ('land/3/0 c', 'land/3/0', 'c'),
    ('sheep', 'land/2/1', 'L'),
    ('sheep*2', 'land/1/1', 'L'),
    ('mushroom*3', 'land/0/1', 'm'),
    ('sheep*3', 'land/0/1', 'L'),
    ('mushroom*4', 'land/0/3', 'm'),
    ('soup', 'land/0/3', 'W'),
    ('coat', 'land/2/2', 'P'),
    ('canoe', 'land/1/3', 'F'),
    ('land/2/3 f', 'land/2/3', 'f'),
    ('temple/0/1 g', 'temple/0/1', 'statues'),
    ('temple/1/1 g', 'temple/1/1', 61, 'RRRRUULLDLURRRRRRDRU'),
    ('temple/1/0 Q', 'temple/1/0', 'Q'),
    ('gem*2 silver', 'temple/1/0', 'c'),
    ('land/0/0 f', 'land/0/0', 'f'),
    ('feather', 'land/0/0', 'c'),
    ('frost/0/0', 'frost/0/1', 78, 'RRURULDLUU'),
    ('frost/1/0', 'frost/0/0', 90, 'LLLLLURURDRR'),
    ('frost/1/0 Q', 'frost/1/0', 'Q'),
    ('gem*3', 'frost/1/0', 'c'),
    ('scarf', 'land/1/2', 'G'),
    ('potion*2', 'land/1/2', 'R'),
    ('peak/0/1 f', 'peak/0/1', 'f'),
    ('end', 'peak/0/0', 'D')
)


def adventure(player, view, unused_is_turn):
    game = player.game
    if game.path:
        return None
    if 'talk' in view:
        return player.think(2, 6), {'choice': choose_talk(player, view['talk']['choices'])}
    if view['hp'] <= 2 and game.count('potion'):
        return player.think(0.5, 2), {'potion': True}

    # Step out of the red
    beside = BESIDE[game.cell]
    if game.cell in view['danger'] and player.luck(0.4, 1):
        steps = [step for step, cell in enumerate(beside) if cell is not None and game.is_open(cell) and cell not in view['danger']]
        if steps:
            return player.think(0.3, 1.2), {'step': player.rand.choice(steps)}

    # Hit a monster that's beside the player
    for monster in game.monsters:
        if game.count('sword') and monster['cell'] in beside:
            return player.think(0.3, 1), {'step': beside.index(monster['cell'])}

    # Do what's next
    notes = player.memory
    if not notes:
        notes.update(quest=0, start=None)
    while is_done(game, QUESTS[notes['quest']][0]):
        notes.update(quest=notes['quest'] + 1, start=None)
    _, place, target, *steps = QUESTS[notes['quest']]
    if game.place != place:
        notes['start'] = None
    elif steps and game.cell == target and notes['start'] is None:
        notes['start'] = (game.steps, game.now)
    if notes['start'] is not None:
        first, now = notes['start']
        index = game.steps - first
        if index >= len(steps[0]) or game.now > now + 60:
            # It's a mess, so go away and come back
            return player.think(1, 3), {'home': True}
        step = 'URDL'.index(steps[0][index])
    else:
        step = find_step(game, *find_target(game, place, target), notes)
        if step is None:
            # There's a puzzle in the way again
            notes['quest'] -= 1
            return player.think(1, 3), {'to': game.cell}
    if beside[step] in view['danger']:
        return player.think(0.3, 1), {'to': game.cell}
    return 0.2, {'step': step}


def choose_talk(player, choices):
    """Choose what to say"""
    if not choices:
        return 0
    game = player.game
    gives = [choice[3].split() for choice in game.talk['choices']]
    for index, names in enumerate(gives):
        if 'lantern' in names or ('potion' in names and game.has('coin*5')):
            return index
        if ('riddle' in names and player.luck(0.4, 1)) or ('peace' in names and player.luck(0.2, 1)):
            return index
    return player.rand.choice([index for index, names in enumerate(gives) if 'peace' not in names and 'bought' not in names])


def is_done(game, done):
    """Does the player have what they need, or are they in a place, or is something that was in a place gone or rested at?"""
    place, _, char = done.partition(' ')
    if '/' not in place:
        return game.has(done)
    if char == 'f':
        return game.rest[0] == place
    return any(f'{place}:{cell}' in game.used for cell in find_cells(place, char)) if char else game.place == place


def find_cells(place, char):
    """Get the cells of a place's map that have a character"""
    return [cell for cell, other in enumerate(MAPS[place]) if other == char]


def find_target(game, place, target):
    """Get the place and the cells to walk to, to do what's next"""
    if target == 'R' and not game.has('coin*8'):
        # Monsters are full of coins. They come back after a rest.
        place, target = 'land/2/2', 'A'
        if all(f'{place}:{cell}' in game.beaten for cell in find_cells(place, target)):
            place, target = 'land/1/2', 'f'
    if target == 'statues':
        target = '231'[len(game.touched)]
    if game.place == place and target in ('A', 'Q'):
        return place, [monster['cell'] for monster in game.monsters]
    cells = find_cells(place, target) if isinstance(target, str) else [target]
    return place, [cell for cell in cells if f'{place}:{cell}' not in game.used]


def find_step(game, place, cells, notes):
    """Get the direction of the next step of the shortest walk to any of a place's cells, or None if there isn't one"""
    start = (game.place, game.cell)
    targets = {(place, cell) for cell in cells}
    if notes.get('targets') != targets or start not in notes['route']:
        # Look for the way through every place, but not across the ice. The player can't see the monsters that are far away.
        world = copy.copy(game)
        world.monsters = []
        ways = {start: None}
        queue = deque([start])
        while queue and not targets & ways.keys():
            here = queue.popleft()
            world.place = here[0]
            world.blocks = game.blocks if here[0] == game.place else find_cells(here[0], 'b')
            for step, cell in enumerate(BESIDE[here[1]]):
                if cell is None:
                    there = world.get_beside(here[1], step)
                    if not world.has((PLACES[there[0]].needs or ('',))[0]):
                        continue
                elif (here[0], cell) in targets:
                    there = here[0], cell
                elif world.at(cell)[0] == 'door' and world.has(''.join(world.at(cell)[5:6])):
                    there = world.at(cell)[2], world.at(cell)[3] + world.at(cell)[4] * COLUMNS
                elif cell not in world.blocks and (world.is_open(cell) or world.has(OBSTACLES.get(world.at(cell), ('magic',))[0])):
                    there = here[0], cell
                else:
                    continue
                if there not in ways:
                    ways[there] = (here, step)
                    queue.append(there)

        # Remember the way
        notes.update(targets=targets, route={})
        there = next(iter(targets & ways.keys()), start)
        while ways[there] is not None:
            there, step = ways[there]
            notes['route'][there] = step
    return notes['route'].get(start)


#
# Party
#


def trivia(player, unused_view, is_turn):
    if not is_turn:
        return None
    choice = player.game.right if player.luck(0.1, 0.75) else player.rand.randrange(4)
    return player.think(3, 9), {'choice': choice}


def hive_mind(player, unused_view, is_turn):
    return (player.think(3, 8), {'choice': player.rand.choices(range(4), (5, 3, 2, 1))[0]}) if is_turn else None


def fibs(player, view, is_turn):
    if not is_turn:
        return None
    if view['phase'] == 'write':
        return player.think(15, 45), {'fib': f'{player.rand.choice(FACTS)[1]} {player.seat}'}
    options = [index for index in range(len(view['options'])) if index != view['mine']]
    truth = next(index for index, option in enumerate(player.game.options) if not option['authors'])
    return player.think(6, 15), {'option': truth if player.luck(0, 0.4) else player.rand.choice(options)}


def doodle(player, view, is_turn):
    if view['phase'] != 'draw':
        return None
    if view['drawer'] == player.seat:
        points = [player.rand.randrange(1000) for _ in range(20)]
        return player.think(1.5, 4), {'color': '#000000', 'points': points}
    if not is_turn:
        return None
    strokes = len(player.game.strokes)
    is_right = strokes >= 3 and player.luck(0.08, 0.3)
    return player.think(4, 9), {'guess': player.game.words[view['drawer']] if is_right else 'house party'}


def impostor(player, view, is_turn):
    if not is_turn:
        return WATCH if view['phase'] == 'clue' else None
    if view['phase'] == 'clue':
        return player.think(5, 12), {'done': True}
    if view['phase'] == 'guess':
        right = view['choices'].index(player.game.word)
        return player.think(5, 15), {'guess': right if player.luck(0.2, 0.6) else player.rand.randrange(len(view['choices']))}
    others = [seat for seat in player.game.seats() if seat != player.seat]
    is_right = player.game.impostor != player.seat and player.luck(0.2, 0.6)
    return player.think(15, 30), {'vote': player.game.impostor if is_right else player.rand.choice(others)}


def bingo(player, view, unused_is_turn):
    if view['penalty']:
        return None
    if any(all(cell in view['marks'] for cell in line) for line in LINES):
        return player.think(0.8, 2.5), {'bingo': True}
    called = player.game.balls[:player.game.calls]
    cells = [cell for cell, number in enumerate(view['card']) if number in called and cell not in view['marks']]

    # Listening for the next number is something to do
    return (player.think(1, 3), {'cell': cells[0]}) if cells else (player.think(2, 3), None)


#
# Action
#


def derby(player, view, unused_is_turn):
    if view['phase'] == 'result':
        return None

    # Skilled players stop faster when the light turns red
    is_green = view['phase'] == 'green'
    if view['phase'] == 'red' and player.game.now - player.game.red_time < player.think(0.35, 0.65):
        is_green = True
    foot = 1 - (player.game.feet[player.seat] or 0)
    return player.think(0.13, 0.19), {'foot': foot if player.luck(0.9, 1) else 1 - foot} if is_green else None


def quick_draw(player, view, is_turn):
    if not is_turn:
        return None
    if view['phase'] == 'draw':
        return player.think(0.25, 0.45), {'ms': None}
    if view['word'] is not None and view['word'] != player.memory.get('word'):
        player.memory['word'] = view['word']
        if player.luck(0.3, 0.05):
            return 0.4, {}
    return 0.05, None


def snakes(player, view, unused_is_turn):
    if not view['alive']:
        return None
    game = player.game
    head = game.snakes[player.seat][0]
    apple = min(game.apples, key=lambda cell: abs(cell[0] - head[0]) + abs(cell[1] - head[1]))
    best, best_value = None, None
    for turn, step in enumerate(STEPS):
        ahead = [head[0] + step[0], head[1] + step[1]]
        if turn != (game.directions[player.seat] + 2) % 4:
            value = -(abs(apple[0] - ahead[0]) + abs(apple[1] - ahead[1])) + player.rand.random()
            if not game.is_free(*ahead) and player.luck(0.85, 1):
                value -= 1000
            if best is None or value > best_value:
                best, best_value = turn, value
    return player.think(0.14, 0.3), {'turn': best}


def hot_potato(player, view, is_turn):
    if not is_turn:
        return None
    if 'targets' in view:
        return player.think(0.8, 2), {'throw': player.rand.choice(view['targets'])}
    right = view['choices'].index(view['find'])
    return player.think(1.2, 3), {'choice': right if player.luck(0.85, 1) else player.rand.randrange(len(view['choices']))}


def echo(player, view, unused_is_turn):
    # Watching the pattern is something to do
    if not view['playing']:
        return (0.5, None) if view['phase'] == 'watch' and player.seat in player.game.alive else None
    right = player.game.pattern[view['taps']]
    is_right = player.rand.random() > (0.09 - 0.07 * player.skill) * max(1, view['length'] - 4) / 4
    return player.think(0.4, 0.8), {'pad': right if is_right else (right + 1) % 4}


def contraption(player, view, unused_is_turn):
    if view['phase'] == 'workshop':
        # Someone that's new to it starts small
        return player.think(3, 6), {'size': min(3, int(4 * player.skill))}
    if view['phase'] == 'done':
        return player.think(4, 8), {'next': True}

    # Everyone works on their own part, if there are enough of them
    parts = [index for index, part in enumerate(view['parts']) if part['open']]
    index = parts[player.seat % len(parts)]
    part = player.game.parts[index]
    if player.memory.get('part') != (len(view['shelf']), index):
        # Figure it out
        player.memory.update(part=(len(view['shelf']), index), goal=part.get_step())
        return player.think(10, 30), None
    if player.luck(0.6, 0.95):
        return player.think(1.5, 5), {'part': index, **part.get_step()}
    if player.luck(0.4, 0.1):
        return player.think(4, 8), {'part': index, 'hint': True}

    # Try something
    tries = {
        'gears': ('gear', 'gears'), 'pipes': ('pipe', 'pipes'), 'levers': ('lever', 'levers'), 'mirrors': ('mirror', 'mirrors'),
        'scale': ('weight', 'weights'), 'lock': ('dial', 'dials')
    }
    name, many = tries[part.KIND]
    move = {name: player.rand.randrange(len(part.view()[many]))}
    if part.KIND == 'gears':
        move['peg'] = player.rand.randrange(len(part.view()['pegs']))
    elif part.KIND == 'scale':
        move['hook'] = player.rand.randrange(len(part.view()['hooks']))
    elif part.KIND == 'lock':
        move['turn'] = 1
    return player.think(1.5, 5), {'part': index, **move}


BOTS = {
    'adventure': adventure,
    'backgammon': backgammon,
    'battleship': battleship,
    'bingo': bingo,
    'checkers': checkers,
    'chess': chess,
    'conquest': conquest,
    'contraption': contraption,
    'crazyEights': crazy_eights,
    'derby': derby,
    'doodle': doodle,
    'dots': dots,
    'echo': echo,
    'fibs': fibs,
    'fourInARow': four_in_a_row,
    'hiveMind': hive_mind,
    'hotPotato': hot_potato,
    'impostor': impostor,
    'liarsDice': liars_dice,
    'mancala': mancala,
    'memory': memory,
    'mines': mines,
    'mystery': mystery,
    'quickDraw': quick_draw,
    'reversi': reversi,
    'snakes': snakes,
    'ticTacToe': tic_tac_toe,
    'trivia': trivia,
    'twenty48': twenty48,
    'wordRace': word_race,
    'yacht': yacht
}
