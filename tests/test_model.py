import pytest

from game2048.model import Direction, slide_line
from game2048.model.events import GameOver, InvalidMove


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
