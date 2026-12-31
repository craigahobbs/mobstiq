# Licensed under the MIT License
# https://github.com/craigahobbs/mobstiq/blob/main/LICENSE

"""
The Battleship computer player - it only knows what its own screen would show
"""

from ..games.battleship import SHIPS, SIZE


# How often each level, from easy to hard, just fires anywhere
WILD = (0.75, 0.1, 0)

# How much likelier each hit that a ship would explain makes it
HIT_ODDS = 30


def choose(game, seat, level, rand):
    """Choose a move for a player, at a level. If the level is None, it's the best guess."""
    view = game.view(seat)
    if view['placing']:
        return {'ready': True}
    ocean = view['oceans'][1 - seat]
    sunk = {cell for ship in ocean['ships'] for cell in ship}
    hits = {cell for cell in ocean['hits'] if cell not in sunk}
    blocked = {*ocean['misses'], *sunk}
    cells = [cell for cell in range(SIZE * SIZE) if cell not in blocked and cell not in hits]

    # Only the hard level is clever about where to look for the next ship
    level = len(WILD) - 1 if level is None else level
    if rand.random() >= WILD[level] and (hits or level == len(WILD) - 1):
        lengths = list(SHIPS)
        for ship in ocean['ships']:
            lengths.remove(len(ship))
        odds = get_odds(lengths, hits, blocked)
        best = max(odds[cell] for cell in cells)
        cells = [cell for cell in cells if odds[cell] == best]
    return {'cell': rand.choice(cells)}


def get_odds(lengths, hits, blocked):
    """Get how likely it is that each cell has a ship, from everywhere that each ship could be"""
    odds = [0] * (SIZE * SIZE)
    for length in lengths:
        for line in range(SIZE):
            for start in range(SIZE - length + 1):
                across = [line * SIZE + start + offset for offset in range(length)]
                for ship in (across, [cell % SIZE * SIZE + cell // SIZE for cell in across]):
                    if blocked.isdisjoint(ship):
                        ship_odds = HIT_ODDS ** len(hits.intersection(ship))
                        for cell in ship:
                            odds[cell] += ship_odds
    return odds
