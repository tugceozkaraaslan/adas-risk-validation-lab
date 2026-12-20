"""Streamlit entry point for local, CPU-only experiments."""

from dataclasses import asdict

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

from adas_lab.config import Config
from adas_lab.scenarios import ONSETS
from adas_lab.validation import batch, export

st.set_page_config(page_title="ADAS Lab", layout="wide")
st.caption(
    "ADAS  /  ENGINEERING LAB     •     SYNTHETIC SIMULATION DATA     •     WARNING ONLY"
)
st.title("Risk & Validation Lab")
with st.sidebar:
    st.header("Experiment")
    name = st.selectbox("Inspect scenario", list(ONSETS), format_func=str.title)
    with st.form("settings"):
        seed = st.number_input("Random seed", 0, value=42)
        settings = {}
        for key, v in asdict(Config()).items():
            label = key.replace("_", " ").capitalize()
            settings[key] = st.number_input(
                label,
                value=v if key == "confirmation" else float(v),
                step=1 if key == "confirmation" else 0.05,
            )
        submit = st.form_submit_button("Run all scenarios", type="primary")
    st.caption(
        "Apply edits with Run all scenarios. Times in seconds, lengths in metres."
    )
if submit or "runs" not in st.session_state:
    try:
        config = Config(**settings)
    except ValueError as exc:
        st.error(str(exc))
        if "runs" not in st.session_state:
            st.stop()
    else:
        st.session_state.runs = batch(config, seed)
        st.session_state.params = dict(seed=seed, **settings)
runs = st.session_state.runs
params = st.session_state.params
run = runs[name]
df = run.frames
st.subheader(f"{name.title()}   /   Seed {params['seed']}")
index = st.slider("Replay frame · 10 Hz", 0, len(df) - 1, 40, key=name)
row = df.iloc[index]


def display(value: float, unit: str) -> str:
    return "—" if pd.isna(value) else f"{value:.2f} {unit}"


cards = st.columns(5)
for col, label, value in zip(
    cards,
    ["Time", "Gap", "Closing", "TTC", "Risk"],
    [
        display(row.time, "s"),
        display(row.distance, "m"),
        display(row.closing, "m/s"),
        display(row.ttc, "s"),
        row.level if row.valid else "UNKNOWN",
    ],
    strict=True,
):
    col.metric(label, value)
level = row.level if row.valid else "UNKNOWN"
color = {"SAFE": "green", "CAUTION": "orange", "CRITICAL": "red", "UNKNOWN": "gray"}[
    level
]
st.markdown(f":{color}[**{level} · {row.reason}**]")
left, right = st.columns([1, 2])
with left:
    st.caption("EGO FRAME   /   Forward position (m)")
    road = go.Figure()
    for lane in [-5.4, -1.8, 1.8, 5.4]:
        road.add_vline(x=lane, line_dash="dash", line_color="#8593a9")
    w = params["corridor_m"] + (
        params["pedestrian_margin_m"] if name == "pedestrian" else 0
    )
    road.add_vrect(x0=-w, x1=w, fillcolor="#00b8b0", opacity=0.12, line_width=0)
    road.add_scatter(
        x=df.true_y[: index + 1],
        y=df.true_x[: index + 1],
        mode="lines",
        name="Truth trail",
        line_color="#879ab5",
    )
    for label, x, y, tint, symbol in [
        ("Ego", 0, 0, "#009999", "triangle-up"),
        ("Truth", row.true_y, row.true_x, "#9a8ade", "circle-open"),
        ("Observed", row.lateral, row.distance, "#ed9131", "diamond"),
    ]:
        road.add_scatter(
            x=[x],
            y=[y],
            name=label,
            mode="markers",
            marker=dict(
                size=20 if label != "Observed" else 11, color=tint, symbol=symbol
            ),
        )
    road.update_xaxes(range=[-6, 6], title="Lateral (m)")
    road.update_yaxes(range=[-4, 66])
    road.update_layout(
        height=500, legend_orientation="h", margin=dict(t=5, b=5, l=5, r=5)
    )
    st.plotly_chart(road, width="stretch")
with right:
    st.caption("SIGNALS   /   Red lines mark emitted warnings")
    fig = make_subplots(rows=4, cols=1, shared_xaxes=True, vertical_spacing=0.045)
    for i, (key, label) in enumerate(
        [
            ("distance", "Gap · m"),
            ("closing", "Closing · m/s"),
            ("ttc", "TTC · s"),
            ("score", "Score"),
        ],
        1,
    ):
        fig.add_scatter(
            x=df.time,
            y=df[key].where(df.valid) if key == "score" else df[key],
            name=label,
            row=i,
            col=1,
            line_color="#008f96",
        )
        fig.update_yaxes(title_text=label, row=i, col=1)
    fig.update_yaxes(range=[-5, 105], row=4, col=1)
    fig.update_xaxes(title_text="Elapsed time (s)", row=4, col=1)
    fig.add_vline(x=row.time, line_color="#8494ad", line_dash="dot")
    for event in run.events:
        fig.add_vline(x=event.time, line_color="#ed5656")
    fig.update_layout(
        height=500,
        showlegend=False,
        hovermode="x unified",
        margin=dict(t=5, b=5, l=5, r=5),
    )
    st.plotly_chart(fig, width="stretch")
st.subheader("Warning timeline")
onset = ONSETS[name]
st.caption(
    f"Expected window {onset}–6 s" if onset is not None else "No warning expected"
)
for event in run.events:
    st.write(
        f"{event.time:.2f} s   •   Forward collision warning   •   {event.object_id}   •   {event.level}"
    )
if not run.events:
    st.write("No warning emitted")
st.subheader("Scenario comparison")
table = (
    pd.DataFrame([r.metrics for r in runs.values()]).set_index("scenario").reset_index()
)
st.dataframe(table, hide_index=True, width="stretch")
st.caption(
    "Blank metrics are undefined. Delay is measured from reference onset. Mean and p95 cover tracking, risk and warning processing in microseconds."
)
for col, (label, data) in zip(
    st.columns(2), [("Comparison", table), (name, df)], strict=True
):
    for ext, content in export(data).items():
        col.download_button(
            f"{label} · {ext.upper()}",
            content,
            f"{label}.{ext}",
            mime="text/csv" if ext == "csv" else "application/json",
        )
with st.expander("Applied parameters"):
    st.json(params)
