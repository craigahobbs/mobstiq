# Licensed under the MIT License
# https://github.com/craigahobbs/mobstiq/blob/main/LICENSE

"""
The Dots & Boxes computer player
"""

from ..games.dots import HORIZONTAL, SIZE, box_edges
from .search import WIN, Position


# The edges of each box, and the boxes of each edge
BOX_EDGES = [box_edges(box) for box in range(SIZE * SIZE)]
EDGE_BOXES = [[box for box in range(SIZE * SIZE) if edge in BOX_EDGES[box]] for edge in range(2 * HORIZONTAL)]


class DotsPosition(Position):
    __slots__ = ('edges', 'counts', 'scores', 'order')

    LEVELS = ((1, 1000, 0.35), (2, 2000, 0.05), (40, 40000, 0))


    def __init__(self, turn, edges, counts, scores, order):
        super().__init__(turn)

        #: Is each edge drawn?
        self.edges = edges

        #: The number of each box's edges that are drawn
        self.counts = counts

        self.scores = scores

        #: The seats of the players that are still in the game, in turn order
        self.order = order


    @classmethod
    def start(cls, game):
        edges = [edge is not None for edge in game.edges]
        return cls(game.turn, edges, [sum(edges[edge] for edge in box) for box in BOX_EDGES], game.scores, game.seats())


    @staticmethod
    def move_args(move):
        return {'edge': move}


    def all_moves(self):
        return [edge for edge, is_drawn in enumerate(self.edges) if not is_drawn]


    def moves(self):
        # A box that can be closed? Close it - or, if that would leave this player to open the next chain, give up the chain's
        # last two boxes instead. The other player closes both with one line, and then they open the next chain.
        counts = self.counts
        for box, count in enumerate(counts):
            if count == 3:
                edge = self.free_edge(box)
                gifts = [
                    self.free_edge(other, edge) for other in EDGE_BOXES[edge] if other != box and counts[other] == 2
                ]
                return [edge, *gifts]

        # Lines that don't let the next player close a box, if there are any
        moves = self.all_moves()
        safe = [edge for edge in moves if all(counts[box] < 2 for box in EDGE_BOXES[edge])]
        if safe:
            return safe

        # Open a chain, the shortest first - it doesn't matter where, except that the middle of a chain of two isn't a gift
        chains = []
        seen = set()
        for edge in moves:
            if edge not in seen:
                chain = self.get_chain(edge)
                seen.update(chain)
                chains.append((len(chain), min(chain, key=lambda edge: -sum(counts[box] == 2 for box in EDGE_BOXES[edge]))))
        return [edge for _, edge in sorted(chains)]


    def free_edge(self, box, but=None):
        """Get a box's first edge that isn't drawn"""
        return next(edge for edge in BOX_EDGES[box] if not self.edges[edge] and edge != but)


    def get_chain(self, edge):
        """Get the edges that aren't drawn of the chain of boxes, with two such edges each, that an edge is part of"""
        chain = {edge}
        edges = [edge]
        while edges:
            for box in EDGE_BOXES[edges.pop()]:
                if self.counts[box] == 2:
                    for near in BOX_EDGES[box]:
                        if not self.edges[near] and near not in chain:
                            chain.add(near)
                            edges.append(near)
        return chain


    def play(self, move):
        edges, counts, scores = list(self.edges), list(self.counts), list(self.scores)
        edges[move] = True
        turn = self.order[(self.order.index(self.turn) + 1) % len(self.order)]
        for box in EDGE_BOXES[move]:
            counts[box] += 1
            if counts[box] == 4:
                scores[self.turn] += 1
                turn = self.turn
        return DotsPosition(None if all(edges) else turn, edges, counts, scores, self.order)


    def score(self, seat):
        lead = self.scores[seat] - max(self.scores[other] for other in self.order if other != seat)
        if self.turn is None:
            lead += WIN if lead > 0 else -WIN if lead < 0 else 0
        return lead
