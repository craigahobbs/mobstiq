# Licensed under the MIT License
# https://github.com/craigahobbs/mobstiq/blob/main/LICENSE

"""
The world of The Sun Thief - its places, people, and monsters

What a player has, and what they've done, is a map of name to count - their bag. The names that aren't in ITEMS are secret. What
something needs is a string of names - "coin*8 !lantern" is eight coins and no lantern. What something gives is, too - "-coin*8
lantern" takes eight coins and gives a lantern. "heart" is one more heart, and "heal" is all of them.
"""

from collections import namedtuple


# The size of a place, in cells
COLUMNS = 12
ROWS = 9


# The items - each is an emoji, a title, and what it's for
ITEMS = {
    'sword': ('🗡️', "Grandpa's sword", 'Walk into a monster to hit it.'),
    'silver': ('⚔️', 'Silver sword', 'It hits twice as hard.'),
    'lantern': ('🏮', 'Lantern', 'It lights up the dark.'),
    'pickaxe': ('⛏️', 'Pickaxe', 'Walk into a rock to break it.'),
    'canoe': ('🛶', 'Canoe', 'It takes you across the water.'),
    'coat': ('🧥', 'Woolly coat', 'It keeps you warm in the snow.'),
    'gem': ('💎', 'Sunset gem', 'Three of them open the Dragon Gate.'),
    'scarf': ('🧣', 'Ever-warm scarf', 'It never gets cold. Who could need it?'),
    'feather': ('🪶', 'Phoenix feather', "It's warm. Grandma would love this."),
    'wool': ('🧶', 'Ball of wool', "It's from very well-counted sheep."),
    'ring': ('💍', 'Wedding ring', 'Someone must be missing it.'),
    'key': ('🗝️', 'Rusty key', 'It opens a locked door.'),
    'mushroom': ('🍄', 'Red mushroom', "Don't eat it."),
    'sheep': ('🐑', 'Sheep sent home', 'Shep has lost three of them.'),
    'potion': ('🧪', 'Potion', 'It gives back three hearts.'),
    'star': ('⭐', 'Fallen star', 'There are ten of them. No one knows why.'),
    'coin': ('🪙', 'Coin', 'Raccoons like them.')
}


# What the player should do next - the first goal whose needs are met
GOALS = (
    ('peace', 'Go home, and tell everyone'),
    ('victory', 'Go home, and tell everyone'),
    ('!met', 'Talk to Elder Oak'),
    ('!sword', 'See Grandma, by the east road'),
    ('!lantern', 'Buy a lantern from the raccoon'),
    ('!pickaxe', 'Explore the Old Mine, in the northeast'),
    ('gem*3', 'Open the Dragon Gate, and get the sun back'),
    ('gem*2', 'Find the last sunset gem'),
    ('gem', 'Find two more sunset gems'),
    ('', 'Find the three sunset gems')
)


# The endings, by the name of what's in the bag
ENDINGS = {
    'peace': 'The sun came up, and so did a very small dragon.',
    'victory': 'The sun is back! But what was Ember keeping warm?'
}


# A monster - "aims" are the ways that it attacks, one after the other:
#
# - bite - the player's cell, if it's beside the monster
# - line - from the monster to the first thing in the way, if the player is in line
# - charge - a line that the monster runs down
# - burst - all around the monster, if the player is
# - breath - the player's column, and one beside it
#
# "sight" is how far away it sees the player. A monster that sees nothing wanders. A boss never comes back, and "gives" is what it
# leaves behind.
Monster = namedtuple('Monster', ('emoji', 'name', 'hp', 'damage', 'sight', 'aims', 'gives', 'is_boss'), defaults=(False,))
MONSTERS = {
    'bat': Monster('🦇', 'Bat', 1, 1, 4, ('bite',), 'coin*2'),
    'crab': Monster('🦀', 'Crab', 2, 1, 3, ('bite',), 'coin*3'),
    'spider': Monster('🕷️', 'Spider', 2, 1, 4, ('bite',), 'coin*3'),
    'snake': Monster('🐍', 'Snake', 2, 1, 4, ('line', 'bite'), 'coin*3'),
    'toad': Monster('🐸', 'Toad', 2, 1, 4, ('line',), 'coin*3'),
    'wolf': Monster('🐺', 'Wolf', 2, 1, 6, ('bite',), 'coin*4'),
    'boar': Monster('🐗', 'Boar', 3, 1, 6, ('charge',), 'coin*4'),
    'ghost': Monster('👻', 'Ghost', 4, 2, 5, ('bite', 'burst'), 'coin*5'),
    'bear': Monster('🐻‍❄️', 'Snow bear', 5, 2, 5, ('bite', 'burst'), 'coin*6'),
    'lizard': Monster('🦎', 'Fire lizard', 6, 2, 6, ('line',), 'coin*6'),
    'queen': Monster('🕷️', 'The Spider Queen', 12, 1, 12, ('bite', 'burst'), 'coin*10', True),
    'squid': Monster('🦑', 'The Squid', 16, 2, 12, ('line', 'burst'), 'coin*15', True),
    'mammoth': Monster('🦣', 'Old Tusk', 20, 2, 12, ('charge', 'burst'), 'coin*15', True),
    'dragon': Monster('🐉', 'Ember', 24, 3, 0, ('breath', 'burst', 'breath'), 'victory', True)
}


# Someone, or something, to talk to - "voice" is what they sound like on the main screen. They say the first of their lines whose
# needs are met. A line is a tuple of its needs, what it gives, what's said - "|" is a pause - and the choices, if any. A choice is a
# tuple of its text, what it needs to be there, what it costs, what it gives, and what's said then.
Person = namedtuple('Person', ('emoji', 'name', 'voice', 'lines'))


def sign(text):
    """Create a sign"""
    return Person('🪧', 'A sign', 'michael', (('', '', text),))


PEOPLE = {
    'story': Person('📖', 'The Sun Thief', 'michael', (
        ('', '', "The sun didn't come up this morning. In the village of Hearthwick, everyone noticed.|"
         'Everyone looked at each other. And then, everyone looked at you.'),
    )),
    'elder': Person('👴', 'Elder Oak', 'robert', (
        ('!met', 'met coin*4', 'There you are! Ember the dragon flew off with the Sun Stone in the night. She lives on the mountain, '
         'behind the Dragon Gate.|'
         'Three sunset gems open the gate. One is in the Old Mine, one is in the temple on the lake, and one is in a cave on the '
         'Frozen Peak.|'
         'Here are a few coins. And see your grandma before you go. I would never dare not to.'),
        ('!sword', '', "Your grandma is by the east road. Don't keep her waiting. I never do."),
        ('!lantern', '', "Start with the Old Mine. It's dark in there, so you'll need a lantern. The raccoon sells them. "
         'If you need more coins, monsters are full of them.'),
        ('!pickaxe', '', 'The Old Mine is northeast of here. Go east to the ruins, and then north.'),
        ('gem*3', '', 'Three gems! The Dragon Gate is north of the mountain pass. Take a potion with you. Take two.'),
        ('!canoe', '', "The temple is on an island in the lake, to the south. Old Finn has a canoe, if he's in the mood."),
        ('!coat', '', "The Frozen Peak is north of the road, and you'd freeze without a coat. Ask Shep, in the meadow. He's good with "
         'wool, and bad with sheep.'),
        ('', '', 'The temple is on the lake, and the cave is on the Frozen Peak. You have all that you need. '
         'And all that your grandma packed.')
    )),
    'grandma': Person('👵', 'Grandma', 'helen', (
        ('!sword', 'sword', "Off to see a dragon, are you? Take your grandpa's sword.|"
         "When a monster is about to hit you, you'll see red. Don't stand in the red! Step aside, and then whack it while it's dizzy.|"
         "And rest by the fires. That's what they're for."),
        ('wool feather', '-wool -feather scarf', "A phoenix feather, and Shep's best wool? Sit down. This will only take a minute.|"
         'There! One ever-warm scarf. It never, ever gets cold. Now, who could need a thing like that?'),
        ('scarf', 'heal', 'Have you found someone who needs that scarf? You will. Have a sandwich.'),
        ('feather', 'heal', "Is that a phoenix feather? Bring me some good wool, and I'll knit you something special. "
         'Have a sandwich.'),
        ('wool', 'heal', "Lovely wool! If I had something truly warm to knit into it, I'd make a scarf that never gets cold. "
         'Have a sandwich.'),
        ('', 'heal', "You look thin. Have a sandwich.")
    )),
    'raccoon': Person('🦝', 'Bandit', 'david', (
        ('', '', "Welcome, welcome! It's all for sale, and almost none of it is stolen.", (
            ('🏮 Lantern - 8 coins', '!lantern', 'coin*8', '-coin*8 lantern', "A fine lantern. It's never been dropped. Today."),
            ('🧪 Potion - 5 coins', '', 'coin*5', '-coin*5 potion', "It's red, it's fizzy, and it's mostly cherries."),
            ('💗 Heart - 40 coins', '!bought', 'coin*40', '-coin*40 heart bought', "One more heart! Please don't ask."),
            ('Just looking', '', '', '', '')
        )),
    )),
    'shep': Person('🧑‍🌾', 'Shep', 'thomas', (
        ('coat', '', "The sheep are counting each other now. It puts me right to sleep."),
        ('sheep*3', 'coat wool', "That's all three! I think. Take this coat - it's the warmest one that I've made. And here's some wool."),
        ('sheep', '', "You found one! Keep looking. I'd help, but someone has to stand here."),
        ('', '', "I've lost my sheep! All three of them! One went up the north road, one went into the mountains, and one likes the "
         "pine woods.|Send them home, and I'll make you a coat that's fit for the Frozen Peak.")
    )),
    'finn': Person('🐻', 'Old Finn', 'james', (
        ('canoe', '', "The temple is on the island, just east of here. Mind the squid. No one ever minds the squid."),
        ('ring', '-ring canoe', "My ring! Forty years of marriage, and I thought I'd have to tell her.|"
         "Take my canoe. I'm going home, and I'm never fishing again. Until tomorrow."),
        ('', '', "I dropped my wedding ring at Shipwreck Beach. If my wife finds out, I'll be the next thing that sinks.|"
         "The beach is southeast, past the ruins. Find my ring, and my canoe is yours.")
    )),
    'witch': Person('🧙‍♀️', 'Madame Morel', 'grace', (
        ('soup', '', "People say that dragons love gold. Nonsense! What would you do with gold, if you were cold?"),
        ('mushroom*4', '-mushroom*4 heart potion*2 soup', "Four perfect mushrooms! Here's a bowl of soup for you.|"
         "It's very good for the heart. And have two potions, for the road."),
        ('', '', "I need four red mushrooms, from the woods and the swamp. I'll make it worth your while.|"
         "And no, I don't eat children. Who keeps saying that?")
    )),
    'stone': Person('🗿', 'The Old Stone', 'male', (
        ('riddle*3', '', 'You answered everything. Now let an old stone rest.'),
        ('riddle*2', '', "Last one. I'm tall when I'm young, and short when I'm old. What am I?", (
            ('A candle', '', '', 'riddle heart', 'Yes! You have a good head. Have another heart to go with it.'),
            ('Elder Oak', '', '', '', "Ha! But no. Think about it, and come back."),
            ('A mountain', '', '', '', "In a million years, maybe. Think about it, and come back.")
        )),
        ('riddle', '', 'Not bad. The more of them you take, the more you leave behind. What are they?', (
            ('Coins', '', '', '', "You must be a friend of that raccoon. Think about it, and come back."),
            ('Footsteps', '', '', 'riddle', "Correct! You left a lot of them on my lawn. Ask me for another."),
            ('Sandwiches', '', '', '', "Your grandma would be upset. Think about it, and come back.")
        )),
        ('', '', "I'm a very old stone, and I'm very bored. Answer three riddles, and I'll give you something.|"
         'What has a bed, but never sleeps, and a mouth, but never eats?', (
             ('A dragon', '', '', '', "Have you ever met a dragon? They eat. Think about it, and come back."),
             ('A baby', '', '', '', "You've got it the wrong way around. Think about it, and come back."),
             ('A river', '', '', 'riddle', "Correct! That was the easy one. Ask me for another.")
         ))
    )),
    'gus': Person('👷', 'Gus', 'michael', (
        ('pickaxe', '', "You found my pickaxe! Keep it. I'm a florist now."),
        ('lantern', '', "You have a lantern? Then go on in. I left my pickaxe in there, behind a locked door, when I met the spider."),
        ('', '', "I'd stay out of the mine without a lantern. Come to think of it, I'd stay out of the mine with one.")
    )),
    'owl': Person('🦉', 'Professor Hoot', 'amy', (
        ('', '', "Hoo! A visitor! I watch the dragon with my telescope, you know. She doesn't even look at the Sun Stone.|"
         "She keeps it next to something small and round, and she never leaves it.|"
         "A dragon's egg must be kept very, very warm. And it's been such a cold year."),
    )),
    'penguin': Person('🐧', 'Pip', 'kate', (
        ('', '', "Ice is easy! You go, and you go, until something stops you. If you get stuck, go back to your campfire."),
    )),
    'egg': Person('🥚', 'An egg', 'female', (
        ('', '', "It's warm on the side by the Sun Stone. It's shivering on the other."),
    )),
    'ember': Person('🐉', 'Ember', 'female', (
        ('scarf', '', "Go home, little one. I need the Sun Stone, and I... What is that? I can feel it from here. It's so warm.", (
            ('🧣 Give her the scarf', '', '', '-scarf peace', "For my egg? It's been so cold this year. I didn't know what else to do.|"
             "She tucks the scarf around the egg. It shivers. It cracks. And a very small dragon sneezes a very small flame.|"
             "Take your sun home, little one. And come back for dinner. You won't be dinner."),
            ('⚔️ Fight her', '', '', 'fight', 'Then come and take it!')
        )),
        ('', '', "Go home, little one. I can't give you the Sun Stone. I can't!", (
            ('⚔️ Fight her', '', '', 'fight', 'Then come and take it!'),
            ('Why not?', '', '', '', "Because it's warm! That's all. That's everything. What else in the world is so warm?"),
            ('Leave her alone', '', '', '', '')
        ))
    )),
    'loser': Person('🐉', 'Ember', 'female', (
        ('', '', "Enough! Take it. Take your sun.|She curls up around something small. You carry the Sun Stone all the way home, and "
         'you wonder what it was.'),
    )),
    'faint': Person('🔥', 'Your campfire', 'helen', (
        ('', '', "Everything goes dark.|You wake up by the fire. Someone tucked you in. Your coins feel a little lighter, and somewhere, "
         'a raccoon is whistling.'),
    )),
    'sheep': Person('🐑', 'A sheep', 'female', (('', '', 'Baa? Baa!|The sheep trots off home. It looks a little sorry.'),)),
    'villageSign': sign('Hearthwick. Mountains to the north, meadow to the east, lake to the south, woods to the west. '
                        'The sun is usually up.'),
    'mineSign': sign('The storeroom is locked. The key is in the bat cavern. The bats are also in the bat cavern.'),
    'templeSign': sign('First the moon rises. Then the tide comes in. And then the turtle swims home.'),
    'shrineSign': sign('A stone for each hollow, and the way is open. If you make a mess of it, go away and come back.'),
    'gateSign': sign('Three sunsets open the way. No peddlers.')
}


# A place - the cells of its map are:
#
# - . is the ground, # is a wall or a tree, h is a house, ~ is water, ! is lava, and _ is ice
# - r is a rock, d is a locked door, and g is a gate - they open once there's a block on each hollow, or once the statues were
#   touched in order, or once the boss is beaten
# - b is a block, and o is a hollow
# - c is a chest, and "chests" is what's in them. k is a key, m is a mushroom, * is a star, and f is a campfire.
#
# Anything else is in "things":
#
# - ('person', name) and ('monster', name)
# - ('statue', order, emoji) - the order is when it must be touched
# - ('door', emoji, place, column, row) - and, if it needs something, what it needs and what the player is told if they don't have it
# - ('sheep',) - a lost sheep
# - ('ember',) - the dragon, who's a person until the player picks a fight
#
# A place's name is its area, and its column and row there. The player walks off the edge of a place to the one beside it. "needs" is
# what it takes to go there, and what the player is told if they don't have it.
Place = namedtuple('Place', ('name', 'biome', 'map', 'things', 'chests', 'needs'), defaults=({}, (), None))

COLD = ('coat', "It's far too cold to go any farther. You'd need a very warm coat.")

PLACES = {
    'land/0/0': Place('The Frozen Peak', 'snow', (
        '############',
        '#...r*#....#',
        '#...##..>..#',
        '#..........#',
        '#...........',
        '#.....A..f..',
        '#.###......#',
        '#.#c.r..A..#',
        '############'
    ), {'A': ('monster', 'bear'), '>': ('door', '🕳️', 'frost/0/1', 6, 6)}, ('feather',), COLD),
    'land/1/0': Place('The Snowfield', 'snow', (
        '############',
        '#..........#',
        '#.______.A.#',
        '#.____#_...#',
        '..____*_...#',
        '..______...#',
        '#..........#',
        '#..P....A..#',
        '#####..#####'
    ), {'A': ('monster', 'bear'), 'P': ('person', 'penguin')}, (), COLD),
    'land/2/0': Place('The Dragon Gate', 'mountain', (
        '############',
        '####.>..####',
        '###......###',
        '##........##',
        '#..........#',
        '#..f....S..#',
        '#..........#',
        '##........##',
        '#####..#####'
    ), {
        '>': ('door', '⛩️', 'peak/0/1', 6, 6, 'gem*3', 'There are three holes in the gate. Each is the size of a sunset gem.'),
        'S': ('person', 'gateSign')
    }),
    'land/3/0': Place("The Stargazer's Cliff", 'mountain', (
        '############',
        '#*.......c.#',
        '#..........#',
        '#....O.....#',
        '#..........#',
        '#..........#',
        '##........##',
        '###......###',
        '#####.######'
    ), {'O': ('person', 'owl')}, ('heart',)),
    'land/0/1': Place('The Pine Woods', 'forest', (
        '############',
        '#..m...#..*#',
        '#.##.#.#.#.#',
        '#.#..#...#.#',
        '#...A#.###..',
        '##.###......',
        '#......#.#.#',
        '#L#m#..#...#',
        '#####..#####'
    ), {'A': ('monster', 'spider'), 'L': ('sheep',)}),
    'land/1/1': Place('The North Road', 'forest', (
        '#####..#####',
        '#..........#',
        '#.##....##.#',
        '#.#......#.#',
        '........A...',
        '............',
        '#.#A.....#.#',
        '#.##....##L#',
        '#####..#####'
    ), {'A': ('monster', 'wolf'), 'L': ('sheep',)}),
    'land/2/1': Place('The Mountain Pass', 'mountain', (
        '#####..#####',
        '#.L.#......#',
        '#...r...A..#',
        '#####......#',
        '............',
        '............',
        '#.A........#',
        '#.....##...#',
        '#####..#####'
    ), {'A': ('monster', 'boar'), 'L': ('sheep',)}),
    'land/3/1': Place('The Old Mine', 'mountain', (
        '#####r######',
        '#...#..#...#',
        '#...>......#',
        '#.........N#',
        '......A....#',
        '...........#',
        '#..#....#.f#',
        '#...A......#',
        '#####..#####'
    ), {
        'A': ('monster', 'bat'),
        'N': ('person', 'gus'),
        '>': ('door', '🕳️', 'mine/0/1', 6, 6, 'lantern', "It's pitch dark in there. You'd need a lantern.")
    }),
    'land/0/2': Place('The Whispering Woods', 'forest', (
        '#####..#####',
        '#m.........#',
        '#.###..#...#',
        '#.#cg..#...#',
        '#.###..#.b..',
        '#......#....',
        '#.b.o..o...#',
        '#..S.......#',
        '#####..#####'
    ), {'S': ('person', 'shrineSign')}, ('heart',)),
    'land/1/2': Place('Hearthwick', 'village', (
        '#####..#####',
        '#h..h..h..h#',
        '#..........#',
        '#.E......R.#',
        '............',
        '............',
        '#...f....G.#',
        '#h...S....h#',
        '#####..#####'
    ), {
        'E': ('person', 'elder'), 'G': ('person', 'grandma'), 'R': ('person', 'raccoon'), 'S': ('person', 'villageSign')
    }),
    'land/2/2': Place('The Sunny Meadow', 'meadow', (
        '#####..#####',
        '#..........#',
        '#.P......A.#',
        '#..........#',
        '............',
        '............',
        '#...r......#',
        '#..r*r..A..#',
        '############'
    ), {'A': ('monster', 'bat'), 'P': ('person', 'shep')}),
    'land/3/2': Place('The Old Ruins', 'ruins', (
        '#####..#####',
        '#..........#',
        '#.#.#..#.#.#',
        '#....T.....#',
        '.........A.#',
        '...........#',
        '#.#.#..#.#.#',
        '#.A......c.#',
        '#####..#####'
    ), {'A': ('monster', 'snake'), 'T': ('person', 'stone')}, ('coin*6',)),
    'land/0/3': Place('The Murky Swamp', 'swamp', (
        '#####..#####',
        '#..~~..~~..#',
        '#.~~....~~.#',
        '#.......W..#',
        '#.~~....A...',
        '#..~~.......',
        '#.A..~~..~~#',
        '#m...~~~~~*#',
        '############'
    ), {'A': ('monster', 'toad'), 'W': ('person', 'witch')}),
    'land/1/3': Place('The Lake Shore', 'meadow', (
        '#####..#####',
        '#..........#',
        '#..F....~~~#',
        '#......~~~~~',
        '......~~~~~~',
        '.....~~~~~~~',
        '#...~~~~~~~#',
        '#.~~~~*~~~~#',
        '############'
    ), {'F': ('person', 'finn')}),
    'land/2/3': Place('The Lake', 'meadow', (
        '############',
        '#~~~~~~~~~~#',
        '#~~......~~#',
        '~~~..>...~~~',
        '~~~......~~~',
        '~~~..f...~~~',
        '#~~......~~#',
        '#~~~~~~~~~~#',
        '############'
    ), {'>': ('door', '🛕', 'temple/0/1', 6, 6)}),
    'land/3/3': Place('Shipwreck Beach', 'beach', (
        '#####..#####',
        '#..........#',
        '#.....###..#',
        '~~~...#c#..#',
        '~~~......A.#',
        '~~~..A.....#',
        '#~~........#',
        '#~*~.....A.#',
        '############'
    ), {'A': ('monster', 'crab')}, ('ring',)),
    'mine/0/0': Place('The Storeroom', 'mine', (
        '############',
        '#c.#.......#',
        '#..#...A...#',
        '#..d.......#',
        '####.......r',
        '#..........#',
        '#.##...##..#',
        '#..A.......#',
        '#####..#####'
    ), {'A': ('monster', 'spider')}, ('pickaxe',)),
    'mine/1/0': Place("The Spider's Lair", 'mine', (
        '############',
        '#..........#',
        '#..####....#',
        '#..#cg.....#',
        '...####....#',
        '#.......Q..#',
        '#..........#',
        '#..........#',
        '############'
    ), {'Q': ('monster', 'queen')}, ('gem',)),
    'mine/0/1': Place('The Old Mine', 'mine', (
        '#####..#####',
        '#..........#',
        '#..##..##..#',
        '#.....A....#',
        '#...........',
        '#...........',
        '#..##..##S.#',
        '#....>.....#',
        '############'
    ), {'A': ('monster', 'bat'), 'S': ('person', 'mineSign'), '>': ('door', '🚪', 'land/3/1', 5, 2)}),
    'mine/1/1': Place('The Bat Cavern', 'mine', (
        '############',
        '#.....#....#',
        '#.A...#..k.#',
        '#.....#.A..#',
        '......#....#',
        '...........#',
        '#.....#....#',
        '#..A..#..*.#',
        '############'
    ), {'A': ('monster', 'bat')}),
    'temple/0/1': Place('The Drowned Hall', 'temple', (
        '############',
        '#..~~..~~..#',
        '#1.~~..~~.2#',
        '#.....A....#',
        '#..~~..~~..g',
        '#..~~..~~..g',
        '#..........#',
        '#3...>...S.#',
        '############'
    ), {
        '1': ('statue', 3, '🐢'), '2': ('statue', 1, '🌙'), '3': ('statue', 2, '🌊'),
        'A': ('monster', 'ghost'), 'S': ('person', 'templeSign'), '>': ('door', '🚪', 'land/2/3', 5, 4)
    }),
    'temple/1/1': Place('The Hall of Weights', 'temple', (
        '#####gg#####',
        '#..........#',
        '#.o#....#o.#',
        '#...b..b...#',
        '....#..#...#',
        '...........#',
        '#..~~~~~~..#',
        '#..~~*~~~..#',
        '############'
    )),
    'temple/1/0': Place("The Squid's Pool", 'temple', (
        '############',
        '#....cc....#',
        '#####gg#####',
        '#..........#',
        '#.~~....~~.#',
        '#.~~.Q..~~.#',
        '#..........#',
        '#..........#',
        '#####..#####'
    ), {'Q': ('monster', 'squid')}, ('gem', 'silver')),
    'frost/0/1': Place('The Slippery Hall', 'frost', (
        '#####..#####',
        '#_______#__#',
        '#__________#',
        '##___#_____#',
        '#________#_#',
        '#_____#____#',
        '#..........#',
        '#....>.....#',
        '############'
    ), {'>': ('door', '🚪', 'land/0/0', 8, 3)}),
    'frost/0/0': Place('The Mirror', 'frost', (
        '############',
        '#_#_#______#',
        '#___#______#',
        '#__________#',
        '##_________.',
        '#__#_______.',
        '#_#________#',
        '#..........#',
        '#####..#####'
    )),
    'frost/1/0': Place("Old Tusk's Den", 'frost', (
        '############',
        '#.......gc>#',
        '#.......####',
        '#..........#',
        '.....#.....#',
        '........Q..#',
        '#....#.....#',
        '#..........#',
        '############'
    ), {'Q': ('monster', 'mammoth'), '>': ('door', '🚪', 'land/0/0', 8, 3)}, ('gem',)),
    'peak/0/1': Place('The Smoking Stairs', 'peak', (
        '#####..#####',
        '#!!.....!!!#',
        '#!...A..!!!#',
        '#!..!!....!#',
        '#...!!!!...#',
        '#...!!!..A.#',
        '#....!.....#',
        '#.f..>.....#',
        '############'
    ), {'A': ('monster', 'lizard'), '>': ('door', '🚪', 'land/2/0', 5, 2)}),
    'peak/0/0': Place("Ember's Nest", 'peak', (
        '############',
        '#...Z.D....#',
        '#..........#',
        '#.!......!.#',
        '#..........#',
        '#..........#',
        '#.!......!.#',
        '#..........#',
        '#####..#####'
    ), {'Z': ('person', 'egg'), 'D': ('ember',)})
}

# The places' maps, as a character for each cell
MAPS = {name: ''.join(place.map) for name, place in PLACES.items()}

# Where the story starts
START = ('land/1/2', 5 + 5 * COLUMNS)

# The number of fallen stars
STARS = sum(cells.count('*') for cells in MAPS.values())
