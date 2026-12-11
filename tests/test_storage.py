from game2048.storage import load_best_score, save_best_score


def test_missing_file_gives_zero(tmp_path):
    assert load_best_score(tmp_path / "nope.json") == 0


def test_damaged_file_gives_zero(tmp_path):
    path = tmp_path / "best.json"
    path.write_text("not json")
    assert load_best_score(path) == 0
    path.write_text("[1, 2]")
    assert load_best_score(path) == 0


def test_save_keeps_the_highest(tmp_path):
    path = tmp_path / "best.json"
    save_best_score(100, path)
    save_best_score(40, path)
    assert load_best_score(path) == 100
    save_best_score(250, path)
    assert load_best_score(path) == 250
