# HackOrbit 2027 Submission: Did the press start?

**Team:** Team Loopy
**Track:** Autonomous Agents / Tool Use and Recovery
**Problem:** An assistant must honour a last-minute colour change to a print order whose outcome is unknown (connection dropped). A blind retry can print 160 posters; waiting forever leaves the entrance bare.

## Verified answer

Scenario-correct behaviour across 7 cases: 0 duplicate batches and 0 unnecessary interruptions. Active polling and event-time ordering recover dropped or stale statuses. Retries of one logical intent reuse its idempotency key and payload; a fresh intent ID is required for a deliberate new order, and payload reuse is rejected. Backward scheduling uses explicit simulation assumptions (14 s print lead, 30 s producer response, 10 s poll interval), not statement-supplied timings: latest navy submit 09:02:46 and escalation 09:02:16. A print start exactly at 09:03:00 counts as on-time; new orders at the close and navy submissions at 09:02:47 are rejected. A deadline-aligned poll protects the escalation window. Raw producer messages use an injected, strictly validated interpretation adapter; deterministic recovery remains final and ambiguous input escalates. REJECTED and CANCELLED remain distinct terminal states.

## Run and verify

```bash
pip install -r requirements.txt
python -m p01_press
python -m pytest tests/ -q
```

Expected report markers: `TIMING ASSUMPTIONS`, `DECISION: KEEP RED`, `IGNORE stale`, `ESCALATE`, `idempotency-key`.
Tests pin exact statement answers and independent holdout/differential results.
See `CASES.md` for public JSON input, examples, and supported limits.

## Judging criteria

- Duplicate batches / missed print chances / unnecessary interruptions across the three cases, plus behaviour when the shop stays silent.

**Highlight:** Stable intent identity makes retries safe without suppressing deliberate new orders. One shared agent/shop policy enforces the queue and navy cutoffs; configurable timing assumptions have boundary and sensitivity tests, and a deadline-aligned poll escapes polling-phase delay. Controlled chat/history arms share one recovery policy; the offline interpreter is explicitly limited to known statement wordings.

## Required links

- **Repository:** https://github.com/Neelabhra08/hackorbit-p01-press-agent
- **Live project:** https://neelabhra08.github.io/hackorbit-p01-press-agent/
- **Demo video:** https://drive.google.com/file/d/1Ubis9r2NumcgCovuTtXCUSkn163TzwaO/view
