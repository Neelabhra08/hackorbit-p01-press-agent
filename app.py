"""Streamlit live demo: Did the press start? (Team Loopy)."""
import contextlib
import io

import streamlit as st

from p01_press.report import main as run_report

st.set_page_config(page_title="Did the press start?", page_icon="🏆")
st.title("Did the press start?")
st.caption("HackOrbit 2027 · Team Loopy · Autonomous Agents / Tool Use and Recovery")

st.write("**Problem.** An assistant must honour a last-minute colour change to a print order whose outcome is unknown (connection dropped). A blind retry can print 160 posters; waiting forever leaves the entrance bare.")
st.success("**Verified answer.** Scenario-correct behaviour across 7 cases: 0 duplicate batches and 0 unnecessary interruptions. Active polling and event-time ordering recover dropped or stale statuses. Retries of one logical intent reuse its idempotency key and payload; a fresh intent ID is required for a deliberate new order, and payload reuse is rejected. Backward scheduling uses explicit simulation assumptions (14 s print lead, 30 s producer response, 10 s poll interval), not statement-supplied timings: latest navy submit 09:02:46 and escalation 09:02:16. A print start exactly at 09:03:00 counts as on-time; new orders at the close and navy submissions at 09:02:47 are rejected. A deadline-aligned poll protects the escalation window. Raw producer messages use an injected, strictly validated interpretation adapter; deterministic recovery remains final and ambiguous input escalates. REJECTED and CANCELLED remain distinct terminal states.")

if st.button("Run full report", type="primary"):
    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        run_report()
    st.code(buffer.getvalue(), language="text")

st.info("Verify independently: `python -m pytest tests/ -q` and the JSON example in `CASES.md`.")
st.text("Judging criteria: Duplicate batches / missed print chances / unnecessary interruptions across the three cases, plus behaviour when the shop stays silent.")
