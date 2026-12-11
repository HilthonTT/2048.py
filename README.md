# 2048.py

A 2048 python implementation, playable in the terminal or in a pygame window.

## Getting started

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate   |   macOS/Linux: source .venv/bin/activate
pip install -e ".[dev]"          # or ".[gui]" for just the game with its window

python -m game2048               # terminal (or just: game2048)
python -m game2048 --gui         # pygame window (or: game2048-gui)
pytest
```

Options: `--size N` (board size 2–8), `--target N` (tile needed to win), `--no-colour`.

## Controls

| Action  | Keys                                       |
|---------|--------------------------------------------|
| Move    | Arrows, WASD, HJKL (terminal), mouse drag (window) |
| Undo    | U or Z (Backspace in the window)           |
| Restart | R                                          |
| Quit    | Q or Esc                                   |

Your best score is saved in `~/.game2048.json` (set `GAME2048_DATA` to use another file).
