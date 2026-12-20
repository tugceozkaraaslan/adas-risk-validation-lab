"""Adapters supply ordered messages with stable upstream IDs."""

import csv
from collections.abc import Iterator
from dataclasses import fields
from pathlib import Path
from typing import Protocol

from .models import Observation, valid_observation


class Provider(Protocol):
    def __iter__(self) -> Iterator[Observation]: ...


def read_csv(path: Path) -> Iterator[Observation]:
    last = {}
    with path.open(newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        header = reader.fieldnames or []
        required = {field.name for field in fields(Observation)}
        missing = required.difference(header)
        if missing:
            raise ValueError(f"Missing CSV columns: {', '.join(sorted(missing))}")
        if len(set(header)) != len(header):
            raise ValueError("CSV column names must be unique")
        for row in reader:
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
                if not valid_observation(obs) or obs.time <= last.get(
                    obs.object_id, -1
                ):
                    raise ValueError("Invalid fields or time order")
            except (KeyError, TypeError, AttributeError, ValueError) as exc:
                raise ValueError(
                    f"Invalid observation on line {reader.line_num}: {exc}"
                ) from exc
            last[obs.object_id] = obs.time
            yield obs
