from collections import deque
from math import isfinite

from .config import Config
from .models import Observation


def reliable(obs: Observation | None, c: Config) -> bool:
    if obs is None:
        return False
    return (
        all(
            isfinite(v)
            for v in (
                obs.time,
                obs.x,
                obs.y,
                obs.distance,
                obs.ego_speed,
                obs.confidence,
            )
        )
        and obs.time >= 0
        and obs.distance > 0
        and obs.ego_speed >= 0
        and c.min_confidence <= obs.confidence <= 1
        and bool(obs.object_id.strip())
        and obs.kind in ("vehicle", "pedestrian")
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
        if history and time - history[-1].time > self.config.expiry_s:
            del self.history[key]
            self.speed.pop(key, None)
            history = None
        if obs is None or not reliable(obs, self.config):
            return None
        if history:
            prev = history[-1]
            raw = (prev.distance - obs.distance) / (time - prev.time)
            a = self.config.alpha
            self.speed[key] = a * raw + (1 - a) * self.speed.get(key, raw)
        else:
            history = self.history[key] = deque(maxlen=32)
        history.append(obs)
        return self.speed.get(key)
