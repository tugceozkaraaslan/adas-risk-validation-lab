from dataclasses import replace
from math import inf, nan
from pathlib import Path

import numpy as np
import pytest

from adas_lab.config import Config
from adas_lab.providers import read_csv
from adas_lab.risk import assess
from adas_lab.scenarios import generate
from adas_lab.tracking import Tracker
from adas_lab.ttc import ttc
from adas_lab.validation import run
from adas_lab.warnings import WarningManager

C = Config()
OBS = generate("approach").frames[0]


@pytest.mark.parametrize(
    "distance,speed",
    [
        (1, 0),
        (1, -3),
        (0, 1),
        (-2, 1),
        (nan, 1),
        (inf, 2),
        (2, nan),
        (None, 3),
        (4, None),
        (1, inf),
    ],
)
def test_undefined(distance, speed):
    assert ttc(distance, speed, True) is None


def test_path():
    assert ttc(20, 5, True) == 4
    assert ttc(20, 5, False) is None
    assert assess(replace(OBS, y=1.5), 30, C).level == "SAFE"
    assert assess(replace(OBS, y=1.5, kind="pedestrian"), 30, C).level == "CAUTION"
    assert assess(OBS, 40, C).level == "CRITICAL"
    assert assess(replace(OBS, distance=5), 1, C).eligible


@pytest.mark.parametrize(
    "obs", [None, replace(OBS, confidence=0.2), replace(OBS, distance=nan)]
)
def test_unknown(obs):
    risk = assess(obs, 40, C)
    assert not risk.valid and not risk.eligible and risk.level != "SAFE"


def test_track_gap_expiry_order_and_isolation():
    tracker = Tracker(C)
    assert tracker.update("A", 0, OBS) is None
    tracker.update("B", 0, replace(OBS, object_id="B"))
    tracker.update("A", 0.1, None)
    for t in [0.1, 0, nan, inf]:
        with pytest.raises(ValueError):
            tracker.update("A", t, None)
    assert tracker.update("A", 0.5, replace(OBS, time=0.5, distance=46)) == 8
    assert tracker.update("A", 2, replace(OBS, time=2)) is None
    assert len(tracker.history["A"]) == 1 and "B" in tracker.history


def test_smoothing():
    scene = generate("noisy")
    assert generate("noisy") == scene != generate("noisy", 43)

    def error(alpha):
        return np.abs(run(scene, Config(alpha=alpha)).frames.closing - 8).mean()

    assert error(0.25) < error(1)


def test_episode_and_cooldown():
    w = WarningManager(Config(confirmation=2))
    warn = assess(OBS, 20, C)
    safe = assess(OBS, -1, C)
    unknown = assess(None, None, C)
    for i, r in enumerate([warn, unknown, warn, warn, warn, safe, warn, warn]):
        w.update("A", i / 10, r)
    assert [e.time for e in w.events] == [0.3]
    assert w.update("A", 0.8, assess(OBS, 80, C)).level == "CRITICAL"
    assert w.update("A", 0.9, assess(OBS, 80, C)) is None
    w.update("A", 1, safe)
    w.update("A", 3, warn)
    assert w.update("A", 3.1, warn)


def test_csv_pipeline():
    tracker = Tracker(C)
    manager = WarningManager(C)
    for o in read_csv(Path("examples/observations.csv")):
        speed = tracker.update(o.object_id, o.time, o)
        manager.update(o.object_id, o.time, assess(o, speed, C))
    assert [e.time for e in manager.events] == [0.3]


def test_invalid_config():
    with pytest.raises(ValueError):
        Config(critical_s=5)


def test_expired_episode_does_not_suppress_reacquisition():
    manager = WarningManager(C)
    urgent = assess(OBS, 80, C)
    assert manager.update("A", 0, urgent)
    for t in [0.2, 0.4, 0.6, 0.8]:
        manager.update("A", t, assess(None, None, C))
    assert manager.update("A", 1, urgent)
