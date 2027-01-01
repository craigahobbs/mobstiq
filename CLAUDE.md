# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Overview

mobstiq is a party game host: 31 games for a TV, with the players' phones as the controllers. A Python back-end ([chisel](https://github.com/craigahobbs/chisel) WSGI app served by waitress) holds the party and runs the games' rules. The front-end is written in BareScript and runs in the browser through MarkdownUp. The "main" screen (the TV) shows a QR code. Players scan it on their phones, which opens the "control" view (`/play`, which redirects to `/#var.vView='control'`). From there they register, pick a game, join it, and play.

## Build system

The build uses [python-build](https://github.com/craigahobbs/python-build). On first run, the `Makefile` downloads `Makefile.base` and `pylintrc`, or copies them from `../python-build` if that directory exists. Both files are gitignored, so don't edit or commit them. Venvs are created under `build/venv/` and have no pip. Add test-only packages to `TESTS_REQUIRE` in the `Makefile` instead of installing them with pip. Read the python-build skill before running tests, lint, or coverage, changing the Makefile, adding or upgrading a dependency, optimizing or simplifying code, or preparing a release: [`../python-build/SKILL.md`](../python-build/SKILL.md) if that file exists, otherwise [https://raw.githubusercontent.com/craigahobbs/python-build/main/SKILL.md](https://raw.githubusercontent.com/craigahobbs/python-build/main/SKILL.md).

| Command | Purpose |
| --- | --- |
| `make commit` | Full quality gate: `test`, `lint`, `doc`, `cover`, plus `test-app` |
| `make test` | Python unittests (`-W error`, discovered from `src/tests/`) |
| `make test TEST=tests.test_app.TestApp.test_init` | Run a single Python test (also works with `make cover`) |
| `make cover` | Branch coverage. **Fails below 100%.** |
| `make lint` | pylint. Docstring warnings are disabled in the `Makefile`. |
| `make test-app` | BareScript checks: static analysis (`bare -x` on `static/*.bare`, `static/games/*.bare`, and the test files, `bare -s` on `runTests.bare`), then the BareScript unit tests (`bare -d`). **Fails below 100% coverage.** |
| `make test-app TEST=testMobstiqRender` | Run a single BareScript test |
| `make fun ARGS='-g chess'` | Bots play the games to measure how much fun they are (all of them without `-g`, which takes a while) |
| `make picosong` | Download picosong's package again, for a new `PICOSONG_VERSION` |
| `make run ARGS='-n -v'` | Run the app locally (`-n` skips opening a browser, `-v` turns on access logging, `-p` sets the port, `-c` sets the config file) |

## Architecture

**The rules run on the back-end.** The front-end only renders what the back-end sends and sends moves back, so a phone never has anything its player shouldn't see (another player's cards, the word that's being drawn), and the games can be tested, and played by bots, without a browser.

**Back-end (`src/mobstiq/`).**
- `app.py` - `Mobstiq` is a `chisel.Application`. The API is defined in Schema Markdown in `static/mobstiq.smd`, which is parsed at import time into `MOBSTIQ_TYPES`. A new API needs an `action` in `mobstiq.smd` and a `self.add_request(...)` call in `Mobstiq.__init__`. `with ctx.app.party() as party:` takes the party's lock, and saves the players on exit if `party.unsaved` is set.
- `party.py` - `Party` has the players, who's here, and the game: none, in setup (`game_class` is set but `game` isn't), being played, or over (`game.winners` isn't `None`). `Party.state` is everything a screen needs. The state has a tag, and a screen that already has it gets only the tag back.
- `game.py` - the base classes of the games: `Game`, `TurnGame` (players take turns), and `RoundGame` (everyone answers at once, in timed phases).
- `games/` - the rules of each game, one class per file, listed in `GAMES` in `games/__init__.py`.
- `computers/` - the computer players of the games whose `INFO` has `'computer': True`. `search.py` looks ahead (alpha-beta, one move deeper at a time, up to a number of positions), and each game has a `Position`, which is only what's needed to think fast - the rules are the game's own functions. `COMPUTERS` maps a game to the function that chooses its moves. Those of the games with luck or secrets aren't searches - Battleship's and Murder at the Manor's only look at their own player's `view`, Backgammon's weighs the positions that each play leads to, and Conquest's weighs the lands and the odds.

**State.** The players (names, avatars, wins, and saved games) are saved in a JSON config file, `mobstiq.json` by default. `main.py` looks for it in the current directory first, then in `$HOME`. The game is only in memory, unless it's one that's saved. A player ID is a secret that only the player's own phone has - everything else identifies players by their seat, their index in the game's players.

**Saved games.** A game whose `INFO` has `'saves': True` (The Sun Thief, `adventure.py`, and The Contraption, `contraption.py`) is saved in the `saves` of the player that set it up, by the game's name. `Party.save_game` saves it when it starts, every `SAVE_SECONDS` while it's played, and when the player leaves, and deletes it when the game is over. `gameStart` loads it, unless `fresh` is true. The game has `save` (everything as JSON), `load`, and `describe` (one line for the setup page, or `None` if the save is too old to load). If a change to `adventure.py` or `adventure_world.py` breaks the saves that players have - a renamed place or monster, or a moved chest - change `SAVE_VERSION`, which forgets them.

**The adventure's world.** `adventure_world.py` is only data - the places' maps, people, monsters, and what everything needs and gives - and its comments explain the format. `adventure.py` has the rules. `test_games_adventure.py` checks that the maps' edges match, that everything can be reached, and that a bot can finish the story, so run it after any change to the world. `QUESTS` in `bots.py` is the walkthrough.

**Games that are made up.** `conquest_map.py` makes up Conquest's map. `contraption_parts.py` has the kinds of parts of The Contraption's machines. Each is a class that makes up a puzzle (`create`), knows if it's solved, and always knows the next step to its solution (`get_step`), which is what makes sure that there is one, and what a hint is.

**Computer players.** A computer player has a seat like anyone else, and `Party.computers` has its level. `Party.advance` starts a `Thought` when the game is waiting on one, and makes the move once it's ready. A `Thought` is the only thread: it works on a copy of the game, so the screens never wait for it. A hint is a `Thought` too, at no level, which means the best move - it's only for a player that's alone with the computer, and only in their own state (`hint`). `uiAdvice` makes the element that makes that move glow.

A game whose `INFO` has `'fill': True` can start with too few players, and the computer is the rest. A game that has `'together': True` is won or lost by everyone.

**What to do now.** Someone that's never played a game has to be able to tell what it's about and what to do. `Game.prompt(seat)` is the line at the top of the screen that says so - on the main screen (`prompt(None)`) it's what the game is about, and on a phone it's what its player does now. `Game.status` is short: whose turn it is. When the game is over, its `summary` says why the winners won. When a puzzle is solved, its solution stays until the players tap "Next" - a `RoundGame` calls `start_look`, and the look has `uiNext`.

**Time.** There are no timers. `Game.advance(now)` runs whenever any screen asks for the state, and calls `timeout` for each timer that ran out on the way. Rules use `self.now` and `self.rand`, never `time` or `random`, so that games can be simulated.

**Front-end (`src/mobstiq/static/`).**
- `index.html` is a MarkdownUp shell that includes `mobstiq.bare` and calls `mobstiqMain()`. The MarkdownUp files under `./markdown-up/` are served by `chisel.create_doc_requests()`.
- `mobstiq.bare` - the application: polling, the event handlers, and the pages of the main screen and the phone. MarkdownUp drops the timer after every event handler, so every handler must end in `mobstiqUpdate`, which sets it again.
- `ui.bare` - the elements that the games share, and the game object that they're given (documented at the top).
- `games/<name>.bare` - how each game looks, on both the main screen and the phones.
- `songs/*.md` - the songs, in [picosong](https://github.com/craigahobbs/picosong)'s Song Markdown: `lobby`, `winner`, `gameover`, and one named for each game that doesn't have `'quiet': True` in its `INFO`. `mobstiqSong` chooses the song. Only the main screen plays them, unless the party's `music` is off. Read the picosong skill before writing one: [`../picosong/SKILL.md`](../picosong/SKILL.md) if that file exists, otherwise [https://raw.githubusercontent.com/craigahobbs/picosong/main/SKILL.md](https://raw.githubusercontent.com/craigahobbs/picosong/main/SKILL.md).
- `song.js` - the functions that `index.html` adds to MarkdownUp's runtime (its `globals` option): `songPlay(url)` and `songStop()`. They play songs with picosong, which the back-end serves from its npm package, `picosong.tgz`. BareScript gets them with `systemGlobalGet`, since they don't exist outside of the browser.
- `mobstiq.css`, and `mobstiq.js` for the little that BareScript can't do (drawing, swiping, and holding down a pad with a finger, a real keyboard, full screen). `mobstiq.js` and `song.js` have no tests - check changes to them in a browser.

A page can be rendered at any time, which replaces all of its elements, so anything that a player is part way through is kept in the game's `local` object (`uiLocal`, `uiSetLocal`), and long CSS animations are given a start time.

## Adding a game

1. Rules: `src/mobstiq/games/<name>.py` and `GAMES`. `INFO` is the `GameInfo` struct in `mobstiq.smd`. Override `move` (or `take_turn`), `view`, and `timeout` and `left` if needed. `view(None)` is the main screen's. `prompt` says what to do, and `finish` why it's over. An invalid move raises `InvalidMove` and must not change the game. `tic_tac_toe.py` is the simplest example.
2. Look: `src/mobstiq/static/games/<name>.bare` with a `<name>Render(game)` function, included in `mobstiq.bare`. Its styles go in `mobstiq.css`. Games in `GAMES` are registered as statics automatically, but any other new file in `static/` needs an `add_static` call in `Mobstiq.__init__`, and its extension in `[tool.setuptools.package-data]` in `pyproject.toml`.
3. A song: `src/mobstiq/static/songs/<name>.md`. Add it and the look to the expected request list in `src/tests/test_app.py`.
4. A bot in `src/tests/bots.py`. `test_games.py` and `test_render.py` then play the game with players leaving, and check every screen.
5. Tests of the rules in `src/tests/test_games_*.py`, and of the look in `static/test/testGames*.bare`.
6. `make fun ARGS='-g <name>'`, and tune the game until everyone has fun.

To give a game a computer player, set `'computer': True` in its `INFO`, add its file in `computers/` to `COMPUTERS`, use `uiAdvice` on the elements that make its moves, and add its position to `POSITIONS` in `src/tests/test_computers.py`, which checks it against the game's rules. Play its levels against each other, and tune `LEVELS` until each clearly beats the one below.

## Fun

`src/tests/fun.py` measures how much fun each player has, from zero to 100, with bots of different skills in `src/tests/bots.py`. A player that has 60 or more had fun. The ingredients are at the top of the file. It's how the games were tuned: no one is eliminated early or waits long, and the last round is worth more, so there's hope until the end. `Game.UNDERDOGS` gives a bonus to players that haven't won in a while, in the party, action, and puzzle games (except Bingo and Echo).

It's a stand-in for people. It finds long waits, foregone conclusions, and players that never win. It can't tell if something is funny, and shallow bots underrate the strategy classics.

## Tests

- Python tests in `src/tests/` cover the back-end and must keep branch coverage at 100% (`fun.py` and `bots.py` included). `src/tests/util.py:create_test_files` builds temporary config files for them.
- `src/tests/test_render.py` runs the real front-end on the real back-end's states for every game, and presses the controls. It's what catches the two sides disagreeing.
- BareScript tests live in `src/mobstiq/static/test/`. `testHelpers.bare` has the mocks, and `testOutline`, which turns elements into readable lines. You can also run them in a browser through `test/index.html`.
- Use the `bare-script` skill when writing or changing `.bare` files.
