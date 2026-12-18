# CMP-1126-D3-02 — Anonymous usability session sheet

Use only the fictional Compass demo. Do not record names, contact details,
demographics, real statements, account information, or real financial stories.
Use participant IDs `P01`–`P05` only.

Consent: “This is a prototype usability session using fictional financial data.
We are evaluating the interface, not you. You may skip any task or stop at any
time. We record only anonymized task outcomes and feedback. We will not collect
real financial information.”

Scoring: `completed` is 1 when the task finishes without facilitator correction;
otherwise 0. Score `comprehension` from 1–5 based on the participant’s own
explanation. Score `assistance_needed` as 0 none, 1 neutral hint, or 2 direct
intervention. Record factual observations only.

Repeat this block for `P01` through `P05`:

```text
participant_id: P__
consented: true/false

Task 1 — Load fictional demo and identify the selected month
Task 2 — Ask how much was spent on restaurants
Task 3 — Open evidence rows and explain what they show
Task 4 — Open Wrapped and complete two rounds
Task 5 — Hand off from Wrapped to Ask Compass and return
Task 6 — Open What If? and explain the projection
Task 7 — Find and explain the coverage warning

For each task:
completed: 0/1
comprehension: 1-5
assistance_needed: 0/1/2
observed_issue:

comfort: 1-5
uncertainty_understood: 1-5
session_limitations:
```

Copy only anonymized results into `model/gate4/usability_pilot_results.json`.
Do not fill missing sessions with assumptions or fabricated participant scores.
