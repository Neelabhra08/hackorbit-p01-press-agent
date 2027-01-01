# Demo video script: Did the press start? (2-3 minutes)

Team Loopy · Track: Autonomous Agents / Tool Use and Recovery

## 0:00-0:20: Hook
Say: "An assistant must honour a last-minute colour change to a print order whose outcome is unknown (connection dropped). A blind retry can print 160 posters; waiting forever leaves the entrance bare. Our system's verified answer: safe idempotent retries, active polling, and backward-scheduled escalation, with zero duplicate batches across seven scenarios."

## 0:20-1:00: Run the solution
On screen, in the repo root:
```
python -m p01_press
```
Point at these lines while they scroll: `TIMING ASSUMPTIONS`, `DECISION: KEEP RED`, `IGNORE stale`, `ESCALATE`, `idempotency-key`

## 1:00-1:40: The failure mode that matters
Say: "Stable intent identity makes retries safe without suppressing deliberate new orders. One shared agent/shop policy enforces the queue and navy cutoffs; configurable timing assumptions have boundary and sensitivity tests, and a deadline-aligned poll escapes polling-phase delay. Controlled chat/history arms share one recovery policy; the offline interpreter is explicitly limited to known statement wordings."
Show the relevant section of the report output.

## 1:40-2:20: Proof, not claims
```
python -m pytest tests/ -q
```
Say: "Every test pins an exact expected answer from the problem statement: all pass. The tests map one-to-one to the judging criteria: Duplicate batches / missed print chances / unnecessary interruptions across the three cases, plus behaviour when the shop stays silent."

## 2:20-2:40: Close
Show the README's Run and verify section and the required links.
Say: "Reproduce the report and tests with the commands in the README."
