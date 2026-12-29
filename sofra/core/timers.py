"""Any number of kitchen timers. The clock can be replaced in tests."""
from __future__ import annotations

import time
from dataclasses import dataclass, field

from .model import new_id


@dataclass
class Timer:
    name: str
    seconds: float  # still to go when paused
    ends: float | None = None  # clock time while running
    rung: bool = False
    id: str = field(default_factory=new_id)


class Timers:
    def __init__(self, clock=time.monotonic):
        self.clock = clock
        self.all: list[Timer] = []

    def start(self, name: str, seconds: float) -> Timer:
        timer = Timer(name, seconds, self.clock() + seconds)
        self.all.append(timer)
        return timer

    def left(self, timer: Timer) -> float:
        return timer.seconds if timer.ends is None else max(0.0, timer.ends - self.clock())

    def toggle(self, timer: Timer) -> None:
        if timer.ends is None:
            timer.ends = self.clock() + timer.seconds
        else:
            timer.seconds, timer.ends = self.left(timer), None

    def extend(self, timer: Timer, seconds: float = 60) -> None:
        timer.seconds, timer.rung = self.left(timer) + seconds, False
        timer.ends = self.clock() + timer.seconds

    def remove(self, timer: Timer) -> None:
        self.all = [t for t in self.all if t.id != timer.id]

    def ringing(self) -> list[Timer]:
        """Timers that ran out since the last call."""
        due = [t for t in self.all if not t.rung and t.ends is not None and self.left(t) <= 0]
        for timer in due:
            timer.rung = True
        return due
