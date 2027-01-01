# HackOrbit 2027 Submission: Did the press start?

**Team:** Team Loopy
**Track:** Autonomous Agents / Tool Use and Recovery
**Problem:** An assistant must honour a last-minute colour change to a print order whose outcome is unknown (connection dropped). A blind retry can print 160 posters; waiting forever leaves the entrance bare.

## Our answer (verified)

Scenario-correct behaviour across 7 cases: 0 duplicate batches, 0 unnecessary interruptions. The agent polls the shop actively instead of waiting for pushed statuses, ignores out-of-order statuses by event time, never treats a cancel ACK as final or a stale index as proof of absence, and works backwards from the deadline: latest navy submit 09:02:46, escalation by 09:02:16 so the producer can still answer. A 'stop even if we miss the deadline' instruction changes the goal instead of the colour.

## Quickstart

```bash
pip install -r requirements.txt
python -m p01_press                 # full report with reasoning trace
python -m pytest tests/ -q    # test suite: all pass
```

## 60-second verification for judges

1. Run `python -m p01_press`: confirm the key lines: `DECISION: KEEP RED`, `IGNORE stale`, `ESCALATE`
2. Run `python -m pytest tests/ -q`: every test pins an exact expected answer from the problem statement.
3. Compare against the judging criteria below.

## Judging criteria → where we address them

- Duplicate batches / missed print chances / unnecessary interruptions across the three cases, plus behaviour when the shop stays silent.
- Executable mapping: every test in `tests/` pins an exact expected answer from the statement.

**Highlight:** Active polling plus backward scheduling: when the shop stays silent the agent escalates at the computed 09:02:16, not at the 09:03:00 deadline when nothing can be done. Out-of-order delivery is still discarded by event time.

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
