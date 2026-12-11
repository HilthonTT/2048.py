"""Build the static web version of the game.

Copies the files in web/ to the output folder and packs the Python engine
(the game2048 package plus web/py/web_bridge.py) into engine.zip, which the
page downloads and unpacks into Pyodide at start-up.

Usage: python tools/build_web.py [--out _site]
"""

from __future__ import annotations

import argparse
import shutil
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WEB = ROOT / "web"
PACKAGE = ROOT / "src" / "game2048"
BRIDGE = WEB / "py" / "web_bridge.py"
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


def build(out: Path) -> None:
    if out.exists():
        shutil.rmtree(out)
    shutil.copytree(WEB, out, ignore=_ignore)
    build_engine_zip(out / "engine.zip")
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
