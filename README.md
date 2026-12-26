# ADAS Risk & Validation Lab

A CPU-only Python laboratory for studying forward collision warnings. Replay eight synthetic drives, inspect the evidence behind each decision and measure how changing a threshold affects event timing.

[Open the live Streamlit demo](https://adas-risk-validation-lab-g5sj79qgrhrfza8xaqu54l.streamlit.app/)

**Educational prototype.** All built-in data is simulated. The software emits events only. It has no vehicle control interface or safety certification.

## Why build this?

A distance estimate can look convincing while its derivative is unstable. A confirmation rule can suppress noise while delaying a useful warning. This lab makes those tradeoffs measurable by holding the scene and its labels fixed while the algorithm changes.

## Quick start

Use Python 3.11 or later and run these commands from the repository root.

**Windows (PowerShell)**

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```

**Linux or macOS**

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Open the local URL printed by Streamlit. The dashboard runs all eight synthetic scenarios on startup. Once the dependencies are installed, you can run experiments offline on a CPU.

## Dashboard walkthrough

1. In **Inspect scenario**, select **Dropout**. Move **Replay frame** to 32 (3.2 s). The reference target remains visible while its observation is missing and the **Risk** card reads **UNKNOWN**.
2. Switch to **Approach** at the same frame to compare the uninterrupted measurement. In the signal plots, the dotted line marks the selected time and red lines mark emitted warnings. Read **Warning timeline** to compare each warning with the expected window.
3. Set **Caution s** to 4 and select **Run all scenarios**. Compare warning delays, false positives and missed events in **Scenario comparison**. A warning before the expected window counts as a false positive.
4. Download **Comparison** for the eight-scenario summary or the selected scenario for its frame-by-frame trace. Both offer CSV and JSON. Expand **Applied parameters** to check which settings produced the results.

## Command-line experiments

With the virtual environment active, run the same simulations from the CLI. On PowerShell you can also use `.\.venv\Scripts\python.exe` in place of `python`.

```bash
python -m adas_lab --seed 42 --config configs/default.json --out results/default
python -m adas_lab --seed 42 --config configs/early.json --out results/early
```

Each output directory contains summary and frame tables in CSV and JSON. Its `experiment.json` records the seed, applied settings and Python, NumPy and Pandas versions.

To run the project checks in the active environment:

```bash
python -m pytest -q
python -m ruff check .
python -m ruff format --check .
```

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

Reproduced on Python 3.12.14 with seed 42 and default settings across 488 frames. **5 TP, 0 FP, 0 FN**, with pooled precision, recall and F1 each 1.0. Noisy gap MAE was 0.119 m. The `noisy` scenario with seeds 0–99 produced **100 TP, 0 FP, 0 FN** with the default filter. With `alpha=1`, it produced **99 TP, 2 FP, 1 FN**. Pytest passed 47 tests and Ruff passed lint and format checks. These results describe a small set of authored fixtures and cannot establish field accuracy. See the [improvement report](IMPROVEMENT_REPORT.md) for timings and parameter comparisons.

## Algorithms

For two accepted longitudinal gaps, closing speed is
`v = (d_previous − d_current) / (t_current − t_previous)`.
The first difference initializes the estimate. Later updates use
`v_filtered = α v + (1 − α) v_previous_filtered`, with α = 0.25 by default. Set α = 1 for raw differences. Both the filter response and the confirmation delay depend on sample cadence.

For a forward object inside the corridor with positive finite gap and closing speed,
**TTC = d / v_filtered** in seconds. Otherwise TTC is undefined. This extrapolates constant relative velocity along a straight path. Acceleration, turning or a pedestrian leaving the corridor can invalidate that estimate.

| Default decision, in priority order | Level | Heuristic score |
|---|---|---:|
| Missing, confidence below 0.6, invalid or warming up | CAUTION, invalid and ineligible | 50 |
| Outside forward corridor or no approach | SAFE | 0 |
| TTC ≤ 1.5 s | CRITICAL | 100 |
| Positive closing speed, with TTC ≤ 3 s or gap ≤ 6 m | CAUTION | 65 |
| Other valid approach | SAFE | 20 |

The score is an ordinal engineering heuristic without probability calibration. The corridor extends 1.2 m either side of centre, plus 0.4 m for pedestrians. Three consecutive eligible frames confirm an event by default. TTC ≤ 0.8 s bypasses confirmation and the two-second cooldown when no episode is active. An active episode suppresses duplicates even as severity rises. It rearms on expiry or after consecutive valid, ineligible frames equal to the confirmation setting, with a minimum of two. Missing or low-confidence frames interrupt the clearance streak. See [configuration](configs/default.json) for all settings.

## Evaluation protocol

Process warnings chronologically. Match each to the earliest-ending unused window with the same ID containing its timestamp, including endpoints. The run requires a positive observation duration and rejects warnings and windows outside it. An empty set of reference windows labels a negative drive. Unlabelled data is rejected for event scoring. A match is TP, an unmatched warning FP and an unused window FN. Report mean matched delay from window start and FP per simulated minute. Precision is TP/(TP+FP), recall TP/(TP+FN), F1 is 2TP/(2TP+FP+FN). Undefined ratios and absent delays are blank in CSV and null in JSON. MAE averages finite longitudinal errors from positive finite measurements paired with finite ground truth. This filter is independent of the risk confidence threshold. Per-frame wall time covers tracking, risk and warning updates, excluding simulation, rendering and export.

## Scope and roadmap

The fixtures contain one externally identified point target each. The tracker does no detection, association or sensor fusion. Fixed lateral gates ignore road curvature and object extent. Smoothing adds lag, especially during braking. The replay uses a fixed ego reference frame. Next experiments should sweep seeds and thresholds, add overlapping targets and curved paths, then evaluate calibrated perception against separately labelled recordings.

Released under the [MIT License](LICENSE).
