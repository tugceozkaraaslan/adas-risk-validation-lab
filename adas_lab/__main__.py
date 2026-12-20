import argparse
import json
import platform
from dataclasses import asdict
from pathlib import Path

import numpy as np
import pandas as pd

from .config import Config
from .validation import batch, export


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate eight synthetic ADAS drives")
    parser.add_argument("--config", type=Path)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--out", type=Path, default=Path("results"))
    args = parser.parse_args()
    if args.seed < 0:
        parser.error("--seed must be nonnegative")
    try:
        config_data = (
            json.loads(args.config.read_text(encoding="utf-8")) if args.config else {}
        )
        if not isinstance(config_data, dict):
            raise ValueError("expected a JSON object")
        c = Config(**config_data)
    except (OSError, TypeError, ValueError) as exc:
        parser.error(f"invalid --config {args.config}: {exc}")
    runs = batch(c, args.seed)
    summary = pd.DataFrame([r.metrics for r in runs.values()])
    traces = pd.concat([r.frames.assign(scenario=name) for name, r in runs.items()])
    versions = dict(
        python=platform.python_version(), numpy=np.__version__, pandas=pd.__version__
    )
    try:
        args.out.mkdir(parents=True, exist_ok=True)
        for name, table in [("summary", summary), ("frames", traces)]:
            for ext, data in export(table).items():
                (args.out / f"{name}.{ext}").write_text(data, encoding="utf-8")
        (args.out / "experiment.json").write_text(
            json.dumps(
                dict(seed=args.seed, config=asdict(c), versions=versions), indent=2
            ),
            encoding="utf-8",
        )
    except OSError as exc:
        parser.error(f"cannot write --out {args.out}: {exc}")
    print(summary.to_string(index=False))


if __name__ == "__main__":
    main()
