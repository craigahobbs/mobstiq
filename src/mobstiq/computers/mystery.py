# Licensed under the MIT License
# https://github.com/craigahobbs/mobstiq/blob/main/LICENSE

"""
The Murder at the Manor computer player

It only knows what its own detective knows. The easy level crosses out the cards that it's seen, and the medium level what everyone else
doesn't have. The hard level imagines many ways that the cards could have been dealt, and asks the question that narrows them down the most.
"""

from collections import Counter
from itertools import product
import math

from ..games.mystery import CARDS, KINDS, NO, STARTS, UNSURE, YES


# The number of deals that the hard level imagines, how many times it tries, and the number of questions that it considers
DEALS = 150
TRIES = 600
QUESTIONS = 60

# How often each level, from easy to hard, asks about just anything
WILD = (0.5, 0.15, 0)


def choose(game, seat, level, rand):
    """Choose a move for a player, at a level. If the level is None, it's the best move."""
    if game.phase == 'show':
        return {'show': choose_show(game, seat, level, rand)}

    # Who could it be?
    is_best = level is None or level == len(WILD) - 1
    deals = imagine_deals(game, seat, rand) if is_best else []
    cases = {case for _, case in deals} or get_cases(game, seat, level)
    if len(cases) == 1:
        return {'accuse': list(cases.pop())}
    if game.phase == 'think':
        return {'done': True}
    if deals:
        return {'ask': choose_question(game, seat, deals, rand)}
    if rand.random() < WILD[level or 0]:
        return {'ask': [start + rand.randrange(count) for start, (_, count) in zip(STARTS, KINDS)]}
    return {'ask': list(rand.choice(sorted(cases)))}


def choose_show(game, seat, level, rand):
    """Choose a card to show - it's best to show one that they've seen"""
    question = game.log[-1]
    shows = game.get_shows()
    if level != 0:
        seen = [
            old['card'] for old in game.log[:-1] if old.get('shower') == seat and old['asker'] == question['asker'] and old['card'] in shows
        ]
        shows = seen or shows
    return rand.choice(shows)


def get_cases(game, seat, level):
    """Get who, with what, and where it could have been, from the cards that are crossed out"""
    left = []
    for start, (_, count) in zip(STARTS, KINDS):
        cards = range(start, start + count)
        known = game.known[seat]
        if level == 0:
            # Only the cards that they've seen
            left.append([card for card in cards if card not in game.public and YES not in known[card]])
        else:
            # If no one has a card, it's the one
            no_one = [card for card in cards if card not in game.public and all(mark == NO for mark in known[card])]
            left.append(no_one or [card for card in cards if card not in game.public and YES not in known[card]])
    return set(product(*left)) - get_wrong(game)


def get_wrong(game):
    """Get the accusations that were wrong"""
    return {tuple(question['cards']) for question in game.log if 'wrong' in question}


def imagine_deals(game, seat, rand):
    """
    Imagine how the cards could have been dealt, from what a detective knows. Each is the seat that has each card, and the case. It's
    empty if there's too much to go on, and too few are found.
    """
    known = game.known[seat]
    wrong = get_wrong(game)
    open_cards = [card for card in range(CARDS) if card not in game.public and YES not in known[card]]
    start_owners = {card: known[card].index(YES) for card in range(CARDS) if YES in known[card]}
    start_room = [len(game.hands[seat]) - list(start_owners.values()).count(other) for other in range(len(game.names))]

    # Someone that showed a card has one of three
    showed = [
        (question['shower'], question['cards']) for question in game.log
        if question.get('shower') not in (None, seat) and question['asker'] != seat
    ]
    deals = []
    for _ in range(TRIES):
        owners, room = dict(start_owners), list(start_room)
        case = deal_cards(known, owners, room, open_cards, rand.sample(showed, len(showed)), rand)
        if case is not None and case not in wrong:
            deals.append((owners, case))
            if len(deals) == DEALS:
                break
    return deals if len(deals) > DEALS // 10 else []


def deal_cards(known, owners, room, cards, showed, rand):
    """Deal the cards that a detective doesn't know about. Returns the case, or None if it didn't work out."""
    def give(card, others):
        others = [other for other in others if known[card][other] == UNSURE and room[other]]
        if not others:
            return False
        owners[card] = rand.choice(others)
        room[owners[card]] -= 1
        return True

    for shower, choices in showed:
        if not any(owners.get(card) == shower for card in choices):
            choices = [card for card in choices if card in cards and card not in owners and known[card][shower] == UNSURE]
            if not choices or not give(rand.choice(choices), [shower]):
                return None
    case = []
    for start, (_, count) in zip(STARTS, KINDS):
        choices = [card for card in range(start, start + count) if card in cards and card not in owners]
        choices = [card for card in choices if UNSURE not in known[card]] or choices
        if not choices:
            return None
        case.append(rand.choice(choices))

    # The cards that the fewest detectives could have are first
    rest = [card for card in rand.sample(cards, len(cards)) if card not in owners and card not in case]
    rest.sort(key=lambda card: known[card].count(UNSURE))
    return tuple(case) if all(give(card, range(len(room))) for card in rest) else None


def choose_question(game, seat, deals, rand):
    """Choose the question whose answer says the most about who did it"""
    count = len(game.names)
    cards = {card for _, case in deals for card in case}
    kinds = [
        [card for card in range(start, start + size) if card in cards or card in game.hands[seat] or card in game.public]
        for start, (_, size) in zip(STARTS, KINDS)
    ]
    questions = sorted({tuple(rand.choice(kind) for kind in kinds) for _ in range(QUESTIONS)})

    def get_doubt(question):
        # What are the cases that are left after each answer?
        answers = {}
        for owners, case in deals:
            shows = [((owners[card] - seat) % count, card) for card in question if owners.get(card, seat) != seat]
            nearest = min(shows, default=(0, None))[0]
            answer = rand.choice([show for show in shows if show[0] == nearest]) if shows else None
            answers.setdefault(answer, Counter())[case] += 1
        return sum(-ways * math.log(ways / sum(cases.values())) for cases in answers.values() for ways in cases.values())

    return list(min(questions, key=get_doubt))
