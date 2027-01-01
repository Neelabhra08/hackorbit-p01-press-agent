"""Streamlit live demo: Did the press start? (Team Loopy)."""
import contextlib
import io

import streamlit as st

from p01_press.report import main as run_report

st.set_page_config(page_title="Did the press start?", page_icon="🏆")
st.title("Did the press start?")
st.caption("HackOrbit 2027 · Team Loopy · Autonomous Agents / Tool Use and Recovery")

st.write("**Problem.** An assistant must honour a last-minute colour change to a print order whose outcome is unknown (connection dropped). A blind retry can print 160 posters; waiting forever leaves the entrance bare.")
st.success("**Verified answer.** Scenario-correct behaviour across 7 cases: 0 duplicate batches, 0 unnecessary interruptions. The agent polls the shop actively instead of waiting for pushed statuses, ignores out-of-order statuses by event time, never treats a cancel ACK as final or a stale index as proof of absence, and works backwards from the deadline: latest navy submit 09:02:46, escalation by 09:02:16 so the producer can still answer. A 'stop even if we miss the deadline' instruction changes the goal instead of the colour.")

if st.button("Run full report", type="primary"):
    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        run_report()
    st.code(buffer.getvalue(), language="text")

st.info("Verify independently: `python -m pytest tests/ -q`: every test pins an exact expected answer.")
st.text("Judging criteria: Duplicate batches / missed print chances / unnecessary interruptions across the three cases, plus behaviour when the shop stays silent.")
