import argparse
import json
from dataclasses import asdict
from pathlib import Path

import pandas as pd

from .config import Config
from .validation import batch, export


def main():
    parser = argparse.ArgumentParser(description="Validate eight synthetic ADAS drives")
    parser.add_argument("--config", type=Path)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--out", type=Path, default=Path("results"))
    args = parser.parse_args()
    c = Config(**json.loads(args.config.read_text())) if args.config else Config()
    runs = batch(c, args.seed)
    args.out.mkdir(parents=True, exist_ok=True)
    summary = pd.DataFrame([r.metrics for r in runs.values()])
    traces = pd.concat([r.frames.assign(scenario=name) for name, r in runs.items()])
    for name, table in [("summary", summary), ("frames", traces)]:
        for ext, data in export(table).items():
            (args.out / f"{name}.{ext}").write_text(data)
    (args.out / "experiment.json").write_text(
        json.dumps(dict(seed=args.seed, config=asdict(c)), indent=2)
    )
    print(summary.to_string(index=False))


if __name__ == "__main__":
    main()
