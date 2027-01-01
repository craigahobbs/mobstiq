---
name: mobstiq-game
description: >
  How to make a mobstiq game, and the checklist that every mobstiq game is held to: easy to learn from the screens alone,
  always clear about what's happening, fair, fun, readable on a TV, and comfortable on a phone. Use this skill whenever you
  add a game to mobstiq, change a game's rules, text, scoring, screens, or sounds, or are asked to check, review, play-test,
  polish, or compare the games or make them consistent - even if the request names only one game or one screen.
---

# mobstiq games

A mobstiq game is played by people at a party, most of whom have never seen it. They have a TV across the room and a phone in their hand, they're talking, and no one reads instructions. So a game has to teach itself while it's played, and it has to look like the other games, since everything that a player learned from the last one is one less thing to explain.

This skill has three parts: [the checklist](#the-checklist), [how to check a game](#checking-a-game), and [how to add one](#adding-a-game). `CLAUDE.md` explains the architecture that they refer to.


## The checklist

The number of each item is for reports ("K2: the status is blank while the cards turn back over"). Items marked **(test)** are checked by the unit tests for every game, so they only need your attention when a test fails. The rest need someone to look.

### Learn - can someone that's never played it play it?

- **L1. The description sells it in one line.** It's at most 70 characters, and says what you do, not how it works. The README's table of games has the same words. **(test)**
- **L2. The rules are what you'd say out loud** before the first round: what you do on your phone, what scores, how long it lasts, and how you win. Two to seven short rules, and at most 700 characters in all. Numbers come from the game's constants, so that they're still true after it's tuned. **(test: length, and that they say how you win)**
- **L3. The main screen's prompt says what the game is about**, for someone that walks in half way: the goal, or what scores. It isn't a repeat of the status.
- **L4. A phone's prompt says what to do now, and names the thing to touch**: "Tap a piece, and then where it goes". Each step of a move with more than one has its own. When a tap won't do what the player expects, the prompt says why ("You can jump, so you have to").
- **L5. Everything on the screen is explained by the screen.** A symbol, a color, a badge, or a number that someone could ask "what's that?" about has a word next to it, or is in the prompt or the rules. If a player has a color, their phone says which.

### Know - does everyone always know what's happening?

- **K1. The status is never blank** while the game is played, on the main screen or a phone. It's a few words: whose turn it is, what the player should be doing, or what just happened. **(test)**
- **K2. How far along the game is, is on the main screen**: "Question 3 of 8", a timer, the points to get to, or a board that plainly fills up. Use `view_round` and `uiRound`, so that it looks the same everywhere.
- **K3. When the points are multiplied, the screen says so while it matters**, not only in the rules. `uiRound` does it. **(test: a view with a round has its multiple)**
- **K4. If time is limited, there's a timer.** The exception is when not knowing is the game (a hot potato).
- **K5. Every move is seen and heard.** What changed is marked on the board, and there's a sound. A phone that waits can tell who it's waiting for.
- **K6. Results stay long enough to read out loud**: who did what, what was right, and the points each player got. A solved puzzle stays until the players tap "Next" (`start_look`).
- **K7. The end says who won and why.** **(test)** Controls, and anything that was only true during the game ("No potato here"), are gone from the phones - see `uiIsDone`.

### Fair - does everyone have a good time?

- **F1. Everyone has fun**: `make fun` gives 60 or more with the fewest, a middling number, and the most players, and the worst player isn't far below. Write down an exception and why in the README.
- **F2. No one is out early or waits long.** Someone that's out has something to watch or do, and is back within a minute.
- **F3. There's hope until the end.** The last round is worth more, or luck or catching up does the same. A party game with points has `'underdogs': True`, for the players that haven't won in a while; a game of skill doesn't.
- **F4. It's as long as it's fun**: 3 to 10 minutes for a party game, and up to half an hour for a classic that people sit down to.
- **F5. People leave.** The game goes on without them if there are enough players, and never waits for them. **(test)**
- **F6. Secrets are secret.** A player's `view` has nothing that the player shouldn't know, even if the screen doesn't show it - anyone can read what their phone was sent.

### Screens - does it look right, on every screen?

- **S1. The TV is readable from the couch.** No text is smaller than 2% of the screen's height (14 pixels of 720).
- **S2. It fits.** At 1280×720, with the most players and long names, nothing is cut off, overlaps, or is under the scores. Look at the results and the end too - that's when everyone's name is on the screen.
- **S3. A phone doesn't scroll in play.** At 390×664, which is an ordinary phone with the browser's bars, the thing to touch is on the screen without scrolling. A long list (a notebook, ten players' fibs) may run off of the bottom if what's most important is at its top. After the game, anything goes.
- **S4. Things to tap are at least 36 pixels** in both directions, or 32 in a big grid or a keyboard. They look like they can be tapped, and don't when they can't.
- **S5. Color is never the only sign.** About one man in twelve can't tell red from green. Give things a different shape, symbol, or place as well - Word Race's right letters are squares, and its misplaced ones are circles.
- **S6. It uses the shared elements** in `ui.bare` and the shared styles. The same thing looks the same in every game: players, points, timers, choices, "Next", and the big gold button for the main action.

### Words and sounds

- **W1. Say it the way that the other games do.** See the table below. **(test: the multiples)**
- **W2. It has a song**, unless it's `'quiet'` because people have to listen or think hard. **(test)**
- **W3. What's spoken is short and worth hearing**: the question, the winner of the round, the surprise. Never a secret, and never every move.

| Say | Not |
| --- | --- |
| "The most points wins." | "Highest score is the winner" |
| "the last is worth double", "triple" - `TIMES` in `game.py` | "2 times as much", "x2" (`uiRound` has the badge) |
| "Tap" | "Press", "Click", "Hit" (but it's "Hit the BINGO button") |
| "the big screen" | "the TV", "the main screen" |
| "on your phone" | "on your device" |
| "You" on a phone, and names on the main screen | "Player 2" |
| "On your own, ..." for one player | "In single player mode" |

Words are plain and warm, and a little funny. Sentences have a period when there's more than one; a lone line doesn't need it.


## Checking a game

Do this for a game that changed, or for all of them. Checking is looking: most of what's wrong with a game is obvious on its screens and invisible in its code.

1. **Run the tests**: `make test TEST=tests.test_games` and `make test TEST=tests.test_render`. They check the items marked (test), and that every control works.
2. **Read what it says, in the order that a player sees it**: the description and rules, and then the status and prompt of the main screen and the phones at each step. Check L1-L5, K1, and W1.
3. **Look at its screens.** `make stage ARGS='-g conquest -n 6 -t 80'` plays a game with bots up to 80% of the way, stops the time, and prints the address of the main screen and of each player's phone. Open the main screen at 1280×720, and the phones at 390×664 - a browser is one phone at a time, the last one that was opened. Do it at the start (`-t 0`), in the middle, near the end, and when it's over (`-t 100`), with the fewest and the most players, and for both a player that's asked to move and one that isn't. Check K2-K7 and S1-S6. The browser's developer tools can show what someone that's color-blind sees (in Chrome: Rendering, and then "Emulate vision deficiencies").
4. **Play it**, with `make run`, as if you'd never seen it: follow only what the screens say. Wherever you stop to think, a player at a party will ask someone.
5. **Measure it** if its rules, scores, or times changed: `make fun ARGS='-g conquest'`. Check F1-F4.

Report by game, with the item's number, what you saw and on which screen, and what you'd change. Fix a problem that several games have in the shared code rather than in each game, and then look at the games that were fine before - a change to `ui.bare`, `mobstiq.css`, or `game.py` can break them. If an item is wrong for a game, say why, and leave the game alone: the checklist is for the players, not the other way around.


## Adding a game

1. **Rules**: `src/mobstiq/games/<name>.py`, and `GAMES` in `games/__init__.py`. `INFO` is the `GameInfo` struct in `mobstiq.smd`. Override `move` (or `take_turn`), `view`, and `timeout` and `left` if needed. `view(None)` is the main screen's. `status` and `prompt` say what's happening and what to do, and `finish` why it's over. An invalid move raises `InvalidMove` and must not change the game. Put every number that could be tuned in a constant. `tic_tac_toe.py` is the simplest example of turns, and `trivia.py` of rounds.
2. **Look**: `src/mobstiq/static/games/<name>.bare` with a `<name>Render(game)` function, included in `mobstiq.bare`. Its styles go in `mobstiq.css`. Games in `GAMES` are registered as statics automatically, but any other new file in `static/` needs an `add_static` call in `Mobstiq.__init__`, and its extension in `[tool.setuptools.package-data]` in `pyproject.toml`. A page is rendered whenever anything changes, so keep what a player is part way through in `local`.
3. **Song**: `src/mobstiq/static/songs/<name>.md`, unless the game is `'quiet'`. Add it and the look to the expected request list in `src/tests/test_app.py`.
4. **Bot**: in `src/tests/bots.py`, with a skill from zero to one that matters. `test_games.py` and `test_render.py` then play the game with players leaving, and check every screen. Add the names of its moves to `JUNK_NAMES` in `test_games.py`.
5. **Tests** of the rules in `src/tests/test_games_*.py`, and of the look in `src/mobstiq/static/test/testGames*.bare`. Both languages are held to 100% coverage.
6. **Fun**: `make fun ARGS='-g <name>'`, and tune the game until everyone has fun.
7. **README**: the table of games, and the number of games there and in `CLAUDE.md`.
8. **Check it** against the checklist, as above, before you call it done. `make commit` must pass.

To give a game a computer player, set `'computer': True` in its `INFO`, add its file in `computers/` to `COMPUTERS`, use `uiAdvice` on the elements that make its moves, and add its position to `POSITIONS` in `src/tests/test_computers.py`, which checks it against the game's rules. Play its levels against each other, and tune `LEVELS` until each clearly beats the one below. The best move is also the player's hint, so it has to be good.
