# Demo video script: Did the press start? (2-3 minutes)

Team Loopy · Track: Autonomous Agents / Tool Use and Recovery

## 0:00-0:20: Hook
Say: "An assistant must honour a last-minute colour change to a print order whose outcome is unknown (connection dropped). A blind retry can print 160 posters; waiting forever leaves the entrance bare. Our system's verified answer: zero duplicate batches across seven scenarios, with active polling and escalation computed backwards from the deadline."

## 0:20-1:00: Run the solution
On screen, in the repo root:
```
python -m p01_press
```
Point at these lines while they scroll: `DECISION: KEEP RED`, `IGNORE stale`, `ESCALATE`

## 1:00-1:40: The failure mode that matters
Say: "Active polling plus backward scheduling: when the shop stays silent the agent escalates at the computed 09:02:16, not at the 09:03:00 deadline when nothing can be done. Out-of-order delivery is still discarded by event time."
Show the relevant section of the report output.

## 1:40-2:20: Proof, not claims
```
python -m pytest tests/ -q
```
Say: "Every test pins an exact expected answer from the problem statement: all pass. The tests map one-to-one to the judging criteria: Duplicate batches / missed print chances / unnecessary interruptions across the three cases, plus behaviour when the shop stays silent."

## 2:20-2:40: Close
Show the README's 60-second verification section and the live demo URL.
Say: "Reproduce everything with two commands; links in the README."
