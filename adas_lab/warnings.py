from dataclasses import dataclass
from math import isfinite

from .config import Config
from .models import Event, Risk


@dataclass
class State:
    last: float = -1
    last_valid: float = -1
    count: int = 0
    active: bool = False
    fired: float = float("-inf")


class WarningManager:
    """One forward collision event per episode. Reliable clearance rearms."""

    def __init__(self, config: Config):
        self.config = config
        self.states: dict[str, State] = {}
        self.events: list[Event] = []

    def update(self, key: str, time: float, risk: Risk) -> Event | None:
        s = self.states.setdefault(key, State())
        if not isfinite(time) or time < 0 or time <= s.last:
            raise ValueError("Invalid warning timestamp")
        if time - s.last_valid > self.config.expiry_s:
            s.active = False
            s.count = 0
        s.last = time
        if risk.valid:
            s.last_valid = time
        if not risk.valid or not risk.eligible:
            s.count = 0
            if risk.valid:
                s.active = False
            return None
        s.count += 1
        confirmed = (
            s.count >= self.config.confirmation
            and time - s.fired >= self.config.cooldown_s
        )
        if not s.active and (confirmed or risk.immediate):
            s.active = True
            s.fired = time
            event = Event(time, key, risk.level)
            self.events.append(event)
            return event
        return None
