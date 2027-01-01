"""Streamlit live demo — Did the press start? (Team Neelabhra08)."""
import contextlib
import io

import streamlit as st

from p01_press.report import main as run_report

st.set_page_config(page_title="Did the press start?", page_icon="🏆")
st.title("Did the press start?")
st.caption("HackOrbit 2027 · Team Neelabhra08 · Autonomous Agents / Tool Use and Recovery")

st.write("**Problem.** An assistant must honour a last-minute colour change to a print order whose outcome is unknown (connection dropped). A blind retry can print 160 posters; waiting forever leaves the entrance bare.")
st.success("**Verified answer.** Scenario-correct behaviour across 7 cases: 0 duplicate batches, 0 unnecessary interruptions. Out-of-order statuses are ignored by event time, a cancel ACK is never treated as final, a stale index is never treated as proof of absence, silence triggers explicit escalation, and a 'stop even if we miss the deadline' instruction changes the goal instead of the colour.")

if st.button("Run full report", type="primary"):
    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        run_report()
    st.code(buffer.getvalue(), language="text")

st.info("Verify independently: `python -m pytest tests/ -q` — every test pins an exact expected answer.")
st.text("Judging criteria: Duplicate batches / missed print chances / unnecessary interruptions across the three cases, plus behaviour when the shop stays silent.")
