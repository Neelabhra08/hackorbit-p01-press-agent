# Did the press start? — HackOrbit 2027 Submission

**Team:** Neelabhra08
**Track:** Autonomous Agents / Tool Use and Recovery
**Problem:** An assistant must honour a last-minute colour change to a print order whose outcome is unknown (connection dropped). A blind retry can print 160 posters; waiting forever leaves the entrance bare.

## Our answer (verified)

Scenario-correct behaviour across 7 cases: 0 duplicate batches, 0 unnecessary interruptions. Out-of-order statuses are ignored by event time, a cancel ACK is never treated as final, a stale index is never treated as proof of absence, silence triggers explicit escalation, and a 'stop even if we miss the deadline' instruction changes the goal instead of the colour.

## Quickstart

```bash
pip install -r requirements.txt
python -m p01_press                 # full report with reasoning trace
python -m pytest tests/ -q    # test suite — all pass
```

## 60-second verification for judges

1. Run `python -m p01_press` — confirm the key lines: `DECISION: KEEP RED`, `IGNORE stale`, `0        0        0`
2. Run `python -m pytest tests/ -q` — every test pins an exact expected answer from the problem statement.
3. Compare against the judging criteria below.

## Judging criteria → where we address them

- Duplicate batches / missed print chances / unnecessary interruptions across the three cases, plus behaviour when the shop stays silent.
- Executable mapping: every test in `tests/` pins an exact expected answer from the statement.

**Highlight:** Out-of-order delivery: a 'queued' status stamped 09:01:12 arrives at 09:02:30, after 'started' is already known. A naive last-message-wins agent undoes a correct decision; ours discards it by event time.

## Project structure

```
p01_press/            # solution package (stdlib-only logic)
  ├── ...         # domain logic separate from reporting
tests/            # pytest suite pinning the exact expected answers
app.py            # Streamlit live demo
DEMO_SCRIPT.md    # demo video script (2-3 min)
```

## Links

- **Live demo:** https://neelabhra08.github.io/hackorbit-p01-press-agent/
- **Demo video:** _(add YouTube link after recording — see DEMO_SCRIPT.md)_

## Design notes

- Domain logic is pure and importable; `report`/`evaluate` modules are the only I/O edge, so tests exercise logic directly.
- Scenarios and records are data modules — new cases are data changes, not logic changes.
- No unnecessary comments; naming and structure carry the meaning (see team coding rules in the main workspace `AGENTS.md`).
