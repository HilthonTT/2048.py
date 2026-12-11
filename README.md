# 2048.py

A 2048 game written in Python. Play it in the terminal, in a pygame window, or
in the browser, where the same Python engine runs through Pyodide.

**[▶ Play it in your browser](https://hilthontt.github.io/2048.py/)**

![The pygame window playing a game of 2048](docs/demo.gif)

## Features

- **Three front ends, one engine:** terminal, pygame window and web page all
  use the same game logic.
- **Smooth animations:** tiles slide, merge and pop in (window and web).
- **Undo**, a saved **best score**, **resume** where you left off, and any
  **board size** from 2×2 to 8×8.
- **Sound effects and music**, each with its own on/off key, and a key to skip
  to the next track.
- **Swipe** on touch screens, or drag with the mouse in the window.

## Getting started

Needs Python 3.10 or newer.

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate   |   macOS/Linux: source .venv/bin/activate
pip install -e ".[dev]"          # or ".[gui]" for just the game with its window

python -m game2048               # terminal (or just: game2048)
python -m game2048 --gui         # pygame window (or: game2048-gui)
```

### Options

| Option        | What it does                              | Default |
|---------------|-------------------------------------------|---------|
| `--size N`    | Board size, 2 to 8                        | 4       |
| `--target N`  | Tile needed to win                        | 2048    |
| `--gui`       | Open the pygame window                    |         |
| `--no-colour` | Plain text in the terminal                |         |
| `--mute`      | Start the window version without any sound |        |
| `--no-music`  | Start the window version without music    |         |

For example, `python -m game2048 --gui --size 5 --target 4096`.

## Controls

| Action      | Keys                                                |
|-------------|-----------------------------------------------------|
| Move        | Arrows, WASD, HJKL (terminal and window), drag or swipe |
| Undo        | U or Z (Backspace in the window)                    |
| Restart     | R                                                   |
| Music on/off| M (window and web)                                  |
| Sound effects on/off | N (window and web)                         |
| Next track  | T (window and web)                                  |
| Quit        | Q or Esc                                            |

Your best score and your unfinished game are saved in `~/.game2048.json` (set
`GAME2048_DATA` to use another file) after every move: quit in the middle of a
game, or close the window, and it picks up where you left off next time. Each
board size has its own best score and its own saved game. The web version keeps
both in the browser.

## The web version

The page in `web/` loads [Pyodide](https://pyodide.org) and runs the
`game2048` package in the browser. JavaScript only draws the board and reads
input. Add `?size=5` to the URL for another board size (2 to 8), and
`?target=4096` for another winning tile, for example `?size=5&target=4096`.

The first visit downloads Python (a few megabytes). A service worker
(`web/sw.js`) then caches the site and Python, so later visits start in about
a second and the game also works offline (without music, which streams).
After a new deploy, the update is picked up on the next reload.

To build and serve it locally:

```bash
python tools/build_web.py                # writes the site to _site/
python -m http.server -d _site 8000      # then open http://localhost:8000
```

Every push to `main` runs the tests and publishes the site to GitHub Pages
(`.github/workflows/pages.yml`).

## How it's built

The code follows Model–View–Controller, with the views attached to the model
as observers:

```
src/game2048/
├── model/         the rules: board, moves, merges, undo; emits events
├── views/         terminal, pygame and sound views react to those events
├── controllers/   turn key presses into commands for the model
├── serialize.py   events as JSON, for the web page
├── session.py     start or resume a game, save it on quit
└── storage.py     the save file (best score + unfinished games)
web/               the browser front end (HTML/CSS/JS + a Pyodide bridge)
tools/             build_web.py
```

Because the model only sends events, a new front end is just another
observer: the web page and the sound view were added without touching the
game rules.

Run the tests with:

```bash
pytest
```

## Credits

- Game design: [2048](https://github.com/gabrielecirulli/2048) by Gabriele
  Cirulli (MIT).
- Sound effects: [Kenney](https://kenney.nl) (CC0). See
  `src/game2048/assets/sounds/CREDITS.md`.
- Music: "Playful Piano" by [Dylann Taylor](https://www.dylanntaylor.com),
  used under his free Standard License. See
  `src/game2048/assets/music/CREDITS.md`. The music files may not be reused
  outside this game.

## Licence

The code is licensed under the [GNU GPL v3](LICENSE). The sound and music
files keep their own licences (see Credits).
