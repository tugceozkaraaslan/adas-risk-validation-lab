from dataclasses import dataclass
from math import isfinite
from statistics import mean
from time import perf_counter_ns

import numpy as np
import pandas as pd

from .config import Config
from .models import Event, Scenario, Window
from .risk import assess
from .scenarios import ONSETS, generate
from .tracking import Tracker
from .warnings import WarningManager


def match(
    events: list[Event],
    windows: tuple[Window, ...] | None,
    duration: float,
    *,
    start: float = 0.0,
) -> dict[str, int | float | None]:
    """Match within the inclusive experiment bounds, earliest deadline first.

    Empty windows label a negative drive. Unlabelled data cannot be scored.
    """
    if (
        not isfinite(duration)
        or duration <= 0
        or not isfinite(start)
        or start < 0
        or not isfinite(start + duration)
    ):
        raise ValueError("Experiment requires a finite start and positive duration")
    if windows is None:
        raise ValueError("Event matching requires labelled reference windows")
    for window in windows:
        if not (
            window.object_id.strip()
            and start <= window.start <= window.end
            and window.end - start <= duration
        ):
            raise ValueError(f"Invalid reference window: {window}")
    for event in events:
        if not (event.object_id.strip() and 0 <= event.time - start <= duration):
            raise ValueError(
                f"Warning outside experiment or without object ID: {event}"
            )

    remaining = sorted(windows, key=lambda w: w.end)
    delays = []
    for event in sorted(events, key=lambda e: e.time):
        for window in remaining:
            if (
                window.object_id == event.object_id
                and window.start <= event.time <= window.end
            ):
                delays.append(event.time - window.start)
                remaining.remove(window)
                break
    tp = len(delays)
    fp = len(events) - tp
    fn = len(remaining)

    def ratio(a: int, b: int) -> float | None:
        return a / b if b else None

    false_alarms = 60 * fp / duration
    if not isfinite(false_alarms):
        raise ValueError("False alarm rate outside numeric range")
    return dict(
        tp=tp,
        fp=fp,
        fn=fn,
        precision=ratio(tp, tp + fp),
        recall=ratio(tp, tp + fn),
        f1=ratio(2 * tp, 2 * tp + fp + fn),
        delay_s=mean(delays) if delays else None,
        false_alarms_per_min=false_alarms,
    )


@dataclass
class Run:
    frames: pd.DataFrame
    events: list[Event]
    metrics: dict[str, str | int | float | None]


def run(scene: Scenario, c: Config) -> Run:
    if len(scene.truth) < 2 or len(scene.frames) != len(scene.truth):
        raise ValueError("Scenario requires at least two paired clock ticks")
    if scene.expected is None:
        raise ValueError("Scenario requires labelled reference windows")
    tracker = Tracker(c)
    manager = WarningManager(c)
    rows = []
    for truth, obs in zip(scene.truth, scene.frames, strict=True):
        t = truth.time
        started_ns = perf_counter_ns()
        speed = tracker.update("A", t, obs)
        risk = assess(obs, speed, c)
        event = manager.update("A", t, risk)
        elapsed = (perf_counter_ns() - started_ns) / 1000
        rows.append(
            dict(
                time=t,
                true_x=truth.x,
                true_y=truth.y,
                distance=obs.distance if obs else None,
                lateral=obs.y if obs else None,
                closing=speed,
                ttc=risk.ttc,
                score=risk.score,
                level=risk.level,
                valid=risk.valid,
                reason=", ".join(risk.reasons),
                warning=bool(event),
                latency_us=elapsed,
            )
        )
    df = pd.DataFrame(rows).astype({"ttc": float, "closing": float, "distance": float})
    with np.errstate(over="ignore", invalid="ignore"):
        errors = (df.true_x - df.distance).abs()
    errors = errors[(df.distance > 0) & np.isfinite(errors)]
    start = scene.truth[0].time
    stats = match(
        manager.events, scene.expected, scene.truth[-1].time - start, start=start
    )
    metrics = dict(
        **stats,
        scenario=scene.name,
        mae_m=mean(errors) if len(errors) else None,
        mean_us=float(df.latency_us.mean()),
        p95_us=float(np.percentile(df.latency_us, 95)),
    )
    return Run(df, manager.events, metrics)


def batch(c: Config, seed: int = 42) -> dict[str, Run]:
    return {name: run(generate(name, seed), c) for name in ONSETS}


def export(table: pd.DataFrame) -> dict[str, str]:
    return {
        "csv": table.to_csv(index=False),
        "json": table.to_json(orient="records", indent=2),
    }
