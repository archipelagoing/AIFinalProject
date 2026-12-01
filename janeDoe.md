# Jane Doe — Fictional Worldbuilding Profile

This profile describes the fictional test persona used by the 2026 statement fixtures. It is not a real customer profile, and the Bank of America references are synthetic labels only.

## Identity and home

- Name: Jane Doe
- City: Charlotte, North Carolina
- Neighborhood: A fictional apartment community called Oakview Apartments
- Household: Jane lives alone and works as a mid-level designer at the fictional Northstar Design Studio.
- Account: Fictional checking account ending in `4821`; no real account or routing information exists.

Charlotte is a deliberate setting: it gives the story a plausible urban cost-of-living context and is associated with Bank of America’s corporate presence, but the statements are not connected to the bank or to any real person.

## What Jane does in 2026

Jane receives two monthly payroll deposits from Northstar Design Studio, pays rent at the beginning of each month, and transfers money to savings shortly after payday. She uses rideshare occasionally, buys coffee several times a month, shops at Whole Foods and Target, and orders household or personal items from Amazon.

Her pattern is stable but not perfectly optimized: she is saving consistently, but convenience spending and recurring bills make it harder to see how much discretionary room she has each month.

## Housing and cost of living

- Monthly rent: **$1,650**
- Rent date: **the 3rd of each month**
- Monthly gross payroll fixture: **$8,100** across two fictional deposits
- Typical recurring utilities and services:
  - Duke Energy: about $110–$145
  - Spectrum Internet: $85
  - T-Mobile: $92
- Planned savings transfer: **$450 per month**
- Typical groceries: approximately $350–$550 per month
- Typical shopping/household purchases: approximately $150–$300 per month
- Typical rideshare and coffee: approximately $100–$200 per month

The fixture’s recurring baseline cost is therefore roughly **$2,000–$2,200 per month before groceries, transportation, shopping, and savings**. Her exact monthly total must be calculated from the selected statement, not inferred from this narrative.

## Where Jane spends money

Her transaction descriptions represent these fictional habits:

- Oakview Apartments: housing/rent
- Whole Foods Market: groceries
- Target: household and everyday shopping
- Amazon: online household and personal purchases
- Uber: transportation and occasional convenience travel
- Blue Bottle Coffee: coffee purchases
- Bank of America ATM #001: cash withdrawals
- Duke Energy, Spectrum Internet, and T-Mobile: utilities and communication
- Transfer to Savings: deliberate savings behavior, not spending

The statements do not contain geographic merchant addresses, so Compass can identify merchant categories and spending patterns but cannot truthfully claim where Jane physically traveled beyond the transaction descriptions.

## How Compass can help Jane

Compass should help Jane understand her money without judging her:

1. **Monthly overview:** show income, spending, refunds, savings transfers, recurring bills, and coverage.
2. **Rent awareness:** identify the $1,650 payment on the 3rd and show how much room remains afterward.
3. **Category clarity:** separate groceries, shopping, transportation, coffee, utilities, rent, ATM withdrawals, and savings.
4. **Merchant evidence:** let Jane inspect the exact source rows behind an Amazon, Whole Foods, Uber, or coffee total.
5. **Trend comparison:** compare months to reveal whether convenience spending or utilities are rising.
6. **What If?:** model an explicit change, such as increasing savings or reducing rideshare spending, without presenting the scenario as a guaranteed forecast.
7. **Corrections:** let Jane fix a misclassified transaction while preserving the original statement data.
8. **Grounded chat:** answer questions such as “How much did I spend on groceries in March?” using deterministic tools and evidence.

## Fixture interpretation rules

- The 12 CSV files in `scripts/synthetic_data_dev3_jane_doe_boa_2026/csv/` are the importer-ready data.
- The 12 text files in `scripts/synthetic_data_dev3_jane_doe_boa_2026/statement_style/` are presentation-oriented statement renderings.
- Every amount is fictional and should be recalculated from the selected CSV by Compass.
- Do not combine these statements with the separate 20-statement October variant set; they are separate fixture families.
- Do not use the files as evidence about a real Bank of America product, customer, account, or fee schedule.

