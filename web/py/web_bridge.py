from __future__ import annotations

import json
from collections.abc import Callable

from game2048.controllers.game_controller import Command, GameController
from game2048.model import Game2048
from game2048.model.events import GameEvent
from game2048.serialize import to_json


class JsonView:
    def __init__(self, send: Callable[[str], object]) -> None:
        self._send = send

    def on_event(self, event: GameEvent) -> None:
        self._send(to_json(event))


class WebGame:
    def __init__(self, send: Callable[[str], object], size: int = 4, target: int = 2048) -> None:
        self.model = Game2048(size=int(size), target=int(target))
        self.model.attach(JsonView(send))
        self.controller = GameController(self.model)

    def start(self) -> None:
        self.controller.start()

    def command(self, name: str) -> None:
        try:
            command = Command[str(name).upper()]  # look up by name: the values are auto() ints
        except KeyError:
            return
        self.controller.handle(command)

    def load(self, saved_json: str) -> None:
        data = json.loads(saved_json)
        self.model.load(data["board"], int(data.get("score", 0)))
