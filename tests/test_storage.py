import json

import pytest

from game2048.storage import clear_game, load_best_score, load_game, save_best_score, save_game


def test_missing_file_gives_zero(tmp_path):
    assert load_best_score(4, tmp_path / "nope.json") == 0


def test_damaged_file_gives_zero(tmp_path):
    path = tmp_path / "best.json"
    path.write_text("not json")
    assert load_best_score(4, path) == 0
    path.write_text("[1, 2]")
    assert load_best_score(4, path) == 0
    path.write_text('{"best_scores": {"4x4": "lots"}}')
    assert load_best_score(4, path) == 0


def test_save_keeps_the_highest(tmp_path):
    path = tmp_path / "best.json"
    save_best_score(100, 4, path)
    save_best_score(40, 4, path)
    assert load_best_score(4, path) == 100
    save_best_score(250, 4, path)
    assert load_best_score(4, path) == 250


def test_each_board_size_has_its_own_best_score(tmp_path):
    path = tmp_path / "best.json"
    save_best_score(9000, 8, path)
    save_best_score(300, 4, path)
    assert load_best_score(8, path) == 9000
    assert load_best_score(4, path) == 300
    assert load_best_score(5, path) == 0


BOARD = [[2, 0, 0, 0], [0, 4, 0, 0], [0, 0, 8, 0], [0, 0, 0, 16]]


def test_game_round_trip_keeps_best_score(tmp_path):
    path = tmp_path / "data.json"
    save_best_score(500, 4, path)
    save_game(BOARD, 120, path)
    assert load_game(4, path) == (BOARD, 120)
    assert load_game(5, path) is None  # one saved game per board size
    assert load_best_score(4, path) == 500
    save_best_score(900, 4, path)  # saving the best score keeps the game
    assert load_game(4, path) == (BOARD, 120)


def test_clear_game(tmp_path):
    path = tmp_path / "data.json"
    save_game(BOARD, 120, path)
    save_game([[2, 2], [0, 0]], 0, path)
    clear_game(4, path)
    assert load_game(4, path) is None
    assert load_game(2, path) == ([[2, 2], [0, 0]], 0)


def test_old_file_without_games_still_works(tmp_path):
    path = tmp_path / "data.json"
    path.write_text('{"best_score": 300}')
    assert load_game(4, path) is None
    save_game(BOARD, 4, path)
    assert load_best_score(4, path) == 300


def test_old_single_best_score_becomes_the_4x4_best(tmp_path):
    path = tmp_path / "data.json"
    path.write_text('{"best_score": 300}')
    assert load_best_score(4, path) == 300
    assert load_best_score(5, path) == 0
    save_best_score(50, 5, path)  # the first save moves it, and keeps it
    assert json.loads(path.read_text()) == {"best_scores": {"4x4": 300, "5x5": 50}}
    assert load_best_score(4, path) == 300


def test_save_replaces_the_file_in_one_step(tmp_path, monkeypatch):
    path = tmp_path / "data.json"
    save_game(BOARD, 120, path)

    def crash(*args, **kwargs):
        raise OSError("disk full")

    monkeypatch.setattr(json, "dump", crash)
    save_game(BOARD, 999, path)  # fails half way: must not crash the game...
    assert load_game(4, path) == (BOARD, 120)  # ...or damage the old file
    assert [f.name for f in tmp_path.iterdir()] == ["data.json"]  # no temporary file left


@pytest.mark.parametrize(
    "saved",
    [
        '{"games": {"4x4": {"board": [[2, 0], [0, 0]], "score": 0}}}',  # wrong size
        '{"games": {"4x4": {"board": [[3, 0, 0, 0], [0, 0, 0, 0], [0, 0, 0, 0], [0, 0, 0, 0]]}}}',
        '{"games": {"4x4": {"board": [[2, 0, 0, 0], [0, 0, 0, 0], [0, 0, 0, 0], [0, 0, 0, 0]], '
        '"score": -5}}}',
        '{"games": {"4x4": "nonsense"}}',
        '{"games": []}',
        "not json",
    ],
)
def test_damaged_saved_game_is_ignored(tmp_path, saved):
    path = tmp_path / "data.json"
    path.write_text(saved)
    assert load_game(4, path) is None
