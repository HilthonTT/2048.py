import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    out = tmp_path_factory.mktemp("site") / "site"
    subprocess.run([sys.executable, str(ROOT / "tools" / "build_web.py"), "--out", str(out)], check=True)
    return out


def sw_value(site, name):
    match = re.search(rf"^const {name} = (.+);$", (site / "sw.js").read_text(encoding="utf-8"), re.M)
    assert match, name
    return json.loads(match.group(1))


def test_service_worker_precaches_every_file_but_the_music(site):
    precache = sw_value(site, "PRECACHE")
    assert precache[0] == "./"
    for url in precache[1:]:
        assert (site / url).is_file(), url
    for needed in ("index.html", "engine.zip", "js/main.js", "style.css", "music/playlist.json"):
        assert needed in precache
    assert "sw.js" not in precache  # the service worker never caches itself
    assert not [url for url in precache if url.endswith((".ogg", ".mp3")) and url.startswith("music/")]


def test_service_worker_version_changes_with_the_files(site, tmp_path):
    version = sw_value(site, "VERSION")
    assert re.fullmatch(r"[0-9a-f]{12}", version)
    again = tmp_path / "again"
    subprocess.run([sys.executable, str(ROOT / "tools" / "build_web.py"), "--out", str(again)], check=True)
    assert sw_value(again, "VERSION") == version  # same files, same version


def test_service_worker_caches_the_pyodide_the_page_loads(site):
    base = sw_value(site, "PYODIDE_BASE")
    main_js = (site / "js" / "main.js").read_text(encoding="utf-8")
    assert base.startswith("https://") and base.endswith("/")
    assert f'PYODIDE_URL = "{base}' in main_js
