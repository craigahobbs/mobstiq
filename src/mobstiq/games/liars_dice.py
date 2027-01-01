# Licensed under the MIT License
# https://github.com/craigahobbs/mobstiq/blob/main/LICENSE

"""
Liar's Dice
"""

from ..game import InvalidMove, TurnGame, move_int


# The number of dice that each player starts with, by the number of players - with more, there are 2
DICE = {2: 5, 3: 4, 4: 3}

# How long the dice are shown after a call, in seconds
REVEAL_SECONDS = 7


class LiarsDice(TurnGame):
    INFO = {
        'name': 'liarsDice',
        'title': 'Liar\'s Dice',
        'emoji': '🤥',
        'color': '#7b1f3a',
        'group': 'Table',
        'minPlayers': 2,
        'maxPlayers': 6,
        'description': 'Hide your dice, raise the bid, and call the bluff.',
        'rules': [
            'Everyone rolls in secret. Bid how many dice show a number, counting everyone\'s dice. Ones are wild!',
            'Each bid must be higher - more dice, or as many dice with a higher number.',
            'Don\'t believe the last bid? Call them a liar! If the dice are there, you lose a die. If not, they do.',
            'The last player with dice wins.'
        ]
    }


    def __init__(self, names, now, rand):
        super().__init__(names, now, rand)

        # The scores are the number of dice that each player has left
        self.scores = [DICE.get(len(names), 2)] * len(names)
        self.dice = []
        self.bid = None
        self.bidder = None
        self.call = None
        self.starter = 0
        self.roll()


    def roll(self):
        """Roll everyone's dice"""
        self.dice = [sorted(self.rand.randint(1, 6) for _ in range(count)) for count in self.scores]
        self.bid = None
        self.bidder = None
        self.call = None
        self.turn = self.starter


    def alive(self):
        """Get the seats of the players that have dice"""
        return [seat for seat, count in enumerate(self.scores) if count]


    def next_seat(self, seat, step=1):
        # Skip the players with no dice
        seat = super().next_seat(seat, step)
        while not self.scores[seat]:
            seat = super().next_seat(seat, step)
        return seat


    def take_turn(self, move):
        # Call the last bid?
        if move.get('liar'):
            if self.bid is None:
                raise InvalidMove('There is no bid')
            self.call_liar()
            return

        # Raise the bid
        count, face = move_int(move, 'count', sum(self.scores) + 1), move_int(move, 'face', 7)
        if not count or not face or (self.bid is not None and [count, face] <= self.bid):
            raise InvalidMove('The bid must be higher')
        self.bid = [count, face]
        self.bidder = self.turn
        self.event('drumTomMid')
        self.turn = self.next_seat(self.turn)


    def call_liar(self):
        """Show the dice - either the bidder or the caller loses a die"""
        count, face = self.bid
        found = sum(die in (1, face) for dice in self.dice for die in dice)
        loser = self.turn if found >= count else self.bidder
        self.call = {'caller': self.turn, 'found': found, 'loser': loser}
        self.scores[loser] -= 1
        self.starter = loser if self.scores[loser] else self.next_seat(loser)
        self.turn = None
        if found >= count:
            self.event('powerdown', f'It\'s true! {self.names[loser]} loses a die.')
        else:
            self.event('explosion', f'Liar! {self.names[loser]} loses a die.')
        self.start_timer(REVEAL_SECONDS, False)


    def timeout(self):
        alive = self.alive()
        if len(alive) == 1:
            self.finish(alive, 'Everyone else is out of dice')
        else:
            self.roll()
            self.event('drumHihat')


    def left(self, seat):
        # The player's dice are gone. The rest of the round continues, unless it can't.
        self.scores[seat] = 0
        self.dice[seat] = []
        alive = self.alive()
        if len(alive) <= 1:
            self.finish(alive, 'Everyone else is out of dice')
        elif self.call is not None:
            if self.starter == seat:
                self.starter = self.next_seat(seat)
        elif seat in (self.turn, self.bidder):
            self.starter = self.next_seat(seat)
            self.roll()


    def status(self, seat):
        return super().status(seat) if self.call is None else 'Who was right?'


    def prompt(self, seat):
        if self.call is not None:
            return None
        if seat is None:
            return 'Is a bid a lie? Call it! Whoever\'s wrong loses a die, and the last player with dice wins.'
        if seat != self.turn:
            return 'Watch the bids. Does everyone have what they say?'
        if self.bid is None:
            return 'Say how many dice show a number - yours, and what you guess that the others have'
        return f'Bid higher - or if you don\'t believe {self.names[self.bidder]}, call them a liar'


    def view(self, seat):
        return {
            'dice': [
                dice if self.call is not None or seat == dice_seat else [0] * len(dice)
                for dice_seat, dice in enumerate(self.dice)
            ],
            'bid': self.bid,
            'bidder': self.bidder,
            'call': self.call,
            'total': sum(len(dice) for dice in self.dice)
        }
