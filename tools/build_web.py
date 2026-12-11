"""Build the static web version of the game.

Copies the files in web/ to the output folder, copies the game's sounds to
sounds/ and its soundtrack to music/ (with music/playlist.json listing the
tracks in play order), and packs the Python engine (the game2048 package plus
web/py/web_bridge.py) into engine.zip, which the page downloads and unpacks
into Pyodide at start-up.

Usage: python tools/build_web.py [--out _site]
"""

from __future__ import annotations

import argparse
import json
import shutil
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WEB = ROOT / "web"
PACKAGE = ROOT / "src" / "game2048"
BRIDGE = WEB / "py" / "web_bridge.py"
SOUNDS = PACKAGE / "assets" / "sounds"
MUSIC = PACKAGE / "assets" / "music"
MUSIC_SUFFIXES = (".ogg", ".mp3")  # same as game2048.views.sound_view
# The browser has no pygame: leave out the modules that import it.
SKIP_MODULES = {"main_pygame.py", "pygame_view.py"}


def _ignore(_dir: str, names: list[str]) -> set[str]:
    return {name for name in names if name in ("__pycache__", "py") or name.endswith(".pyc")}


def build_engine_zip(destination: Path) -> None:
    with zipfile.ZipFile(destination, "w", zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(PACKAGE.rglob("*.py")):
            if path.name in SKIP_MODULES or "__pycache__" in path.parts:
                continue
            archive.write(path, Path("game2048") / path.relative_to(PACKAGE))
        archive.write(BRIDGE, BRIDGE.name)


def copy_music(destination: Path) -> None:
    tracks = sorted(p for p in MUSIC.iterdir() if p.suffix.lower() in MUSIC_SUFFIXES)
    destination.mkdir()
    for track in tracks:
        shutil.copy2(track, destination / track.name)
    (destination / "playlist.json").write_text(json.dumps([t.name for t in tracks]))


def build(out: Path) -> None:
    if out.exists():
        shutil.rmtree(out)
    shutil.copytree(WEB, out, ignore=_ignore)
    build_engine_zip(out / "engine.zip")
    shutil.copytree(SOUNDS, out / "sounds")  # shared with the pygame version
    copy_music(out / "music")
    (out / ".nojekyll").touch()  # serve the files as they are


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", type=Path, default=ROOT / "_site", help="output folder (default: _site)")
    args = parser.parse_args()
    out = args.out.resolve()
    if out == ROOT or out in ROOT.parents or out == WEB:
        parser.error(f"refusing to overwrite {out}")
    build(out)
    print(f"Built the site in {out}")


if __name__ == "__main__":
    main()
