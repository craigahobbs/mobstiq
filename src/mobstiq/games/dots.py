# Licensed under the MIT License
# https://github.com/craigahobbs/mobstiq/blob/main/LICENSE

"""
Dots and Boxes
"""

from ..game import InvalidMove, TurnGame, move_int


# The number of boxes across and down
SIZE = 5

# The number of horizontal edges - they come first, by row. The vertical edges, by row, follow.
HORIZONTAL = (SIZE + 1) * SIZE


def box_edges(box):
    """Get the four edges of a box"""
    row, column = divmod(box, SIZE)
    left = HORIZONTAL + row * (SIZE + 1) + column
    return (row * SIZE + column, (row + 1) * SIZE + column, left, left + 1)


class Dots(TurnGame):
    INFO = {
        'name': 'dots',
        'title': 'Dots & Boxes',
        'emoji': '🔲',
        'color': '#5e35b1',
        'group': 'Table',
        'minPlayers': 2,
        'maxPlayers': 6,
        'computer': True,
        'description': 'Draw a line. Close a box. Try not to set up the next player.',
        'rules': [
            'Take turns drawing a line between two dots.',
            'Draw the fourth side of a box to claim it - and go again.',
            'The most boxes wins.'
        ]
    }
    POINTS = ('box', 'boxes')


    def __init__(self, names, now, rand):
        super().__init__(names, now, rand)

        # The seats of the players that drew each edge and claimed each box
        self.edges = [None] * (2 * HORIZONTAL)
        self.boxes = [None] * (SIZE * SIZE)
        self.last = None

        # Did the current player claim a box, so that they go again?
        self.is_again = False


    def take_turn(self, move):
        edge = move_int(move, 'edge', len(self.edges))
        if self.edges[edge] is not None:
            raise InvalidMove('The line is drawn already')
        self.edges[edge] = self.turn
        self.last = edge
        claimed = [
            box for box in range(len(self.boxes))
            if edge in box_edges(box) and all(self.edges[box_edge] is not None for box_edge in box_edges(box))
        ]
        for box in claimed:
            self.boxes[box] = self.turn
        self.scores[self.turn] += len(claimed)
        self.is_again = bool(claimed)
        if None not in self.boxes:
            self.finish_scores()
        elif claimed:
            self.event('coin')
        else:
            self.event('blip')
            self.turn = self.next_seat(self.turn)


    def prompt(self, seat):
        if seat is None:
            return 'Draw the last side of a box to claim it, and go again. The most boxes wins.'
        if seat != self.turn:
            return None
        if self.is_again:
            return 'That\'s yours! Go again.'
        return 'Tap between two dots. The last side of a box claims it.'


    def view(self, seat):
        return {'edges': self.edges, 'boxes': self.boxes, 'last': self.last}
