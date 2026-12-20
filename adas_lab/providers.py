"""Adapters supply ordered messages with stable upstream IDs."""

import csv
from collections.abc import Iterator
from pathlib import Path
from typing import Protocol

from .config import Config
from .models import Observation
from .tracking import reliable


class Provider(Protocol):
    def __iter__(self) -> Iterator[Observation]: ...


def read_csv(path: Path) -> Iterator[Observation]:
    last = {}
    with path.open(newline="", encoding="utf8") as f:
        for line, row in enumerate(csv.DictReader(f), 2):
            try:
                obs = Observation(
                    float(row["time"]),
                    row["object_id"],
                    row["kind"],
                    *(
                        float(row[k])
                        for k in ("x", "y", "distance", "ego_speed", "confidence")
                    ),
                )
                if not reliable(obs, Config(min_confidence=0)) or obs.time <= last.get(
                    obs.object_id, -1
                ):
                    raise ValueError("Invalid fields or time order")
            except (KeyError, TypeError, AttributeError, ValueError) as exc:
                raise ValueError(f"Invalid observation on line {line}: {exc}") from exc
            last[obs.object_id] = obs.time
            yield obs
