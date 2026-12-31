# Licensed under the MIT License
# https://github.com/craigahobbs/mobstiq/blob/main/LICENSE

import json

from mobstiq.games.adventure import BESIDE, CELLS, EMOJIS, PICKUPS, POTION_HEARTS, START_HEARTS, STEP_SECONDS, Adventure
from mobstiq.games.adventure_world import COLUMNS, ENDINGS, GOALS, ITEMS, MAPS, MONSTERS, PEOPLE, PLACES, ROWS, STARS

from .bots import QUESTS, find_cells
from .fun import Simulation
from .util import GameTestCase, create_game


UP, RIGHT, DOWN, LEFT = range(4)


# Everything that a player can have
EVERYTHING = {name: 9 for name in ITEMS}


# Get the names in what something needs or gives
def get_names(needs):
    return {name.lstrip('!-').partition('*')[0] for name in needs.split()}


class TestWorld(GameTestCase):

    def test_maps(self):
        for name, place in PLACES.items():
            with self.subTest(place=name):
                self.assertListEqual([len(row) for row in place.map], [COLUMNS] * ROWS)
                chars = set(MAPS[name])
                self.assertSetEqual(chars - set('.#~!_gbo') - set(EMOJIS), set(place.things))
                self.assertEqual(len(find_cells(name, 'c')), len(place.chests))
                self.assertEqual(len(find_cells(name, 'b')), len(find_cells(name, 'o')))

                # The edges of the places that are beside each other match, and there's no way off the map
                game = create_game(Adventure, 1)
                game.place = name
                for cell in range(CELLS):
                    for step, beside in enumerate(BESIDE[cell]):
                        if beside is None:
                            other, other_cell = game.get_beside(cell, step)
                            is_open = other in PLACES and MAPS[other][other_cell] != '#'
                            self.assertEqual(MAPS[name][cell] != '#', is_open, (cell, step))


    def test_names(self):
        # Everything that's needed is given by something, and everyone is somewhere
        needs = set()
        gives = {'coin', 'star', 'mushroom', 'key', 'sheep', 'heart', 'heal'}
        people = {'story', 'loser', 'faint', 'sheep', 'ember'}
        for place in PLACES.values():
            gives.update(*map(get_names, place.chests))
            if place.needs is not None:
                needs.update(get_names(place.needs[0]))
            for kind, *thing in place.things.values():
                if kind == 'person':
                    people.add(thing[0])
                elif kind == 'door':
                    self.assertIn(MAPS[thing[1]][thing[2] + thing[3] * COLUMNS], '.', thing)
                    needs.update(*map(get_names, thing[4:5]))
        self.assertSetEqual(people, set(PEOPLE))
        for person in PEOPLE.values():
            for line_needs, line_gives, _, *choices in person.lines:
                needs.update(get_names(line_needs))
                gives.update(get_names(line_gives))
                for _, shown, cost, choice_gives, _ in choices[0] if choices else ():
                    needs.update(get_names(shown), get_names(cost))
                    gives.update(get_names(choice_gives))

            # They always have something to say
            self.assertEqual(person.lines[-1][0], '')
        for monster in MONSTERS.values():
            gives.update(get_names(monster.gives))
        for goal_needs, _ in GOALS:
            needs.update(get_names(goal_needs))
        self.assertSetEqual(needs - gives, set())
        self.assertSetEqual(set(ENDINGS) - gives, set())
        self.assertSetEqual(set(ITEMS) - gives, set())
        self.assertEqual(STARS, 10)


    def test_reach(self):
        # With everything, the player can get to everything in the world, and back
        game = create_game(Adventure, 1)
        opened = [f'{name}:{cell}' for name in PLACES for char in 'rdgc' for cell in find_cells(name, char)]
        start = game.place, game.cell
        ways = {start: set()}
        touched = set()
        places = [start]
        while places:
            here = places.pop()
            for step, cell in enumerate(BESIDE[here[1]]):
                game.place, game.cell = here
                game.bag = dict(EVERYTHING)
                game.used = list(opened)
                game.monsters = []
                game.blocks = []
                if not game.is_wall(cell):
                    game.step(step)
                    touched.add((here[0], cell))
                    touched.update((name, int(used)) for name, used in (key.split(':') for key in game.used[len(opened):]))
                    there = game.place, game.cell
                    if there not in ways:
                        ways[there] = set()
                        places.append(there)
                    ways[there].add(here)
        for name, place in PLACES.items():
            for char in [*place.things, 'c', 'f', *PICKUPS]:
                for cell in find_cells(name, char):
                    self.assertIn((name, cell), touched, char)

        # Is there a way back from everywhere?
        backs = {start}
        places = [start]
        while places:
            for here in ways[places.pop()] - backs:
                backs.add(here)
                places.append(here)
        self.assertSetEqual(set(ways) - backs, set())


    def test_story(self):
        # Good and bad players get to the end - and leaving the game on the way doesn't change anything
        endings = set()
        for seed, skill in enumerate((0, 0.5, 1)):
            simulation = Simulation(Adventure, [skill], seed, [0])
            simulation.run(100)
            save = json.loads(json.dumps(simulation.game.save()))
            other = create_game(Adventure, 1)
            other.load(save)
            self.assertDictEqual(other.save(), save)
            self.assertEqual(other.view(0)['ground'], simulation.game.view(0)['ground'])
            simulation.run()
            self.assertListEqual(simulation.game.winners, [0])
            endings.update(name for name in ENDINGS if simulation.game.count(name))
        self.assertIn('peace', endings)


    def test_story_mess(self):
        # The player made a mess of a puzzle, so they have to go away and come back
        simulation = Simulation(Adventure, [0.5], 0, [0])
        game = simulation.game
        game.talk = None
        game.bag.update(met=1, sword=1, lantern=1, mushroom=1)
        game.go('land/0/2', 17)
        game.blocks[0] += 1
        simulation.run(200)
        self.assertIn('land/0/2:39', game.used)

        # They fainted, and now there's a puzzle that they solved before in the way
        game.path = []
        game.talk = None
        game.bag.update(coat=1, canoe=1, gem=2, riddle=3, soup=1, pickaxe=1, silver=1, wool=1, feather=1)
        game.rest = ['land/0/0', 70]
        simulation.players[0].memory['quest'] = [quest[0] for quest in QUESTS].index('frost/1/0 Q')
        game.go(*game.rest)
        simulation.run()
        self.assertListEqual(game.winners, [0])


    def test_story_broke(self):
        # The player spent their coins, so they need more to buy the lantern - a rest brings the monsters back
        simulation = Simulation(Adventure, [0.5], 0, [0])
        game = simulation.game
        game.talk = None
        game.bag.update(met=1, sword=1)
        game.beaten = ['land/2/2:33', 'land/2/2:92']
        simulation.run(100)
        self.assertTrue(game.has('lantern'))


class TestAdventure(GameTestCase):

    def create(self, place='land/2/2', cell=54, **bag):
        """Create a game with the player somewhere quiet"""
        game = create_game(Adventure, 1)
        game.talk = None
        game.bag.update(bag)
        game.go(place, cell)
        game.monsters = []
        return game


    def add_monster(self, game, name, cell, **monster):
        game.monsters.append({'home': cell, 'name': name, 'cell': cell, 'last': cell, 'hp': MONSTERS[name].hp, 'aim': 0, 'strike': [],
                              'dizzy': 0, **monster})
        return game.monsters[-1]


    def talk(self, game, *choices):
        """Make the choices, and then hear the rest"""
        for choice in choices:
            game.play(0, {'choice': choice})
        while game.talk is not None:
            game.play(0, {'choice': 0})


    def test_start(self):
        game = create_game(Adventure, 1)
        self.assertEqual(game.view(0)['talk']['name'], 'The Sun Thief')
        self.assertFalse(game.view(0)['talk']['last'])
        self.assertEqual(game.status(0), 'Hearthwick')
        self.assertListEqual(game.waiting(), [0])
        self.assertEqual(game.events[-1]['voice'], 'michael')

        # The player has to listen
        self.assert_invalid(game, 0, {'step': UP})
        self.assert_invalid(game, 0, {'choice': 1})
        game.play(0, {'choice': 0})
        self.assertTrue(game.view(0)['talk']['last'])
        game.play(0, {'choice': 0})
        self.assertNotIn('talk', game.view(0))
        self.assertEqual(game.events[-1]['say'], '')
        self.assert_invalid(game, 0, {'choice': 0})
        self.assert_invalid(game, 0, {'step': 4})
        self.assert_invalid(game, 0, {})


    def test_step(self):
        game = self.create()
        game.play(0, {'step': RIGHT})
        self.assertEqual(game.cell, 55)
        view = game.view(0)
        self.assertListEqual(view['step'], [1, 0])
        self.assertIsNone(view['bump'])
        self.assertTrue(view['calm'])

        # There's something in the way
        game.cell = 1 + COLUMNS
        self.assert_invalid(game, 0, {'step': UP})


    def test_walk(self):
        # The player walks around what's in the way, a step at a time
        game = self.create('land/1/2', 65)
        game.play(0, {'to': 87})
        self.assertEqual(game.cell, 64)
        game.advance(STEP_SECONDS)
        self.assertEqual(game.cell, 63)
        self.assertIsNone(game.deadline)
        game.advance(9)
        self.assertEqual(game.cell, 87)
        self.assertIsNone(game.alarm)

        # Someone else is where they're going, so they talk
        game.play(0, {'to': 81})
        game.advance(20)
        self.assertEqual(game.view(0)['talk']['name'], 'Grandma')
        self.assertEqual(game.cell, 81 - COLUMNS)
        self.assertTupleEqual(game.view(0)['bump'], (0, 1))
        self.talk(game)

        # Go as close as possible to a tree, and then bump into it
        game.play(0, {'to': 0})
        game.advance(30)
        self.assertEqual(game.cell, 2 + COLUMNS)
        game.cell = 1 + 2 * COLUMNS
        self.assert_invalid(game, 0, {'to': 2 * COLUMNS})
        game.cell = 10 + 2 * COLUMNS
        self.assert_invalid(game, 0, {'to': 11 + 2 * COLUMNS})
        self.assert_invalid(game, 0, {'to': 10})

        # The edge of the place isn't the end of the walk
        game.play(0, {'to': 5})
        game.advance(40)
        self.assertTupleEqual((game.place, game.cell), ('land/1/1', 5 + 8 * COLUMNS))


    def test_walk_stop(self):
        # A new walk replaces the last one, and going back to the campfire ends it
        game = self.create('land/1/2', 65)
        game.play(0, {'to': 70})
        game.play(0, {'to': 62})
        game.advance(9)
        self.assertEqual(game.cell, 62)
        game.play(0, {'to': 69})
        game.play(0, {'home': True})
        self.assertIsNone(game.alarm)
        self.assertEqual(game.cell, 65)

        # Don't walk into a monster
        game = self.create()
        self.add_monster(game, 'dragon', 58)
        game.play(0, {'to': 58})
        game.advance(9)
        self.assertEqual(game.cell, 55)
        self.assertFalse(game.view(0)['calm'])


    def test_wait(self):
        game = self.create()
        self.add_monster(game, 'bat', 57)
        game.play(0, {'to': 54})
        self.assertEqual(game.cell, 54)
        self.assertEqual(game.monsters[0]['cell'], 56)
        self.assertListEqual(game.view(0)['monsters'][0]['step'], [-1, 0])


    def test_places(self):
        # It's too cold
        game = self.create('land/1/1', 5)
        game.play(0, {'step': UP})
        self.assertEqual(game.place, 'land/1/1')
        self.assertIn('cold', game.view(0)['note'])
        game.give('coat')
        game.play(0, {'step': UP})
        self.assertTupleEqual((game.place, game.cell), ('land/1/0', 5 + 8 * COLUMNS))
        self.assertListEqual(game.view(0)['map'], [
            [1, 2, 'village', False], [1, 1, 'forest', False], [1, 0, 'snow', True]
        ])
        self.assertIsNone(game.view(0)['bump'])


    def test_door(self):
        game = self.create('land/3/1', 4 + 3 * COLUMNS)
        game.play(0, {'step': UP})
        self.assertIn('lantern', game.note)
        game.give('lantern')
        game.play(0, {'step': UP})
        self.assertTupleEqual((game.place, game.cell), ('mine/0/1', 6 + 6 * COLUMNS))

        # The mine is dark
        view = game.view(0)
        self.assertEqual(view['ground'][0], '?')
        self.assertEqual(view['ground'][game.cell], '.')
        self.assertListEqual([thing[1] for thing in view['things']], ['🪧', '🚪'])
        game.play(0, {'step': LEFT})
        game.play(0, {'step': DOWN})
        self.assertEqual(game.place, 'land/3/1')
        game.go('mine/1/1', 4 * COLUMNS)
        self.assertEqual(len(game.monsters), 3)
        self.assertEqual(len(game.view(0)['monsters']), 1)


    def test_people(self):
        # The elder and grandma
        game = self.create('land/1/2', 3 + 3 * COLUMNS)
        self.assertEqual(game.view(0)['goal'], 'Talk to Elder Oak')
        game.play(0, {'step': LEFT})
        self.assertEqual(game.count('coin'), 4)
        self.talk(game)
        self.assertIn('Grandma', game.view(0)['goal'])

        # The raccoon wants eight coins for the lantern
        game.cell = 9 + 4 * COLUMNS
        game.play(0, {'step': UP})
        self.assertEqual(len(game.view(0)['talk']['choices']), 4)
        self.assert_invalid(game, 0, {'choice': 4})
        self.talk(game, 0)
        self.assertEqual(game.count('lantern'), 0)
        game.give('coin*45')
        game.play(0, {'step': UP})
        self.talk(game, 0)
        self.assertDictEqual(game.bag, {'met': 1, 'coin': 41, 'lantern': 1})

        # They can only buy one heart
        game.hp = 2
        game.play(0, {'step': UP})
        self.talk(game, 1)
        self.assertTupleEqual((game.hp, game.max_hp, game.count('coin')), (START_HEARTS + 1, START_HEARTS + 1, 1))
        game.play(0, {'step': UP})
        self.assertListEqual(game.view(0)['talk']['choices'], ['🧪 Potion - 5 coins', 'Just looking'])
        game.play(0, {'choice': 1})
        self.assertIsNone(game.talk)


    def test_potion(self):
        game = self.create()
        self.assert_invalid(game, 0, {'potion': True})
        game.give('potion*2')
        self.assert_invalid(game, 0, {'potion': True})
        game.hp = 1
        game.play(0, {'potion': True})
        self.assertEqual(game.hp, 1 + POTION_HEARTS)
        game.play(0, {'potion': True})
        self.assertTupleEqual((game.hp, game.view(0)['potions']), (START_HEARTS, 0))


    def test_find(self):
        # Chests, stars, and hearts
        game = self.create('land/3/2', 9 + 6 * COLUMNS)
        game.play(0, {'step': DOWN})
        self.assertEqual(game.note, "🪙 Coin × 6 - Raccoons like them.")
        self.assertEqual(game.cell, 9 + 6 * COLUMNS)
        self.assertNotIn('🎁', [thing[1] for thing in game.view(0)['things']])
        game.play(0, {'step': DOWN})
        self.assertTupleEqual((game.count('coin'), game.cell), (6, 9 + 7 * COLUMNS))

        game.go('land/3/0', 2 + COLUMNS)
        game.play(0, {'to': 1 + COLUMNS})
        self.assertEqual(game.count('star'), 1)
        self.assertListEqual(game.view(0)['bag'], [['⭐', 'Fallen star', 1, 'There are ten of them. No one knows why.']])
        game.cell = 8 + COLUMNS
        game.play(0, {'step': RIGHT})
        self.assertTupleEqual((game.note, game.max_hp), ('💗 One more heart!', START_HEARTS + 1))
        self.assertEqual(game.describe(game.save()), "The Stargazer's Cliff - 0 of 3 gems, 1 of 10 stars")


    def test_obstacles(self):
        # A rock
        game = self.create('land/2/2', 4 + 5 * COLUMNS)
        game.play(0, {'step': DOWN})
        self.assertIn('pointy', game.note)
        game.give('pickaxe')
        game.play(0, {'step': DOWN})
        self.assertEqual(game.cell, 4 + 5 * COLUMNS)
        game.play(0, {'step': DOWN})
        self.assertEqual(game.cell, 4 + 6 * COLUMNS)

        # A locked door takes the key
        game = self.create('mine/0/0', 4 + 3 * COLUMNS)
        game.play(0, {'step': LEFT})
        self.assertEqual(game.note, "It's locked.")
        game.give('key')
        game.play(0, {'step': LEFT})
        game.play(0, {'step': LEFT})
        self.assertTupleEqual((game.cell, game.count('key')), (3 + 3 * COLUMNS, 0))

        # Water
        game = self.create('land/1/3', 7 + 2 * COLUMNS)
        game.play(0, {'step': RIGHT})
        self.assertIn('boat', game.note)
        game.play(0, {'to': 9 + 2 * COLUMNS})
        game.advance(5)
        self.assertEqual(game.cell, 9 + COLUMNS)
        self.assertIn('boat', game.note)
        game.give('canoe')
        game.play(0, {'to': 9 + 2 * COLUMNS})
        self.assertEqual(game.cell, 9 + 2 * COLUMNS)
        self.assertTrue(game.view(0)['boat'])


    def test_blocks(self):
        game = self.create('land/0/2', 1 + 6 * COLUMNS)
        self.assertEqual(game.view(0)['ground'][2 + 6 * COLUMNS], 'b')
        game.play(0, {'step': RIGHT})
        self.assertTupleEqual((game.cell, sorted(game.blocks)), (2 + 6 * COLUMNS, [9 + 4 * COLUMNS, 3 + 6 * COLUMNS]))
        game.play(0, {'step': RIGHT})

        # It's too tricky to push a block by tapping on it from far away
        game.play(0, {'to': 9 + 4 * COLUMNS})
        game.advance(20)
        self.assertEqual(distance_to(game, 9 + 4 * COLUMNS), 1)
        self.assertIn(9 + 4 * COLUMNS, game.blocks)

        # They can't be pushed to the edge, or into a wall
        game.cell = 8 + 4 * COLUMNS
        game.play(0, {'to': 9 + 4 * COLUMNS})
        self.assertIn(10 + 4 * COLUMNS, game.blocks)
        game.play(0, {'step': RIGHT})
        self.assertEqual(game.note, "It's stuck.")
        game.blocks = [1 + 4 * COLUMNS, 4 + 6 * COLUMNS]
        game.cell = 1 + 3 * COLUMNS
        game.play(0, {'step': DOWN})
        self.assertIn(1 + 5 * COLUMNS, game.blocks)

        # Leaving resets the puzzle, until it's solved
        game.go('land/0/2', 5)
        self.assertListEqual(game.blocks, [9 + 4 * COLUMNS, 2 + 6 * COLUMNS])
        self.assertEqual(game.view(0)['ground'][4 + 3 * COLUMNS], 'g')
        game.blocks = [4 + 6 * COLUMNS, 8 + 6 * COLUMNS]
        game.cell = 9 + 6 * COLUMNS
        game.play(0, {'step': LEFT})
        self.assertIn('the way is open', game.note)
        self.assertEqual(game.view(0)['ground'][4 + 3 * COLUMNS], '.')
        game.go('land/0/2', 5)
        self.assertListEqual(game.blocks, [4 + 6 * COLUMNS, 7 + 6 * COLUMNS])
        self.assertEqual(game.view(0)['ground'][4 + 6 * COLUMNS], 'b')


    def test_ice(self):
        # The player slides until something stops them - and gets what's on the way
        game = self.create('land/1/0', 2 + 4 * COLUMNS, coat=1)
        game.cell = 1 + 3 * COLUMNS
        game.play(0, {'step': RIGHT})
        self.assertEqual(game.cell, 5 + 3 * COLUMNS)
        self.assertListEqual(game.view(0)['step'], [4, 0])
        game.play(0, {'step': LEFT})
        self.assertEqual(game.cell, 1 + 3 * COLUMNS)
        game.cell = 6 + 6 * COLUMNS
        game.play(0, {'to': 6 + 5 * COLUMNS})
        self.assertTupleEqual((game.cell, game.count('star')), (6 + 4 * COLUMNS, 1))

        # Tapping on the ice from far away isn't a walk across it
        game.cell = 1 + 6 * COLUMNS
        game.play(0, {'to': 4 + 3 * COLUMNS})
        game.advance(20)
        self.assertEqual(game.at(game.cell), '.')

        # A monster stops them, too
        game = self.create('land/1/0', 1 + 3 * COLUMNS, coat=1)
        self.add_monster(game, 'dragon', 4 + 3 * COLUMNS)
        game.play(0, {'step': RIGHT})
        self.assertEqual(game.cell, 3 + 3 * COLUMNS)


    def test_statues(self):
        game = self.create('temple/0/1', 2 + 2 * COLUMNS)
        moon, tide, turtle = find_cells('temple/0/1', '2')[0], find_cells('temple/0/1', '3')[0], find_cells('temple/0/1', '1')[0]

        def touch(statue):
            game.cell = statue + (1 if statue % COLUMNS == 1 else -1)
            game.play(0, {'to': statue})

        touch(turtle)
        self.assertListEqual(game.touched, [])
        self.assertIn('wrong order', game.note)
        touch(moon)
        self.assertEqual(game.note, 'It starts to hum.')
        touch(tide)
        self.assertListEqual(game.touched, [1, 2])
        touch(moon)
        self.assertListEqual(game.touched, [1])
        touch(tide)
        touch(turtle)
        self.assertIn('the way is open', game.note)
        self.assertNotIn('g', game.view(0)['ground'])


    def test_sheep(self):
        game = self.create('land/1/1', 9 + 7 * COLUMNS)
        game.cell = 10 + 6 * COLUMNS
        self.assertIn([10 + 7 * COLUMNS, '🐑'], game.view(0)['things'])
        game.play(0, {'step': DOWN})
        self.talk(game)
        self.assertEqual(game.count('sheep'), 1)
        self.assertNotIn('🐑', [thing[1] for thing in game.view(0)['things']])


    def test_fire(self):
        game = self.create('land/1/2', 5 + 6 * COLUMNS)
        game.hp = 1
        game.beaten = ['land/2/2:33']
        game.play(0, {'step': LEFT})
        self.assertEqual(game.hp, START_HEARTS)
        self.assertListEqual(game.beaten, [])
        game.go('land/2/2', 54)
        self.assertEqual(len(game.monsters), 2)
        game.play(0, {'home': True})
        self.assertTupleEqual((game.place, game.cell), ('land/1/2', 5 + 6 * COLUMNS))


    def test_hit(self):
        game = self.create()
        monster = self.add_monster(game, 'crab', 55, dizzy=9)
        game.play(0, {'step': RIGHT})
        self.assertIn('sword', game.note)
        self.assertEqual(monster['hp'], 2)
        game.give('sword')
        game.play(0, {'step': RIGHT})
        self.assertEqual(monster['hp'], 1)
        self.assertTrue(game.view(0)['monsters'][0]['hurt'])
        self.assertEqual(game.view(0)['monsters'][0]['mood'], 'dizzy')
        game.play(0, {'step': RIGHT})
        self.assertListEqual(game.monsters, [])
        self.assertListEqual(game.beaten, ['land/2/2:55'])
        self.assertEqual(game.count('coin'), 3)

        # The silver sword hits twice as hard
        game.give('silver')
        self.add_monster(game, 'crab', 55)
        game.play(0, {'step': RIGHT})
        self.assertListEqual(game.monsters, [])


    def test_bite(self):
        # The monster gets closer, gets ready to bite, and bites
        game = self.create()
        monster = self.add_monster(game, 'wolf', 57)
        game.play(0, {'to': 54})
        game.play(0, {'to': 54})
        self.assertEqual(monster['cell'], 55)
        game.play(0, {'to': 54})
        self.assertListEqual(game.view(0)['danger'], [54])
        self.assertEqual(game.view(0)['monsters'][0]['mood'], 'angry')
        game.play(0, {'to': 54})
        view = game.view(0)
        self.assertTupleEqual((game.hp, view['danger'], view['struck'], view['hurt']), (START_HEARTS - 1, [], [54], True))

        # It's dizzy for a moment - longer if it missed
        self.assertEqual(monster['dizzy'], 1)
        game.play(0, {'to': 54})
        self.assertFalse(game.view(0)['hurt'])
        game.play(0, {'to': 54})
        game.play(0, {'step': LEFT})
        self.assertTupleEqual((game.hp, monster['dizzy']), (START_HEARTS - 1, 2))


    def test_line(self):
        # A toad hits the first thing in the way, in each direction
        for cell, strike in ((54 - 2 * COLUMNS, 5), (56, 8), (54 + 2 * COLUMNS, 6), (52, 7)):
            game = self.create()
            monster = self.add_monster(game, 'toad', cell)
            game.play(0, {'to': 54})
            self.assertEqual(len(monster['strike']), strike, cell)
            self.assertIn(54, monster['strike'])

        # It has to be in line
        game = self.create()
        monster = self.add_monster(game, 'toad', 56 + COLUMNS)
        game.play(0, {'to': 54})
        self.assertListEqual(monster['strike'], [])
        self.assertNotEqual(monster['cell'], 56 + COLUMNS)

        # A rock is in the way
        game = self.create('land/2/2', 4 + 5 * COLUMNS)
        monster = self.add_monster(game, 'toad', 4 + 7 * COLUMNS)
        game.play(0, {'to': 4 + 5 * COLUMNS})
        self.assertListEqual(monster['strike'], [])


    def test_charge(self):
        # A boar runs until it hits something, and doesn't leave
        for step, cell in ((None, 55), (UP, 1 + 4 * COLUMNS)):
            game = self.create()
            monster = self.add_monster(game, 'boar', 57)
            game.play(0, {'to': 54})
            self.assertEqual(len(monster['strike']), 9)
            game.play(0, {'to': 54} if step is None else {'step': step})
            self.assertEqual(monster['cell'], cell)


    def test_burst(self):
        game = self.create()
        monster = self.add_monster(game, 'ghost', 55 + COLUMNS, aim=1)
        game.play(0, {'to': 54})
        self.assertEqual(len(monster['strike']), 8)
        monster['aim'] = 0
        monster['strike'] = []
        game.play(0, {'to': 54})
        self.assertListEqual(monster['strike'], [])


    def test_wander(self):
        # A monster that doesn't see the player may take a step. The dragon doesn't.
        game = self.create()
        crab = self.add_monster(game, 'crab', 2 + 2 * COLUMNS - 1)
        cells = set()
        for _ in range(20):
            game.play(0, {'to': 54})
            cells.add(crab['cell'])
        self.assertGreater(len(cells), 1)
        dragon = self.add_monster(game, 'dragon', 1 + 7 * COLUMNS)
        game.cell = 10 + COLUMNS
        game.play(0, {'to': game.cell})
        self.assertEqual(dragon['cell'], 1 + 7 * COLUMNS)


    def test_faint(self):
        game = self.create(coin=10)
        self.add_monster(game, 'dragon', 56, strike=[54], aim=1)
        self.add_monster(game, 'dragon', 58, strike=[54], aim=1)
        game.hp = 3
        game.play(0, {'to': 54})
        self.assertTupleEqual((game.place, game.cell, game.hp, game.count('coin')), ('land/1/2', 65, START_HEARTS, 8))
        self.assertEqual(game.view(0)['talk']['name'], 'Your campfire')
        self.assertListEqual(game.view(0)['struck'], [])


    def test_boss(self):
        # The way is open once the boss is beaten, and it doesn't come back
        game = self.create('mine/1/0', 6 + 5 * COLUMNS, sword=1, lantern=1)
        game.go('mine/1/0', 6 + 5 * COLUMNS)
        self.assertEqual(game.view(0)['monsters'][0]['boss'], 'The Spider Queen')
        self.assertIn('g', game.view(0)['ground'])
        game.monsters[0]['hp'] = 1
        game.monsters[0]['dizzy'] = 1
        game.monsters[0]['cell'] = 7 + 5 * COLUMNS
        game.play(0, {'step': RIGHT})
        self.assertIn('the way is open', game.note)
        self.assertNotIn('g', game.view(0)['ground'])
        self.assertEqual(game.count('coin'), 10)
        game.beaten = []
        game.go('mine/1/0', 6 + 5 * COLUMNS)
        self.assertListEqual(game.monsters, [])


    def test_dragon(self):
        # Fight the dragon, run away, and come back
        game = self.create('peak/0/0', 6 + 2 * COLUMNS, sword=1)
        self.assertIn([6 + COLUMNS, '🐉'], game.view(0)['things'])
        game.play(0, {'step': UP})
        self.talk(game, 0)
        self.assertNotIn([6 + COLUMNS, '🐉'], game.view(0)['things'])
        self.assertEqual(game.view(0)['monsters'][0]['boss'], 'Ember')
        game.play(0, {'home': True})
        game.go('peak/0/0', 6 + 2 * COLUMNS)
        self.assertListEqual(game.monsters, [])

        # She breathes fire on two columns
        game.play(0, {'step': UP})
        self.talk(game, 0)
        game.cell = 6 + 4 * COLUMNS
        game.play(0, {'to': game.cell})
        columns = {cell % COLUMNS for cell in game.view(0)['danger']}
        self.assertEqual(len(columns), 2)
        self.assertIn(6, columns)

        # The player wins, and wonders
        game.monsters[0].update(hp=1, strike=[])
        game.cell = 6 + 2 * COLUMNS
        game.play(0, {'step': UP})
        self.assertIn('Enough!', game.view(0)['talk']['text'])
        self.assertEqual(game.view(0)['goal'], 'Go home, and tell everyone')
        self.talk(game)
        self.assertListEqual(game.winners, [0])
        self.assertIn('keeping warm', game.summary)
        self.assertIn('0 of 10', game.summary)


    def test_peace(self):
        game = self.create('peak/0/0', 6 + 2 * COLUMNS, scarf=1)
        game.play(0, {'step': UP})
        self.talk(game, 0)
        self.assertListEqual(game.winners, [0])
        self.assertIn('very small dragon', game.summary)


# Get the number of steps from the player to a cell
def distance_to(game, cell):
    return abs(game.cell % COLUMNS - cell % COLUMNS) + abs(game.cell // COLUMNS - cell // COLUMNS)
