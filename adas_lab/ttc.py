from math import isfinite


def ttc(distance: float | None, closing: float | None, in_path: bool) -> float | None:
    """Require SI gap and positive approach in path. Return finite positive seconds or None."""
    if not in_path or distance is None or closing is None:
        return None
    if not (isfinite(distance) and isfinite(closing) and distance > 0 and closing > 0):
        return None
    value = distance / closing
    return value if isfinite(value) and value > 0 else None
