import pytest

from game2048.main import parse_args


def test_defaults():
    args = parse_args([])
    assert (args.gui, args.size, args.target) == (False, 4, 2048)


@pytest.mark.parametrize("argv", [["--size", "1"], ["--size", "9"], ["--target", "100"]])
def test_bad_options_rejected(argv):
    with pytest.raises(SystemExit):
        parse_args(argv)


def test_sound_options():
    args = parse_args([])
    assert (args.mute, args.no_music) == (False, False)
    args = parse_args(["--gui", "--no-music"])
    assert (args.mute, args.no_music) == (False, True)
