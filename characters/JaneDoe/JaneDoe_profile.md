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

Jane receives two monthly payroll deposits from Northstar Design Studio, pays rent at the beginning of each month, and transfers money to savings shortly after payday. She uses rideshare occasionally, buys coffee several times a month, shops at Whole Foods and Target, and orders household or personal items from Amazon. Taco Bell is a frequent convenience meal for her—usually after a late workday or when she does not want to cook.

She has four ordinary healthcare visits in 2026 plus a June wisdom-teeth episode. The routine visits are intentionally sparse and predictable; the dental extraction is the unusual one-time medical expense.

Her pattern is stable but not perfectly optimized: she is saving consistently, but convenience spending and recurring bills make it harder to see how much discretionary room she has each month.

## Housing and cost of living

- Monthly rent: **$1,500**
- Lease due date: **the 1st of each month**
- Recorded payment date: **the 3rd of each month**
- Fictional lateness rule: no grace period is assumed, so each payment is two days late.
- Monthly gross payroll fixture: **$8,100** across two fictional deposits
- Typical recurring utilities and services:
  - Duke Energy: about $110–$145
  - Spectrum Internet: $85
  - T-Mobile: $92
- Routine primary-care copay: $30
- Specialist copay: $50
- Wisdom-teeth extraction out-of-pocket amount: $400
- Dental follow-up copay: $30
- Planned savings transfer: **$450 per month**
- Typical groceries: approximately $350–$550 per month
- Typical shopping/household purchases: approximately $150–$300 per month
- Taco Bell: about **eight visits per month**, usually two per week, at approximately $9–$19 each
- Hyundai Elantra fuel: three fill-ups per month at about 12.4 gallons each; the fixture uses approximately $4.40/gallon, or **$54.56 per fill**.
- Typical rideshare and coffee: approximately $100–$200 per month

The fixture’s recurring baseline cost is therefore roughly **$1,900–$2,100 per month before groceries, transportation, shopping, dining, and savings**. Her exact monthly total must be calculated from the selected statement, not inferred from this narrative.

## Where Jane spends money

Her transaction descriptions represent these fictional habits:

- Oakview Apartments: housing/rent
- Whole Foods Market: groceries
- Target: household and everyday shopping
- Amazon: online household and personal purchases
- Taco Bell: frequent quick-service meals, generally about eight times per month
- Atrium Health Primary Care/Cardiology: routine medical visits and copays
- Charlotte Oral Surgery: June wisdom-teeth extraction and follow-up
- Circle K Fuel: three monthly fill-ups for Jane’s Hyundai Elantra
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

## October frequency profile

In the revised October fixture, Jane has:

- Two Amazon purchases per statement month.
- About eight Taco Bell purchases per statement month.
- Three Hyundai Elantra fuel fill-ups per statement month.
- One $1,500 rent payment on October 3.
- Two $4,050 payroll deposits from Northstar Design Studio.

## Healthcare frequency in 2026

- February 12: primary-care visit, **$30 copay**.
- April 18: specialist visit, **$50 copay**.
- June 12: wisdom-teeth extraction, **$400 fictional out-of-pocket dental expense**.
- June 26: post-extraction follow-up, **$30 copay**.
- October 16: annual physical, **$30 copay**.

That is **five healthcare encounters in 2026**, including the extraction and follow-up. The ordinary visit copays total $140; the complete healthcare fixture total is $540. These are fictional amounts for the Compass demo, not insurance guidance or a real provider’s pricing.

The fuel amount is a synthetic Charlotte-area assumption anchored to approximately $4.40 per gallon and a 12.4-gallon Hyundai Elantra tank. It is not a claim about a real receipt or a guaranteed local price.

## Rent timeliness in 2026

The 2026 fixture records one $1,500 rent payment on the 3rd of every month. With a fictional lease due date of the 1st and no grace period assumed, Jane was late **12 out of 12 months**, by two days each time. This is a modeling assumption for the demo; the statements do not contain landlord records, late fees, or an actual lease agreement.

### Fictional motive behind the late payments

In the character story, Jane delays rent because she waits for her first monthly payroll deposit to settle, checks that her balance is comfortable, and then manually releases the payment on the 3rd. She started doing this after an earlier month when an automatic payment nearly overdrew her account. The delay became a habit, and she assumes the apartment’s informal grace period makes the two-day gap harmless.

This motive is **worldbuilding, not evidence**. Compass may use it when narrating Jane’s fictional story, but it must not claim that a real user has this motive unless the user says so. From statement data alone, Compass can verify only the recurring payment date and amount.

## Fixture interpretation rules

- The 12 CSV files in `characters/JaneDoe/synthetic_data_dev3_jane_doe_boa_2026/csv/` are the importer-ready data.
- The 12 text files in `characters/JaneDoe/synthetic_data_dev3_jane_doe_boa_2026/statement_style/` are presentation-oriented statement renderings.
- Every amount is fictional and should be recalculated from the selected CSV by Compass.
- Do not combine these statements with the separate 20-statement October variant set; they are separate fixture families.
- Do not use the files as evidence about a real Bank of America product, customer, account, or fee schedule.

