# Insight ranking ablation (CMP-1126-D2-03)

<!-- Written by scripts/ablation/run_ablation.py. Edit the script, not this file. -->

Each test switches off one ranking rule and ranks the same candidates for the same 21 month pairs (January 2025 to October 2026, fictional data).

## Result

- **Duplicate removal matters most.** Without it, an average month shows 2.29 pairs of cards telling the same story (worst month: 4.00).
- **The 3-transaction minimum matters in a few months.** Without it, 0.29 weak cards appear in an average month (worst month: 2.00), and the cards change in 5 of 21 months.
- **The effect of the weights is not settled.** Scoring by size alone changed the order in 8 of 21 months and the choice of cards in 0. This data has too few different stories to test the choice of cards (see Limitations).
- The production rules were not changed. Any change is a separate, reviewed decision.

## Numbers

Average month, with the worst month in brackets.

| Config | Duplicate pairs | Same-merchant repeats | Weak cards | Agreement with A | Cards shown | Months with different cards | Months reordered only |
|---|---|---|---|---|---|---|---|
| A: full rules | 0.00 (0.00) | 0.00 (0.00) | 0.00 (0.00) | 1.00 (1.00) | 4.43 (2.00) | 0 | 0 |
| B: no duplicate removal | 2.29 (4.00) | 2.00 (2.00) | 0.00 (0.00) | 0.44 (0.33) | 5.00 (5.00) | 21 | 0 |
| C: no evidence minimum | 0.00 (0.00) | 0.00 (0.00) | 0.29 (2.00) | 0.92 (0.40) | 4.71 (4.00) | 5 | 0 |
| D: size of change only | 0.00 (0.00) | 0.00 (0.00) | 0.00 (0.00) | 1.00 (1.00) | 4.43 (2.00) | 0 | 8 |

- **Duplicate pairs:** two cards that share at least 50% of their transactions.
- **Same-merchant repeats:** duplicate pairs made of a merchant card and a category card. The guide's version (one merchant on two cards) is always 0, because each merchant has only one candidate.
- **Weak cards:** cards backed by fewer than 3 transactions.
- **Agreement with A:** cards in common divided by all cards picked by either (1 = the same cards).
- **Cards shown:** at most 5. For this and for agreement, the worst month is the lowest.

## What each rule protects against

| Config | Changed from A | The rule protects against |
|---|---|---|
| A: full rules | nothing: weights 0.5 / 0.3 / 0.2, at least 3 transactions, duplicates removed at 50% overlap | - |
| B: no duplicate removal | duplicate removal off | the same story twice, such as a category and its main merchant |
| C: no evidence minimum | minimum 1 transaction | big swings that come from one or two purchases |
| D: size of change only | weights 1 / 0 / 0 | ignoring large percent changes and how much evidence there is |

## Charts

![Duplicate pairs per month](assets/ablation/duplicate_pairs.svg)

![Same-merchant repeats per month](assets/ablation/same_merchant_repeats.svg)

![Weak cards per month](assets/ablation/weak_cards.svg)

![Agreement with A (1 = same cards)](assets/ablation/agreement_with_a.svg)

![Cards shown per month](assets/ablation/cards_shown.svg)

## Limitations

- User relevance was not tested: Compass stores no relevance signal (no pins or dismissals), so there is nothing to switch off.
- This data cannot show whether the weights change which cards appear. After duplicates are removed, no month has more than 5 different stories, and there are 5 card slots, so every story is shown whatever its score.
- The data is fictional: 22 monthly statements, 21 month pairs, 4 categories with exactly one merchant each. Every merchant card therefore repeats its category card, so duplicates are more common than in real spending.
- The weights, the minimum of 3 transactions and the 50% overlap limit were set by hand. This compares them with one alternative each; it does not show they are the best values.
- The metrics describe the cards, not whether people find them useful. No users were asked.
- CSV import records no coverage, so every month pair carries the warning unverified_period.
- Averages have no confidence intervals yet; those are Gate 6 work (CMP-1128-D2-01).

## Reproduce

```sh
python scripts/ablation/run_ablation.py
python -m pytest -q tests/python/test_ablation.py
```

- Commit 69cf187283fa40b417dd5ea6a70c9ccab97a495c plus uncommitted changes
- Data SHA-256 fb6ae25808f12e7c09ca310c2e885439f1161c6d1940b405e52041723ba27d7f
- Python 3.14.8, Windows AMD64, 2026-12-17T03:42:55+00:00
