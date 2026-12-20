"""Immutable messages. Times in seconds, positions in metres, speeds in m/s."""

from dataclasses import dataclass
from typing import Literal


@dataclass(frozen=True)
class Observation:
    time: float
    object_id: str
    kind: str
    x: float
    y: float
    distance: float
    ego_speed: float
    confidence: float


@dataclass(frozen=True)
class Truth:
    time: float
    x: float
    y: float


@dataclass(frozen=True)
class Window:
    object_id: str
    start: float
    end: float


@dataclass(frozen=True)
class Scenario:
    name: str
    frames: tuple[Observation | None, ...]
    truth: tuple[Truth, ...]
    expected: tuple[Window, ...]


@dataclass(frozen=True)
class Risk:
    score: float
    level: Literal["SAFE", "CAUTION", "CRITICAL"]
    reasons: tuple[str, ...]
    eligible: bool
    valid: bool
    ttc: float | None = None
    immediate: bool = False


@dataclass(frozen=True)
class Event:
    time: float
    object_id: str
    level: str
