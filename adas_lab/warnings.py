from dataclasses import dataclass
from math import isclose, isfinite

from .config import TIME_TOLERANCE_S, Config
from .models import Event, Risk


@dataclass
class State:
    last: float = -1
    last_valid: float = -1
    count: int = 0
    active: bool = False
    fired: float = float("-inf")
    clear_count: int = 0


class WarningManager:
    """One event per episode, rearmed by sustained clearance or expiry."""

    def __init__(self, config: Config):
        self.config = config
        self.states: dict[str, State] = {}
        self.events: list[Event] = []

    def update(self, key: str, time: float, risk: Risk) -> Event | None:
        s = self.states.get(key)
        if not isfinite(time) or time < 0 or (s is not None and time <= s.last):
            raise ValueError("Invalid warning timestamp")
        if s is None:
            s = self.states[key] = State()
        gap = time - s.last_valid
        expiry = self.config.expiry_s
        if gap > expiry and not isclose(
            gap, expiry, rel_tol=0, abs_tol=TIME_TOLERANCE_S
        ):
            s.active = False
            s.count = 0
            s.clear_count = 0
        s.last = time
        if risk.valid:
            s.last_valid = time
        if not risk.valid or not risk.eligible:
            s.count = 0
            s.clear_count = s.clear_count + 1 if risk.valid and s.active else 0
            if s.clear_count >= max(2, self.config.confirmation):
                s.active = False
                s.clear_count = 0
            return None
        s.clear_count = 0
        s.count += 1
        elapsed = time - s.fired
        cooldown = self.config.cooldown_s
        cooldown_complete = elapsed >= cooldown or isclose(
            elapsed, cooldown, rel_tol=0, abs_tol=TIME_TOLERANCE_S
        )
        confirmed = s.count >= self.config.confirmation and cooldown_complete
        if not s.active and (confirmed or risk.immediate):
            s.active = True
            s.fired = time
            event = Event(time, key, risk.level)
            self.events.append(event)
            return event
        return None
