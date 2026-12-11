import random

from game2048.controllers.game_controller import GameController
from game2048.model import Direction, Game2048
from game2048.session import save_session, start_or_resume
from game2048.storage import load_best_score, load_game, save_game


def make(size=4):
    model = Game2048(size=size, rng=random.Random(1))
    return model, GameController(model)


def test_new_game_when_nothing_is_saved(tmp_path):
    model, controller = make()
    assert start_or_resume(model, controller, tmp_path / "d.json") is False
    assert sum(value > 0 for row in model.board for value in row) == 2


def test_quit_and_resume(tmp_path):
    path = tmp_path / "d.json"
    model, controller = make()
    start_or_resume(model, controller, path)
    for direction in Direction:
        model.move(direction)
    save_session(model, path)

    again, again_controller = make()
    assert start_or_resume(again, again_controller, path) is True
    assert again.board == model.board
    assert again.score == model.score
    assert load_best_score(path) == model.best_score


def test_finished_game_is_not_resumed(tmp_path):
    path = tmp_path / "d.json"
    model, controller = make(2)
    model.load([[2, 4], [4, 2]], 12)  # no moves left
    assert model.over
    save_session(model, path)
    assert load_game(2, path) is None

    save_game([[2, 4], [4, 2]], 12, path)  # e.g. written by an older version
    fresh, fresh_controller = make(2)
    assert start_or_resume(fresh, fresh_controller, path) is False
    assert not fresh.over
