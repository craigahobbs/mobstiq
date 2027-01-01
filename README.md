# mobstiq

[![PyPI - Status](https://img.shields.io/pypi/status/mobstiq)](https://pypi.org/project/mobstiq/)
[![PyPI](https://img.shields.io/pypi/v/mobstiq)](https://pypi.org/project/mobstiq/)
[![GitHub](https://img.shields.io/github/license/craigahobbs/mobstiq)](https://github.com/craigahobbs/mobstiq/blob/main/LICENSE)
[![PyPI - Python Version](https://img.shields.io/pypi/pyversions/mobstiq)](https://pypi.org/project/mobstiq/)

mobstiq is a party in a box: 31 games that you play together on the TV, with your phones as the controllers. There's
nothing to install on the phones - scan the QR code and you're in.


## Play

Install mobstiq on a computer that's connected to the TV, and run it:

~~~ sh
pip install mobstiq
mobstiq
~~~

1. A web browser opens with the party's main screen. Put it on the TV, and click the sound button (🔊) to fill the screen
   and turn the sound on.
2. Everyone scans the QR code with their phone, and picks a name and an avatar. The phones must be on the same network as
   the computer.
3. Someone picks a game, everyone who wants to play joins it, and any of them starts it.
4. When the game is over, play it again - whoever went first goes last - or pick another. The party keeps count of who's won.

Anyone can leave a game, and it goes on without them if there are enough players left. If a phone goes to sleep, or its
battery dies, the other players can remove the player that's away. To come back on another phone, use the same name.

There's music on the TV - a song for each game. To turn it off, or back on, tap **♫** on the TV or on any phone. Echo has no song,
since you have to listen to it.


### Raspberry Pi

Raspberry Pi OS may not have a color emoji font, and then many of the pictures in the games are empty white boxes. To fix it,
install one, and then close and reopen the web browser:

~~~ sh
sudo apt install fonts-noto-color-emoji
~~~


## Games

| | Game | Players | |
| --- | --- | --- | --- |
| 🎨 | Doodle Dash | 3-10 | Draw it with your finger. Hope that someone knows what it is. |
| 🤫 | Fib Factory | 3-10 | The truth is strange. Your fib should be stranger. |
| 🧠 | Trivia Blitz | 1-20 | Ten questions. Know it, or guess fast and look confident. |
| 🕵️ | Impostor | 3-12 | Everyone knows the secret word. Except one of you. |
| 🐝 | Hive Mind | 3-20 | Don't say what you think. Say what everyone thinks. |
| 🎱 | Bingo | 2-30 | Listen for your numbers. Be the first to shout it! |
| 🐍 | Snake Pit | 1-8 | Everyone's a snake. Eat apples, grow long, and cut each other off. |
| 🏁 | Thumb Derby | 2-12 | Left, right, left, right... RED LIGHT! Fast thumbs, quick brakes. |
| 🥔 | Hot Potato | 2-12 | It's ticking. Find the match and throw it at someone. Anyone! |
| 🤠 | Quick Draw | 2-12 | Wait for it... wait for it... DRAW! And don't shoot at a duck. |
| 🎵 | Echo | 1-12 | Watch the lights, then play them back. It only gets longer. |
| 🐉 | The Sun Thief | 1 | A dragon stole the sun. Go and get it back. |
| 🎴 | Crazy Eights | 2-6 | Match the card, hoard your eights, and empty your hand first. |
| 🤥 | Liar's Dice | 2-6 | Hide your dice, raise the bid, and call the bluff. |
| 🎲 | Yacht | 1-8 | Five dice, three rolls, and thirteen ways to regret your choices. |
| 🔲 | Dots & Boxes | 1-6 | Draw a line. Close a box. Try not to set up the next player. |
| 🏰 | Conquest | 1-6 | Raise an army, roll the dice, and take over a very silly world. |
| 🔎 | Murder at the Manor | 1-6 | Who did it, with what, and where? Ask the right questions, and be the first to solve the murder. |
| ♞ | Chess | 1-2 | The game of kings, with all of the rules. |
| 👑 | Checkers | 1-2 | Jump, jump again, and get kinged. |
| 🔺 | Backgammon | 1-2 | Roll the dice, race around the board, and send them back to the start. |
| 🔴 | Four in a Row | 1-2 | Drop your discs and line up four before they do. |
| 🚢 | Battleship | 1-2 | Your fleet is a secret on your phone. Hunt down theirs. |
| ⚫ | Reversi | 1-2 | Trap a line of discs to flip them all to your color. |
| 🫘 | Mancala | 1-2 | Scoop up your stones and sow them around the board. |
| ⭕ | Tic Tac Toe | 1-2 | Three in a row. Quick, simple, and surprisingly tense. |
| ⚙️ | The Contraption | 1-4 | Get a ridiculous machine to work, one part at a time. |
| 🔤 | Word Race | 1-8 | Everyone hunts the same five-letter word. Find it first. |
| 🃏 | Memory Match | 1-6 | Where was that penguin? Find the pairs before anyone else. |
| 💣 | Mine Field | 1-8 | Clear the field together, all at once. What could go wrong? |
| 🔢 | 2048 | 1-6 | Slide, merge, double. Play solo, or race the room. |


## Play the computer

Is no one else around? Chess, Checkers, Backgammon, Four in a Row, Battleship, Reversi, Mancala, Tic Tac Toe, Dots & Boxes,
Conquest, and Murder at the Manor have computer players. Pick the game, and then pick **Easy**, **Medium**, or **Hard** under
"Play the computer". Easy makes a lot of mistakes, and hard doesn't make any on purpose.

Murder at the Manor needs three detectives. If there are only one or two of you, just start it - the computer is the rest.

If you're stuck, press **💡 Hint** on your phone, and the hard computer player shows you the move that it would make. There are
only hints when you're playing alone with the computer.

A win in a game with a computer player isn't added to your party wins.


## Go on an adventure

The Sun Thief is a story for one player, with 28 places to explore, puzzles to solve, monsters to hit (or not), and more than one
ending. Tap where you want to go on your phone's map, or hold down the pad.

It's saved for you as you play, so you can leave whenever you like: open the menu (☰) and press **💾 Save and leave**. Pick the game
again, and press **Continue** to go back to where you were, or **Start over** to begin a new adventure. Each player has their own.
When you finish the story, the next adventure is a new one.


## Build a contraption

The Contraption is a puzzle game for one player, or for up to four that work together. Choose how big a machine you want, and get
each of its parts to work - gears, pipes, levers, mirrors, and a scale. Each part that works has a clue for the lock that starts the
machine, and then you find out what it does. Every machine is made up on the spot, so there's always another one.

It's saved as you play, too, for the player that picked the game. They can go on with it later, with anyone.


## Options

~~~
usage: mobstiq [-h] [-c FILE] [-p N] [-b] [-n] [-q] [-v]

options:
  -h, --help  show this help message and exit
  -c FILE     the configuration file (default is "$HOME/mobstiq.json")
  -p N        the application port (default is 8080)
  -b          don't start the back-end (use existing)
  -n          don't open a web browser
  -q          hide access logging
  -v          show access logging
~~~

The players' names, avatars, wins, and saved games, and whether the music is on, are kept in the configuration file -
`mobstiq.json` in the current directory, if there is one, or else in your home directory. Any other game that's being played is
only kept in memory, so it's lost if mobstiq is stopped.


## Is it fun?

Bots play the games to find out. Each player's fun is measured from zero to 100 - are they involved or waiting, do they have
choices to make, is there suspense until the end, did they win or at least beat someone, and is the game the right length? A
player that has 60 or more had fun. These are the averages for 40 nights of 8 games each, for parties where everyone's skill
is different:

| Players | The beginner's fun | The expert's fun | Games that the beginner had fun in | Nights that the beginner won nothing |
| ---: | ---: | ---: | ---: | ---: |
| 2 | 64 | 82 | 58% | 3% |
| 4 | 70 | 80 | 73% | 15% |
| 6 | 67 | 77 | 72% | 53% |
| 8 | 70 | 78 | 83% | 50% |

So, on average, everyone has fun, but beginners have less of it. To help, the party, action, and puzzle games - except Bingo and
Echo - give a bonus to players that haven't won in a while. The games to avoid when one of two players is much better are
Conquest, Dots & Boxes, Quick Draw, and Thumb Derby. Murder at the Manor is the least fun with six, since the best detective
usually wins. Bots are only a stand-in for people - they can't tell if a joke is funny.

To measure the games yourself, run `make fun`, or `make fun ARGS='-g chess'` for one game.


## Development

This package is developed using [python-build](https://github.com/craigahobbs/python-build#readme).
