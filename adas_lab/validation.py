from dataclasses import dataclass
from time import perf_counter_ns

import numpy as np
import pandas as pd

from .config import Config
from .models import Event, Scenario, Window
from .risk import assess
from .scenarios import ONSETS, generate
from .tracking import Tracker
from .warnings import WarningManager


def match(events: list[Event], windows: tuple[Window, ...], duration: float) -> dict:
    """Consume each labelled window once, inclusive boundaries, earliest deadline first."""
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

    def ratio(a, b):
        return a / b if b else None

    return dict(
        tp=tp,
        fp=fp,
        fn=fn,
        precision=ratio(tp, tp + fp),
        recall=ratio(tp, tp + fn),
        f1=ratio(2 * tp, 2 * tp + fp + fn),
        delay_s=ratio(sum(delays), tp),
        false_alarms_per_min=ratio(60 * fp, duration),
    )


@dataclass
class Run:
    frames: pd.DataFrame
    events: list[Event]
    metrics: dict


def run(scene: Scenario, c: Config) -> Run:
    tracker = Tracker(c)
    manager = WarningManager(c)
    rows = []
    for truth, obs in zip(scene.truth, scene.frames, strict=True):
        t = truth.time
        start = perf_counter_ns()
        speed = tracker.update("A", t, obs)
        risk = assess(obs, speed, c)
        event = manager.update("A", t, risk)
        elapsed = (perf_counter_ns() - start) / 1000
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
    errors = (df.true_x - df.distance).abs().dropna()
    stats = match(
        manager.events, scene.expected, scene.truth[-1].time - scene.truth[0].time
    )
    stats.update(
        scenario=scene.name,
        mae_m=errors.mean() if len(errors) else None,
        mean_us=df.latency_us.mean(),
        p95_us=np.percentile(df.latency_us, 95),
    )
    return Run(df, manager.events, stats)


def batch(c: Config, seed: int = 42) -> dict[str, Run]:
    return {name: run(generate(name, seed), c) for name in ONSETS}


def export(table: pd.DataFrame) -> dict[str, str]:
    return {
        "csv": table.to_csv(index=False),
        "json": table.to_json(orient="records", indent=2),
    }
