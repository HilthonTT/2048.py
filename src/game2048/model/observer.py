from __future__ import annotations

from typing import Generic, Protocol, TypeVar

E = TypeVar("E", contravariant=True)
T = TypeVar("T")


class Observer(Protocol[E]):
    def on_event(self, event: E) -> None: ...


class Subject(Generic[T]):
    def __init__(self) -> None:
        self._observers: list[Observer[T]] = []

    def attach(self, observer: Observer[T]) -> None:
        if observer not in self._observers:
            self._observers.append(observer)

    def detach(self, observer: Observer[T]) -> None:
        if observer in self._observers:
            self._observers.remove(observer)

    def notify(self, event: T) -> None:
        # Iterate over a copy so an observer may detach itself while being notified.
        for observer in list(self._observers):
            observer.on_event(event)
