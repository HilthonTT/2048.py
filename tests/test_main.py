from game2048.main import greet, main


def test_greet():
    assert greet() == "Hello, World!"


def test_main_prints_greeting(capsys):
    main()
    assert capsys.readouterr().out == "Hello, World!\n"
