import json
import subprocess
import sys
from dataclasses import replace

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

from adas_lab.config import Config
from adas_lab.models import Event, Scenario, Truth, Window
from adas_lab.scenarios import generate
from adas_lab.validation import batch, match, run


def test_matching():
    events = [Event(t, k, "CAUTION") for t, k in [(1, "B"), (1.5, "A"), (2, "A")]]
    m = match(events, (Window("A", 1, 2), Window("A", 3, 4)), 6)
    assert (m["tp"], m["fp"], m["fn"]) == (1, 2, 1)
    assert m["precision"] == 1 / 3 and m["recall"] == 0.5 and m["f1"] == 0.4
    assert m["delay_s"] == 0.5 and m["false_alarms_per_min"] == 20
    assert match([], (), 6)["f1"] is None


def test_scenarios():
    runs = batch(Config())
    for name, r in runs.items():
        assert r.metrics["tp"] == int(name not in {"adjacent", "receding", "following"})
        assert r.metrics["fp"] == r.metrics["fn"] == 0
        assert r.frames.score.between(0, 100).all()
    assert runs["dropout"].metrics["delay_s"] > runs["approach"].metrics["delay_s"]
    assert runs["noisy"].metrics["mae_m"] > 0
    early = batch(Config(caution_s=4))["approach"].metrics
    assert early["fp"] == early["fn"] == 1


def test_noisy_clearance_does_not_duplicate_seed_14_warning():
    result = run(generate("noisy", seed=14), Config())
    assert [event.time for event in result.events] == [3.4]
    assert result.metrics["tp"] == 1 and result.metrics["fp"] == 0


@pytest.mark.parametrize("duration", [-6, 0, float("nan"), float("inf")])
def test_matching_rejects_invalid_exposure(duration):
    with pytest.raises(ValueError, match="positive duration"):
        match([], (), duration)


@pytest.mark.parametrize(
    "window", [Window("A", 8, 10), Window("A", 4, 3), Window("A", 0, float("nan"))]
)
def test_matching_rejects_invalid_windows(window):
    with pytest.raises(ValueError, match="Invalid reference window"):
        match([], (window,), 6)


@pytest.mark.parametrize("time", [-1, 9, float("inf"), float("nan")])
def test_matching_rejects_invalid_event_times(time):
    with pytest.raises(ValueError, match="Warning outside experiment"):
        match([Event(time, "A", "CAUTION")], (), 6)


def test_matching_nonzero_start_and_inclusive_overlapping_windows():
    events = [Event(16, "A", "CAUTION"), Event(10, "A", "CAUTION")]
    windows = (Window("A", 10, 16), Window("A", 10, 10))
    stats = match(events, windows, 6, start=10)
    assert (stats["tp"], stats["fp"], stats["fn"]) == (2, 0, 0)
    assert stats["delay_s"] == 3
    with pytest.raises(ValueError, match="labelled"):
        match([], None, 6)


def test_run_rejects_empty_or_unlabelled_scenarios():
    with pytest.raises(ValueError, match="paired clock ticks"):
        run(Scenario("empty", (), (), ()), Config())
    with pytest.raises(ValueError, match="labelled"):
        run(replace(generate("approach"), expected=None), Config())


def test_mae_uses_only_finite_errors_with_positive_measured_gap():
    obs = generate("approach").frames[0]
    distances = [12, 6, float("inf"), -1, 0, float("nan"), 8]
    references = [10, 10, 10, 10, 10, 10, float("inf")]
    scene = Scenario(
        "measurements",
        tuple(replace(obs, distance=d, time=i) for i, d in enumerate(distances)),
        tuple(Truth(i, x, 0) for i, x in enumerate(references)),
        (),
    )
    assert run(scene, Config()).metrics["mae_m"] == 3
    assert (
        run(replace(scene, frames=(None,) * len(distances)), Config()).metrics["mae_m"]
        is None
    )


def test_cli(tmp_path):
    subprocess.run(
        [sys.executable, "-m", "adas_lab", "--out", str(tmp_path)], check=True
    )
    for key, size in [("summary", 8), ("frames", 488)]:
        records = json.loads((tmp_path / f"{key}.json").read_text())
        csv = pd.read_csv(tmp_path / f"{key}.csv")
        assert len(csv) == len(records) == size
        assert list(csv.scenario) == [r["scenario"] for r in records]
    assert records[0]["ttc"] is None
    experiment = json.loads((tmp_path / "experiment.json").read_text())
    assert experiment["seed"] == 42
    assert experiment["versions"]["pandas"] == pd.__version__


@pytest.mark.parametrize(
    "config, expected_message",
    [("[]", "expected a JSON object"), ("{broken", "invalid --config")],
)
def test_cli_invalid_config(tmp_path, config, expected_message):
    path = tmp_path / "config.json"
    path.write_text(config)
    result = subprocess.run(
        [sys.executable, "-m", "adas_lab", "--config", str(path)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 2 and expected_message in result.stderr
    assert "Traceback" not in result.stderr


def test_cli_negative_seed():
    result = subprocess.run(
        [sys.executable, "-m", "adas_lab", "--seed", "-1"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 2 and "--seed must be nonnegative" in result.stderr
    assert "Traceback" not in result.stderr


def test_dashboard():
    app = AppTest.from_file("../app.py", default_timeout=20).run()
    assert not app.exception
    app.selectbox[0].select("dropout").run()
    app.slider[0].set_value(32).run()
    assert app.metric[-1].value == "UNKNOWN"
    app.number_input[1].set_value(4.0)
    app.button[0].click().run()
    assert (
        not app.exception and app.session_state["runs"]["approach"].metrics["fp"] == 1
    )
    app.number_input[2].set_value(10.0)
    app.button[0].click().run()
    assert not app.exception and app.error and app.metric
    assert app.session_state["params"]["caution_s"] == 4.0
