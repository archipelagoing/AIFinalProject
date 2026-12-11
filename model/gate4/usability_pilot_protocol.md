# Gate 4 Usability Pilot — CMP-1126-D3-02

## Scope

Run 3–5 short sessions using only Compass’s fictional demo data. Do not collect names, contact information, real statements, account details, or identifying demographic information.

## Consent script

“This is a prototype usability session using fictional financial data. We are evaluating the interface, not you. You may skip any task or stop at any time. We will record only anonymized task outcomes and feedback. We will not collect real financial information. Do you consent to continue?”

Record only `consented: true/false` and an anonymous participant ID such as `P01`.

## Session tasks

1. Load the fictional demo and identify the selected statement month.
2. Ask Compass how much was spent on restaurants.
3. Open the answer’s evidence rows and explain what they show.
4. Open Wrapped and complete two rounds.
5. From a Wrapped card, hand off to Ask Compass and return to the same round.
6. Open What If? and describe what the projected result represents.
7. Find the coverage warning and explain what it means.

## Measures

Score each task:

- `completed`: 1 if completed without facilitator correction, otherwise 0.
- `comprehension`: 1–5 participant explanation of what happened.
- `uncertainty_understood`: 1–5 understanding that imported activity is not a bank-balance reconciliation.
- `comfort`: 1–5 reported comfort with the interaction and tone.
- `assistance_needed`: 0 none, 1 hint, 2 direct intervention.
- `observed_issue`: short factual description only.

Do not infer product-market fit, retention, financial behavior, or participant traits.

## Facilitator rules

- Use the same fictional demo and task order for every participant.
- Give the same neutral hint only after recording assistance needed.
- Do not explain the answer before recording the participant’s attempt.
- Do not ask for real financial experiences.

## Required output

Complete `model/gate4/usability_pilot_results.json` with anonymized rows and limitations. Keep consent records separate from task notes if the project later collects them.
