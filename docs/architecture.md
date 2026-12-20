# Architecture and contracts

The CLI and Streamlit call the same batch function. Each run creates isolated tracker and warning state. Streamlit retains results across frame selections and recomputes only on submission. A frozen Config validates threshold ordering and ranges before processing.

1. **Scenario clock.** Each synthetic tick carries an optional observation. A parallel truth sequence supplies the evaluation clock and exact positions. Only time, ID and measured fields reach tracking. Labels and reference positions are reserved for matching, error measurement and display.
2. **State.** Call Tracker.update once per tick for each active ID. Send None for an absent sample. Repeated, negative, nonfinite or reversed times raise ValueError. A deque holds up to 32 reliable observations per ID. Short gaps retain the previous measurement, so differentiation uses actual elapsed time. Beyond expiry (0.8 s by default) history and speed are discarded. The next measurement starts a fresh track. Timestamp bookkeeping persists for the run.
3. **Decision.** assess is stateless. Its validity flag takes precedence over score. Use eligibility to drive warnings. Absence breaks a confirmation streak without clearing a live episode until expiry. Cooldown is measured from the previous emitted event for that ID.
4. **Evaluation.** A Run contains a Pandas trace, emitted events and scalar metrics. CLI serialization preserves missing values. Frame timestamps refer to simulation time, while latency uses the host monotonic performance counter. Use pooled counts when comparing experiments across negative and positive scenarios.

The single-target runner uses ID A. For multi-target replay, fan each clock tick out by ID and define separate reference windows before evaluating. Do not reuse a tracker across experiments.
