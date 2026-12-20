from dataclasses import asdict, dataclass
from math import isfinite

# Tolerance for comparing elapsed times computed from floating-point timestamps.
TIME_TOLERANCE_S = 1e-12


@dataclass(frozen=True)
class Config:
    caution_s: float = 3
    critical_s: float = 1.5
    immediate_s: float = 0.8
    near_m: float = 6
    corridor_m: float = 1.2
    pedestrian_margin_m: float = 0.4
    min_confidence: float = 0.6
    alpha: float = 0.25
    expiry_s: float = 0.8
    confirmation: int = 3
    cooldown_s: float = 2

    def __post_init__(self) -> None:
        for name, value in asdict(self).items():
            try:
                valid = type(value) in (int, float) and isfinite(value) and value >= 0
            except OverflowError:
                valid = False
            if not valid:
                raise ValueError(f"{name} must be finite and nonnegative")
        if not 0 < self.immediate_s <= self.critical_s < self.caution_s:
            raise ValueError("Require 0 < immediate <= critical < caution")
        if not 0 < self.alpha <= 1 or self.min_confidence > 1:
            raise ValueError("Invalid smoothing or confidence")
        if (
            type(self.confirmation) is not int
            or min(self.confirmation, self.expiry_s, self.corridor_m) <= 0
        ):
            raise ValueError(
                "Positive integer confirmation, positive expiry and corridor required"
            )
