import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "web" / "py"))

from web_bridge import WebGame  # noqa: E402


@pytest.fixture
def sent():
    return []


def test_start_sends_json_events(sent):
    WebGame(sent.append).start()
    types = [json.loads(message)["type"] for message in sent]
    assert types == ["GameStarted", "StateChanged"]


@pytest.mark.parametrize("name", ["UP", "down", "Left", "RIGHT", "RESTART"])
def test_command_names_from_javascript(sent, name):
    game = WebGame(sent.append)
    game.load(json.dumps({"board": [[2, 2, 0, 0], [0, 0, 0, 0], [2, 0, 0, 0], [0, 0, 0, 0]], "score": 0}))
    sent.clear()
    game.command(name)
    assert sent, f"{name} produced no events"


def test_unknown_command_is_ignored(sent):
    game = WebGame(sent.append)
    game.start()
    sent.clear()
    game.command("JUMP")
    assert sent == []


def test_load_restores_board_and_score(sent):
    game = WebGame(sent.append, size=2)
    game.load(json.dumps({"board": [[2, 4], [8, 0]], "score": 12}))
    assert game.model.board == ((2, 4), (8, 0))
    assert game.model.score == 12
    state = json.loads(sent[-1])["state"]
    assert state["board"] == [[2, 4], [8, 0]]


def test_load_rejects_wrong_size(sent):
    game = WebGame(sent.append)
    with pytest.raises(ValueError):
        game.load(json.dumps({"board": [[2, 4], [8, 16]], "score": 12}))


def test_size_and_target_from_the_page(sent):
    game = WebGame(sent.append, 2, 4096)
    game.start()
    state = json.loads(sent[-1])["state"]
    assert len(state["board"]) == 2
    assert state["target"] == 4096
