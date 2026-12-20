# ADAS Risk & Validation Lab

A CPU-only Python laboratory for studying forward collision warnings. Replay eight synthetic drives, inspect the evidence behind each decision and measure how changing a threshold affects event timing.

**Educational prototype.** All built-in data is simulated. The software emits events only. It has no vehicle control interface or safety certification.

## Why build this?

A distance estimate can look convincing while its derivative is unstable. A confirmation rule can suppress noise while delaying a useful warning. This lab makes those tradeoffs measurable by holding the scene and its labels fixed while the algorithm changes.

## Quick start

From the repository root with Python 3.11+ on Linux or macOS:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m adas_lab --seed 42 --config configs/default.json --out results
streamlit run app.py
```

On Windows activate with `.venv\Scripts\Activate.ps1` in PowerShell. Installation needs packages from a registry or local wheel cache. After installation, simulations run locally without network services, cameras, datasets, GPU or API keys.

The CLI works independently of Streamlit. It writes summary and frame tables in CSV and JSON, plus the applied settings in experiment.json. Use distinct output directories to preserve previous runs.

```bash
python -m adas_lab --config configs/early.json --out results/early
python -m pytest -q
ruff check .
ruff format --check .
```

## Dashboard walkthrough

Choose **Dropout** and scrub to frame 32. The reference trail continues while the observation disappears. Compare the first red warning line with **Approach**. Change **Caution s** to 4 and press **Run all scenarios**. Inspect the comparison table and download both the summary and the selected trace. A warning before the labelled window counts as a false alarm and can leave the expected event unmatched.

## Architecture

```mermaid
flowchart LR
  S[Synthetic generator] --> O[Observations]
  P[CSV adapter] --> O
  O --> T[ID history and speed]
  T --> R[Corridor, TTC and risk]
  R --> W[Warning manager]
  W --> V[Validation]
  S --> G[Separate truth and labels]
  G --> V
  V --> D[Streamlit and Plotly]
  V --> C[CLI and exports]
```

CSV is available through Python for unlabelled replay. Only labelled synthetic drives enter batch scoring. See [architecture](docs/architecture.md) and [observation format and perception integration](docs/data.md).

## Reference experiment

Each drive lasts six seconds, sampled at 10 Hz including both endpoints. The manually specified intervals below end at 6 s. Their starts represent engineering judgements about when a warning becomes useful, independent of the running algorithm. Negative drives have no expected event.

| Scenario | Motion or disturbance | Expected onset (s) | Measured delay (s) |
|---|---|---:|---:|
| approach | Slower lead, closing at 8 m/s | 3.25 | 0.25 |
| braking | Lead decelerates at 4 m/s² after 1.6 s | 3.90 | 0.50 |
| adjacent | Same approach one lane over | — | — |
| receding | Gap grows by 3 m/s | — | — |
| pedestrian | Pedestrian enters the path from the right | 3.40 | 0.20 |
| following | Steady 40 m gap | — | — |
| dropout | Approach without observations from 3.1 to before 3.7 s | 3.25 | 0.65 |
| noisy | Approach with Gaussian noise, σ = 0.18 m | 3.25 | 0.05 |

Measured locally on Python 3.12.14 with seed 42 and default settings across 488 frames. **5 TP, 0 FP, 0 FN**, pooled precision, recall and F1 each 1.0. Noisy gap MAE was 0.119 m. One run measured braking processing at 3.94 µs mean and 5.40 µs p95. Timing varies by machine and load. Pytest passed 24 tests and Ruff passed lint and format checks. These results describe a small set of authored fixtures and cannot establish field accuracy.

## Algorithms

For two accepted longitudinal gaps, closing speed is
`v = (d_previous − d_current) / (t_current − t_previous)`.
The first difference initializes the estimate. Later updates use
`v_filtered = α v + (1 − α) v_previous_filtered`, with α = 0.25 by default. Set α = 1 for raw differences.

For a forward object inside the corridor with positive finite gap and closing speed,
**TTC = d / v_filtered** in seconds. Otherwise TTC is undefined. This extrapolates constant relative velocity along a straight path. Acceleration, turning or a pedestrian leaving the corridor can invalidate that estimate.

| Default decision, in priority order | Level | Heuristic score |
|---|---|---:|
| Missing, confidence below 0.6, invalid or warming up | CAUTION, invalid and ineligible | 50 |
| Outside forward corridor or no approach | SAFE | 0 |
| TTC ≤ 1.5 s | CRITICAL | 100 |
| TTC ≤ 3 s or gap ≤ 6 m | CAUTION | 65 |
| Other valid approach | SAFE | 20 |

The score is an ordinal engineering heuristic without probability calibration. The corridor extends 1.2 m either side of centre, plus 0.4 m for pedestrians. Three consecutive eligible frames confirm an event. TTC ≤ 0.8 s bypasses confirmation and the two-second cooldown. An active episode suppresses duplicates even as severity rises. Reliable clearance or expiry rearms it. See [configuration](configs/default.json) for all settings.

## Evaluation protocol

Process warnings chronologically. Match each to the earliest-ending unused window with the same ID containing its timestamp, including endpoints. A match is TP, an unmatched warning FP and an unused window FN. Report mean matched delay from window start and FP per simulated minute. Precision is TP/(TP+FP), recall TP/(TP+FN), F1 is 2TP/(2TP+FP+FN). Undefined ratios and absent delays are blank in CSV and null in JSON. MAE averages absolute longitudinal gap errors over available measurements. Per-frame wall time covers tracking, risk and warning updates, excluding simulation, rendering and export.

## Scope and roadmap

The fixtures contain one externally identified point target each. The tracker does no detection, association or sensor fusion. Fixed lateral gates ignore road curvature and object extent. Smoothing adds lag, especially during braking. The replay uses a fixed ego reference frame. Next experiments should sweep seeds and thresholds, add overlapping targets and curved paths, then evaluate calibrated perception against separately labelled recordings.

Released under the [MIT License](LICENSE).
