from math import isfinite

from .config import Config
from .models import Observation, Risk
from .tracking import reliable
from .ttc import ttc


def assess(obs: Observation | None, closing: float | None, c: Config) -> Risk:
    """Require synchronous observation and speed in SI. Scores stay in [0,100].
    Invalid inputs always yield unconfirmed caution and cannot trigger warnings.
    """
    if obs is None or not reliable(obs, c) or closing is None or not isfinite(closing):
        return Risk(50, "CAUTION", ("Missing, unreliable or warming up",), False, False)
    width = c.corridor_m + (c.pedestrian_margin_m if obs.kind == "pedestrian" else 0)
    if obs.x <= 0 or abs(obs.y) > width:
        return Risk(0, "SAFE", ("Outside forward corridor",), False, True)
    if closing <= 0:
        return Risk(0, "SAFE", ("No positive closing speed",), False, True)
    seconds = ttc(obs.distance, closing, True)
    if seconds is None:
        return Risk(50, "CAUTION", ("TTC outside numeric range",), False, False)
    near = obs.distance <= c.near_m
    reasons = (f"{obs.kind} in path", f"TTC {seconds:.2f} s")
    if near:
        reasons += ("Short gap",)
    if seconds <= c.critical_s:
        return Risk(
            100, "CRITICAL", reasons, True, True, seconds, seconds <= c.immediate_s
        )
    if near or seconds <= c.caution_s:
        return Risk(65, "CAUTION", reasons, True, True, seconds)
    return Risk(20, "SAFE", reasons, False, True, seconds)
