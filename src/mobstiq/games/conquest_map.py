# Licensed under the MIT License
# https://github.com/craigahobbs/mobstiq/blob/main/LICENSE

"""
Conquest's maps

A map is made of small hexagons, in rows. Every other row is half a hexagon to the right. Lands are grown from the middle, one next to
the other, and then neighbors are grouped into realms. Each game has a new one.
"""

import math


# The number of rows and columns of hexagons. There's always sea around the edge.
ROWS = 24
COLUMNS = 24

# The size of a hexagon, and the distance between rows. They're integers so that the maps' shapes are small.
WIDTH = 20
HEIGHT = 23
STEP = 17

# The space around a map
MARGIN = 3

# A hexagon's corners, clockwise from the top. The edge that starts at each has the neighbor with the same index.
CORNERS = ((10, 0), (20, 6), (20, 17), (10, 23), (0, 17), (0, 6))

# The part of the map that's land
LAND_PART = 0.68

# The number of lands in a realm
REALM_SIZES = (3, 6)

# The realms - each has a name, an emoji, and the names of its lands
REALMS = (
    ('The Pickle Coast', '🥒', ('Brine Bay', 'Dillport', 'Gherkin Gulch', 'Sour Point', 'Cuke Harbor', 'Vinegar Falls')),
    ('The Frozen Bits', '🧊', ('Brrgen', 'Icicle Row', 'Slush Valley', 'Mitten Hill', 'Snowglobe', 'Chilly Nook')),
    ('Dragonia', '🐉', ('Scorch', 'Emberton', 'Smoky Hollow', 'Scale Ridge', 'Toasty Heath', 'Cinder Keep')),
    ('Cheddarshire', '🧀', ('Gouda Glen', 'Brie-on-Sea', 'Mozzarell', 'Fondue Flats', 'Rindwick', 'Holey Moor')),
    ('The Mushroom Marsh', '🍄', ('Sporeham', 'Toadstool', 'Boggy Bottom', 'Squelch', 'Damp End', 'Puddleby')),
    ('Bananaland', '🍌', ('Peel Island', 'Bunchville', 'Slippery Slope', 'Split Rock', 'Monkey Bend', 'Yellowton')),
    ('The Haunted Hills', '👻', ('Booville', 'Creaky Gate', 'Wailing Wood', 'Cobweb Corner', 'Gravely', 'Moanington')),
    ('Teacup Isles', '🫖', ('Earl Grey', 'Crumpet', 'Scone Abbey', 'Milk First', 'Biscuit Tin', 'Two Sugars')),
    ('The Sock Desert', '🧦', ('Lost Left', 'Odd Dunes', 'Laundry Oasis', 'Lint Flats', 'Ankle Deep', 'Holey Toe')),
    ('Pirate Keys', '🦜', ('Plank End', 'Rum Rock', 'Buried Beach', 'Hook Cove', 'Yo-Ho-Holm', 'Scurvy Sound'))
)


def get_neighbors(cell):
    """Get a hexagon's neighbors - to the upper right, and then clockwise. None are off of the map, if it isn't at its edge."""
    row, column = divmod(cell, COLUMNS)
    right = row % 2
    return (
        cell - COLUMNS + right, cell + 1, cell + COLUMNS + right, cell + COLUMNS + right - 1, cell - 1, cell - COLUMNS + right - 1
    ) if 0 < row < ROWS - 1 and 0 < column < COLUMNS - 1 else ()


def grow_lands(count, rand):
    """Grow a number of lands. Returns the map of hexagon to land, or None if it ran out of room."""
    inside = [cell for cell in range(ROWS * COLUMNS) if get_neighbors(cell)]
    size = round(LAND_PART * len(inside) / count)
    lands = {}
    coast = {ROWS // 2 * COLUMNS + COLUMNS // 2}
    for land in range(count):
        # Start next to the most land, so that there aren't many holes, and near the middle
        cell = max(sorted(coast), key=lambda cell: near_count(lands, cell) - get_distance(cell) / 60 + rand.uniform(0, 2))
        goal = size + rand.randint(-2, 2)
        edge = {cell}
        grown = 0
        while edge and grown < goal:
            # Stay round
            cell = max(sorted(edge), key=lambda cell, land=land: near_count(lands, cell, land) - get_distance(cell) / 150 + rand.random())
            lands[cell] = land
            grown += 1
            nears = {near for near in get_neighbors(cell) if near not in lands and get_neighbors(near)}
            edge = (edge | nears) - {cell}
            coast = (coast | nears) - {cell}
        if grown < goal // 2 or not coast:
            return None

    # Fill in the ponds
    for cell in inside:
        nears = [lands.get(near) for near in get_neighbors(cell)]
        if cell not in lands and nears.count(None) < 2:
            lands[cell] = max(nears, key=lambda land: -1 if land is None else nears.count(land))
    return lands


def get_distance(cell):
    """Get how far a hexagon is from the middle of the map"""
    x, y = get_place(cell)
    return math.hypot(x - COLUMNS * WIDTH / 2, y - ROWS * STEP / 2)


def near_count(lands, cell, land=None):
    """Get the number of a hexagon's neighbors that are a land, or any land"""
    return sum(near in lands and land in (None, lands[near]) for near in get_neighbors(cell))


def group_realms(borders, rand):
    """Group neighboring lands into realms. Returns the lands of each, or None if there are some left over."""
    low, high = REALM_SIZES
    left = set(range(len(borders)))
    realms = []
    while left:
        # Start with the land that has the fewest neighbors left, so that no one is left alone
        realm = [min(sorted(left), key=lambda land: len(borders[land] & left) + rand.random())]
        size = rand.randint(low + 1, high - 1)
        while len(realm) < size:
            near = {near for land in realm for near in borders[land]} & left - set(realm)
            if not near:
                break
            realm.append(max(sorted(near), key=lambda land: len(borders[land] & set(realm)) + rand.random()))
        left -= set(realm)
        if len(realm) < low:
            return None
        realms.append(sorted(realm))
    return realms if len(realms) <= len(REALMS) else None


def get_shape(cells):
    """Get the outline of a set of hexagons, as an SVG path"""
    edges = {}
    for cell in sorted(cells):
        row, column = divmod(cell, COLUMNS)
        left, top = column * WIDTH + row % 2 * WIDTH // 2, row * STEP
        corners = [(left + x, top + y) for x, y in CORNERS]
        for index, near in enumerate(get_neighbors(cell)):
            if near not in cells:
                edges[corners[index]] = corners[(index + 1) % 6]

    # Follow the edges around
    path = []
    while edges:
        corner = next(iter(edges))
        points = []
        while corner in edges:
            points.append(f'{corner[0]} {corner[1]}')
            corner = edges.pop(corner)
        path.append(f'M{"L".join(points)}Z')
    return ''.join(path)


def get_middle(cells):
    """Get the middle of a land - the hexagon that has the most of it around it, and is the nearest to its center"""
    lands = dict.fromkeys(cells, 0)
    places = {cell: get_place(cell) for cell in cells}
    x, y = (sum(place[axis] for place in places.values()) / len(cells) for axis in (0, 1))
    return places[max(
        sorted(cells), key=lambda cell: 12 * near_count(lands, cell) - abs(places[cell][0] - x) - abs(places[cell][1] - y)
    )]


def get_place(cell):
    """Get where the middle of a hexagon is"""
    row, column = divmod(cell, COLUMNS)
    return column * WIDTH + row % 2 * WIDTH // 2 + WIDTH // 2, row * STEP + HEIGHT // 2


def create_map(count, rand):
    """Create a map with a number of lands. Returns its box, its lands, its realms, and the set of each land's neighbors."""
    while True:
        cell_lands = grow_lands(count, rand)
        if cell_lands is None:
            continue
        borders = [set() for _ in range(count)]
        for cell, land in cell_lands.items():
            borders[land].update(cell_lands[near] for near in get_neighbors(cell) if cell_lands.get(near, land) != land)
        groups = group_realms(borders, rand)
        if groups is not None:
            break

    # The map's left, top, width, and height, with room for the outline
    places = [get_place(cell) for cell in cell_lands]
    left, right = min(x for x, _ in places) - WIDTH // 2, max(x for x, _ in places) + WIDTH // 2
    top, bottom = min(y for _, y in places) - HEIGHT // 2, max(y for _, y in places) + HEIGHT // 2 + 1
    box = [left - MARGIN, top - MARGIN, right - left + 2 * MARGIN, bottom - top + 2 * MARGIN]

    lands = [None] * count
    realms = []
    for group, (name, emoji, land_names) in zip(groups, rand.sample(REALMS, len(groups))):
        # A realm is worth more if it's bigger, and if there are more lands to defend
        exposed = sum(not borders[land] <= set(group) for land in group)
        cells = {cell for cell, land in cell_lands.items() if land in group}
        realms.append({
            'name': name, 'emoji': emoji, 'bonus': max(2, (len(group) + exposed) // 2), 'lands': group, 'shape': get_shape(cells)
        })
        for land, land_name in zip(group, rand.sample(land_names, len(group))):
            cells = {cell for cell, other in cell_lands.items() if other == land}
            x, y = get_middle(cells)
            lands[land] = {'name': land_name, 'shape': get_shape(cells), 'x': x, 'y': y}
    return box, lands, realms, borders
