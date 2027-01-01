# HackOrbit 2027 Submission: Did the press start?

**Team:** Team Loopy
**Track:** Autonomous Agents / Tool Use and Recovery
**Problem:** An assistant must honour a last-minute colour change to a print order whose outcome is unknown (connection dropped). A blind retry can print 160 posters; waiting forever leaves the entrance bare.

## Our answer (verified)

Scenario-correct behaviour across 7 cases: 0 duplicate batches and 0 unnecessary interruptions. Active polling and event-time ordering recover dropped or stale statuses. Retries of one logical intent reuse its idempotency key and payload; a fresh intent ID is required for a deliberate new order, and payload reuse is rejected. Backward scheduling uses explicit simulation assumptions (14 s print lead, 30 s producer response, 10 s poll interval), not statement-supplied timings: latest navy submit 09:02:46 and escalation 09:02:16. A print start exactly at 09:03:00 counts as on-time; new orders at the close and navy submissions at 09:02:47 are rejected. A deadline-aligned poll protects the escalation window. REJECTED and CANCELLED remain distinct terminal states.

## Quickstart

```bash
pip install -r requirements.txt
python -m p01_press                 # full report with reasoning trace
python -m pytest tests/ -q    # test suite: all pass
```

## 60-second verification for judges

1. Run `python -m p01_press`: confirm the key lines: `TIMING ASSUMPTIONS`, `DECISION: KEEP RED`, `IGNORE stale`, `ESCALATE`, `idempotency-key`
2. Run `python -m pytest tests/ -q`: every test pins an exact expected answer from the problem statement.
3. Compare against the judging criteria below.

## Judging criteria → where we address them

- Duplicate batches / missed print chances / unnecessary interruptions across the three cases, plus behaviour when the shop stays silent.
- Executable mapping: every test in `tests/` pins an exact expected answer from the statement.

**Highlight:** Stable intent identity makes retries safe without suppressing deliberate new orders. One shared agent/shop policy enforces the queue and navy cutoffs; configurable timing assumptions have boundary and sensitivity tests, and a deadline-aligned poll escapes polling-phase delay.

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
- **Demo video:** _(add YouTube link after recording: see DEMO_SCRIPT.md)_

## Design notes

- Domain logic is pure and importable; `report`/`evaluate` modules are the only I/O edge, so tests exercise logic directly.
- Scenarios and records are data modules: new cases are data changes, not logic changes.
- No unnecessary comments; naming and structure carry the meaning (see team coding rules in the main workspace `AGENTS.md`).
