import io

from game2048.model import Direction
from game2048.views import TerminalView


def test_view_shows_invalid_move_immediately(make_game):
    game = make_game([[2, 4, 8, 16], [0, 0, 0, 0], [0, 0, 0, 0], [0, 0, 0, 0]])
    out = io.StringIO()
    game.attach(TerminalView(out=out, colour=False))
    game.load(game.board)  # first render
    out.truncate(0)
    out.seek(0)

    game.move(Direction.UP)
    assert "Can't move up." in out.getvalue()

    out.truncate(0)
    out.seek(0)
    game.move(Direction.DOWN)
    assert "Can't move" not in out.getvalue()
