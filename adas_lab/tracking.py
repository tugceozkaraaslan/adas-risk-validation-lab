from collections import deque
from math import isclose, isfinite

from .config import TIME_TOLERANCE_S, Config
from .models import Observation, valid_observation


def reliable(obs: Observation | None, c: Config) -> bool:
    return (
        obs is not None
        and valid_observation(obs)
        and obs.confidence >= c.min_confidence
    )


class Tracker:
    """Call once per ID per tick, including absent samples. IDs are assigned upstream."""

    def __init__(self, config: Config):
        self.config = config
        self.history: dict[str, deque[Observation]] = {}
        self.speed: dict[str, float] = {}
        self.last: dict[str, float] = {}

    def update(self, key: str, time: float, obs: Observation | None) -> float | None:
        """Strictly increasing time per ID. Reject mismatches before mutation.
        Keep only reliable samples. Return filtered approach speed or None on gaps/warmup.
        """
        if not isfinite(time) or time < 0 or time <= self.last.get(key, -1):
            raise ValueError("Invalid or non-increasing timestamp")
        if obs and (obs.time != time or obs.object_id != key):
            raise ValueError("Frame and observation disagree")
        self.last[key] = time
        history = self.history.get(key)
        if history:
            gap = time - history[-1].time
            expiry = self.config.expiry_s
            if gap > expiry and not isclose(
                gap, expiry, rel_tol=0, abs_tol=TIME_TOLERANCE_S
            ):
                del self.history[key]
                self.speed.pop(key, None)
                history = None
        if obs is None or not reliable(obs, self.config):
            return None
        if history:
            prev = history[-1]
            raw = (prev.distance - obs.distance) / (time - prev.time)
            a = self.config.alpha
            filtered = a * raw + (1 - a) * self.speed.get(key, raw)
            if not isfinite(filtered):
                history.clear()
                history.append(obs)
                self.speed.pop(key, None)
                return None
            self.speed[key] = filtered
        else:
            history = self.history[key] = deque(maxlen=32)
        history.append(obs)
        return self.speed.get(key)
