"""Six-second fixtures with independently authored warning annotations."""

import numpy as np

from .models import Observation, Scenario, Truth, Window

# Reference onset in seconds. None denotes a labelled negative drive.
ONSETS = {
    "approach": 3.25,
    "braking": 3.9,
    "adjacent": None,
    "receding": None,
    "pedestrian": 3.4,
    "following": None,
    "dropout": 3.25,
    "noisy": 3.25,
}


def generate(
    name: str, seed: int = 42, hz: int = 10, noise_m: float = 0.18
) -> Scenario:
    if (
        name not in ONSETS
        or type(hz) is not int
        or hz < 1
        or not np.isfinite(noise_m)
        or noise_m < 0
    ):
        raise ValueError("Invalid scenario, sample rate or noise")
    rng = np.random.default_rng(seed)
    frames, truth = [], []
    for i in range(6 * hz + 1):
        t = i / hz
        x, y = 50 - 8 * t, 0.0
        kind = "vehicle"
        match name:
            case "braking":
                x = 40 - 2 * max(0, t - 1.6) ** 2
            case "adjacent":
                y = 3.6
            case "receding":
                x = 16 + 3 * t
            case "following":
                x = 40.0
            case "pedestrian":
                kind = "pedestrian"
                x, y = 62 - 10 * t, max(0.0, 5 - t)
        truth.append(Truth(t, x, y))
        distance = x + (float(rng.normal(0, noise_m)) if name == "noisy" else 0)
        missing = name == "dropout" and 3.1 <= t < 3.7
        frames.append(
            None
            if missing
            else Observation(
                t,
                "A",
                kind,
                distance,
                y,
                distance,
                10 if kind == "pedestrian" else 20,
                0.95,
            )
        )
    onset = ONSETS[name]
    expected = () if onset is None else (Window("A", onset, 6.0),)
    return Scenario(name, tuple(frames), tuple(truth), expected)
