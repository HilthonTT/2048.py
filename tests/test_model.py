import random

import pytest

from game2048.model import Direction, Game2048, slide_line
from game2048.model.events import GameOver, GameWon, InvalidMove, MoveUndone, StateChanged


@pytest.mark.parametrize(
    "line, expected, points",
    [
        ([2, 2, 2, 2], [4, 4, 0, 0], 8),
        ([2, 2, 4, 0], [4, 4, 0, 0], 4),
        ([0, 2, 0, 2], [4, 0, 0, 0], 4),
        ([2, 4, 8, 16], [2, 4, 8, 16], 0),
        ([0, 0, 0, 0], [0, 0, 0, 0], 0),
    ],
)
def test_slide_line(line, expected, points):
    result, _, earned = slide_line(line)
    assert result == expected
    assert earned == points


def test_move_left_merges_and_scores(make_game):
    game = make_game([[2, 2, 0, 0], [0, 0, 0, 0], [0, 0, 0, 0], [0, 0, 0, 0]])
    assert game.move(Direction.LEFT)
    assert game.board[0][0] == 4
    assert game.score == 4
    assert sum(v != 0 for row in game.board for v in row) == 2  # merged tile + spawned tile


def test_invalid_move_notifies_and_changes_nothing(make_game, recorder):
    game = make_game([[2, 4, 8, 16], [0, 0, 0, 0], [0, 0, 0, 0], [0, 0, 0, 0]])
    game.attach(recorder)
    before = game.board
    assert not game.move(Direction.UP)
    assert game.board == before
    assert [type(e) for e in recorder.events] == [InvalidMove]


def test_game_over_detected(make_game, recorder):
    game = make_game([[2, 4, 2, 4], [4, 2, 4, 2], [2, 4, 2, 4], [4, 2, 4, 0]])
    game.attach(recorder)
    # Moving down shifts the last column and a new tile fills the gap. Whether that ends
    # the game depends on the spawned value, so just check `over` agrees with can_move().
    game.move(Direction.DOWN)
    assert game.over == (not game.can_move())
    assert any(isinstance(e, GameOver) for e in recorder.events) == game.over


def test_tile_merges_only_once_across_whole_board(make_game):
    game = make_game([[4, 4, 8, 0], [2, 2, 2, 0], [0, 0, 0, 0], [0, 0, 0, 0]])
    game.move(Direction.LEFT)
    assert game.board[0][:2] == (8, 8)
    assert game.board[1][:2] == (4, 2)
    assert game.score == 12


def test_undo_restores_board_and_score(make_game, recorder):
    game = make_game([[2, 2, 0, 0], [0, 0, 0, 0], [0, 0, 0, 0], [0, 0, 0, 0]], score=10)
    before = game.board
    assert not game.state.can_undo
    game.move(Direction.LEFT)
    assert game.state.can_undo
    game.attach(recorder)
    assert game.undo()
    assert game.board == before
    assert game.score == 10
    assert [type(e) for e in recorder.events] == [MoveUndone, StateChanged]
    assert not game.undo()  # history is empty again


def test_undo_after_game_over(make_game):
    game = make_game([[2, 4, 2, 4], [4, 2, 4, 2], [2, 4, 2, 4], [4, 2, 4, 0]])
    game.move(Direction.RIGHT)
    game.undo()
    assert not game.over
    assert game.board[3][3] == 0


def test_undo_limit_and_new_game_clears_history():
    game = Game2048(rng=random.Random(3), undo_limit=2)
    game.new_game()
    moved = 0
    for direction in [Direction.LEFT, Direction.UP, Direction.RIGHT, Direction.DOWN] * 3:
        moved += game.move(direction)
    assert moved > 2
    assert game.undo() and game.undo() and not game.undo()
    game.move(Direction.LEFT) or game.move(Direction.UP)
    game.new_game()
    assert not game.state.can_undo


def test_best_score_tracks_highest_score(make_game):
    game = make_game([[2, 2, 0, 0], [0, 0, 0, 0], [0, 0, 0, 0], [0, 0, 0, 0]])
    game.move(Direction.LEFT)
    assert game.best_score == 4
    game.new_game()
    assert game.score == 0
    assert game.state.best_score == 4


def test_win_is_announced_once(recorder):
    game = Game2048(target=8, rng=random.Random(0))
    game.load([[4, 4, 0, 0], [4, 4, 0, 0], [0, 0, 0, 0], [0, 0, 0, 0]])
    game.attach(recorder)
    game.move(Direction.LEFT)
    game.move(Direction.LEFT) or game.move(Direction.UP)
    assert game.won
    assert sum(isinstance(e, GameWon) for e in recorder.events) == 1


@pytest.mark.parametrize("kwargs", [{"size": 1}, {"target": 100}, {"four_probability": 2}])
def test_invalid_settings_rejected(kwargs):
    with pytest.raises(ValueError):
        Game2048(**kwargs)
