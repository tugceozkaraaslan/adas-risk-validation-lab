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
    for i, r in enumerate([warn, unknown, warn, warn, warn, safe, safe, warn, warn]):
        w.update("A", i / 10, r)
    assert [e.time for e in w.events] == [0.3]
    assert w.update("A", 0.9, assess(OBS, 80, C)).level == "CRITICAL"
    assert w.update("A", 1, assess(OBS, 80, C)) is None
    w.update("A", 1.1, safe)
    w.update("A", 1.2, safe)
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


def test_clearance_requires_consecutive_valid_frames():
    c = Config(confirmation=1, cooldown_s=0)
    w = WarningManager(c)
    urgent, safe, unknown = (
        assess(OBS, 80, c),
        assess(OBS, -1, c),
        assess(None, None, c),
    )
    decisions = [urgent, safe, unknown, safe, urgent, safe, safe, urgent]
    for i, risk in enumerate(decisions):
        w.update("A", i / 10, risk)
    assert [event.time for event in w.events] == [0, 0.7]


def test_warning_time_boundaries_and_no_state_for_rejected_timestamps():
    c = Config(expiry_s=0.3, cooldown_s=0.3, confirmation=1)
    w = WarningManager(c)
    warn, safe = assess(OBS, 20, c), assess(OBS, -1, c)
    with pytest.raises(ValueError, match="timestamp"):
        w.update("new", -0.1, warn)
    assert w.states == {}
    assert w.update("A", 0.1, warn)
    assert w.update("A", 0.4, warn) is None  # exact expiry is still in the same episode
    assert w.update("B", 0.4, warn)
    w.update("B", 0.5, safe)
    w.update("B", 0.6, safe)
    assert w.update("B", 0.7, warn)  # cooldown is inclusive


def test_track_exact_expiry_boundary_and_nonfinite_speed_recovery():
    t = Tracker(Config(expiry_s=0.3))
    t.update("A", 0.1, replace(OBS, time=0.1))
    assert t.update("A", 0.4, replace(OBS, time=0.4, distance=47)) == pytest.approx(10)
    assert t.update("A", 0.71, replace(OBS, time=0.71)) is None

    t.update("B", 0, replace(OBS, object_id="B"))
    assert (
        t.update("B", 1e-308, replace(OBS, object_id="B", time=1e-308, distance=1))
        is None
    )
    assert t.update(
        "B", 0.1, replace(OBS, object_id="B", time=0.1, distance=2)
    ) == pytest.approx(-10)


def test_ttc_numeric_underflow_is_not_safe():
    risk = assess(replace(OBS, distance=1e-200), 1e200, C)
    assert not risk.valid and risk.level == "CAUTION" and not risk.eligible


def test_csv_rejects_bad_header_even_without_observations(tmp_path):
    path = tmp_path / "bad.csv"
    path.write_text("wrong_header\n", encoding="utf-8")
    with pytest.raises(ValueError, match="Missing CSV columns"):
        list(read_csv(path))
    header = Path("examples/observations.csv").read_text().splitlines()[0]
    path.write_text(f"{header}\n0,A,vehicle,1,0,nan,20,0.9\n", encoding="utf-8")
    with pytest.raises(ValueError, match="line 2"):
        list(read_csv(path))
