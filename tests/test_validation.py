import json
import subprocess
import sys

import pandas as pd
from streamlit.testing.v1 import AppTest

from adas_lab.config import Config
from adas_lab.models import Event, Window
from adas_lab.validation import batch, match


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
        assert len(r.events) == int(name not in {"adjacent", "receding", "following"})
        assert r.frames.score.between(0, 100).all()
    assert runs["dropout"].metrics["delay_s"] > runs["approach"].metrics["delay_s"]
    assert runs["noisy"].metrics["mae_m"] > 0
    early = batch(Config(caution_s=4))["approach"].metrics
    assert early["fp"] == early["fn"] == 1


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
