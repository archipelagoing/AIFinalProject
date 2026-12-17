# Independent recheck for Dev 1 (CMP-1128-D2-03)

<!-- Written by scripts/audit/run_audit.py. Edit the script, not this file. -->

Work out your own values before you open `final_audit.md`, `golden_demo.json` or the two `displayed_*.json` files. Those hold Dev 2's values and results.

1. Golden sources: `fixtures/synthetic_checking_2026_Jan-Jun.csv`, `fixtures/synthetic_savings_2026_Jan-Jun.csv` and the labels in `fixtures/synthetic_ground_truth.csv`. For the dashboard, use the cases and months inside `docs/data/*.json`, not their summaries.
2. Rules: net spending = expenses - refunds. Surplus = income - net spending. Transfers and unknown rows are left out. The average purchase ignores refunds and rounds half up.
3. Use June 2026 for steps 2 to 6. In Wrapped, enter $2,000.00 as the estimate. In step 4, change ATM CASH WITHDRAWAL (June 27, $80.00) to expense / Cash. In What If?, replace the rent with $1,475.00.
4. Charts: $0 is on the axis, labels are dollars, missing months are gaps, incomplete months are marked.

| # | Step | Screen | Element | Your golden value | Shown on screen | Match |
|---:|---|---|---|---|---|---|
| 1 | 1 load demo | Streamlit: Financial overview | Spending (Jan) | | | |
| 2 | 1 load demo | Streamlit: Financial overview | Purchases (Jan) | | | |
| 3 | 1 load demo | Streamlit: Financial overview | Refunds (Jan) | | | |
| 4 | 1 load demo | Streamlit: Financial overview | Net recorded cash flow (Jan) | | | |
| 5 | 1 load demo | Streamlit: Financial overview | average, gross and refunds (Jan) | | | |
| 6 | 1 load demo | Streamlit: Financial overview | items left out (Jan) | | | |
| 7 | 1 load demo | Streamlit: Financial overview | activity dates (Jan) | | | |
| 8 | 1 load demo | Streamlit: Financial overview | spending by merchant (Jan) | | | |
| 9 | 1 load demo | Streamlit: Financial overview | spending by category (Jan) | | | |
| 10 | 1 load demo | Streamlit: Financial X-Ray | headline (Jan) | | | |
| 11 | 1 load demo | Streamlit: Financial X-Ray | included rows (Jan) | | | |
| 12 | 1 load demo | Streamlit: Financial X-Ray | excluded rows (Jan) | | | |
| 13 | 1 load demo | Streamlit: Financial X-Ray | check line (Jan) | | | |
| 14 | 1 load demo | Streamlit: Financial X-Ray | coverage dates (Jan) | | | |
| 15 | 1 load demo | Streamlit: What If? fewer purchases | You'd save (Jan) | | | |
| 16 | 1 load demo | Streamlit: What If? fewer purchases | average used (Jan) | | | |
| 17 | 1 load demo | Streamlit: Spending trends | monthly chart: $0 on the axis (Jan) | | | |
| 18 | 1 load demo | Streamlit: Spending trends | monthly chart: axis labels (Jan) | | | |
| 19 | 1 load demo | Streamlit: Spending trends | monthly chart: empty values (Jan) | | | |
| 20 | 1 load demo | Streamlit: Spending trends | monthly chart: drawn values (Jan) | | | |
| 21 | 1 load demo | Streamlit: Spending trends | monthly chart: months not known to be complete (Jan) | | | |
| 22 | 1 load demo | Streamlit: Spending trends | monthly table with changes (Jan) | | | |
| 23 | 1 load demo | Streamlit: Spending trends | running total chart: $0 on the axis (Jan) | | | |
| 24 | 1 load demo | Streamlit: Spending trends | running total chart: axis labels (Jan) | | | |
| 25 | 1 load demo | Streamlit: Spending trends | running total chart: empty values (Jan) | | | |
| 26 | 1 load demo | Streamlit: Spending trends | running total chart: drawn values (Jan) | | | |
| 27 | 1 load demo | Streamlit: Spending trends | running total table (Jan) | | | |
| 28 | 1 load demo | Streamlit: Spending trends | month total sentence (Jan) | | | |
| 29 | 1 load demo | Streamlit: Monthly snapshot | Verified income (Jan) | | | |
| 30 | 1 load demo | Streamlit: Monthly snapshot | Net expenses (Jan) | | | |
| 31 | 1 load demo | Streamlit: Monthly snapshot | Verified surplus (Jan) | | | |
| 32 | 1 load demo | Streamlit: Monthly snapshot | net expenses formula (Jan) | | | |
| 33 | 1 load demo | Streamlit: Monthly snapshot | unresolved value (Jan) | | | |
| 34 | 1 load demo | Streamlit: Selected month's transactions | all rows (Jan) | | | |
| 35 | 1 load demo | Streamlit: What If? | Scenario baseline income (Jan) | | | |
| 36 | 1 load demo | Streamlit: What If? | Scenario baseline net expenses (Jan) | | | |
| 37 | 1 load demo | Streamlit: What If? | Scenario baseline surplus (Jan) | | | |
| 38 | 1 load demo | Streamlit: Guess the Damage | held back, coverage not recorded (Jan) | | | |
| 39 | 1 load demo | Streamlit: Wrapped cards | held back, coverage not recorded (Jan) | | | |
| 40 | 1 load demo | Streamlit: Money Awards | held back, coverage not recorded (Jan) | | | |
| 41 | 1 load demo | Streamlit: Every amount on the page | unknown or badly formatted amounts (Jan) | | | |
| 42 | 1 load demo | Streamlit: Financial overview | Spending (Feb) | | | |
| 43 | 1 load demo | Streamlit: Financial overview | Purchases (Feb) | | | |
| 44 | 1 load demo | Streamlit: Financial overview | Refunds (Feb) | | | |
| 45 | 1 load demo | Streamlit: Financial overview | Net recorded cash flow (Feb) | | | |
| 46 | 1 load demo | Streamlit: Financial overview | average, gross and refunds (Feb) | | | |
| 47 | 1 load demo | Streamlit: Financial overview | items left out (Feb) | | | |
| 48 | 1 load demo | Streamlit: Financial overview | activity dates (Feb) | | | |
| 49 | 1 load demo | Streamlit: Financial overview | spending by merchant (Feb) | | | |
| 50 | 1 load demo | Streamlit: Financial overview | spending by category (Feb) | | | |
| 51 | 1 load demo | Streamlit: Financial X-Ray | headline (Feb) | | | |
| 52 | 1 load demo | Streamlit: Financial X-Ray | included rows (Feb) | | | |
| 53 | 1 load demo | Streamlit: Financial X-Ray | excluded rows (Feb) | | | |
| 54 | 1 load demo | Streamlit: Financial X-Ray | check line (Feb) | | | |
| 55 | 1 load demo | Streamlit: Financial X-Ray | coverage dates (Feb) | | | |
| 56 | 1 load demo | Streamlit: What If? fewer purchases | You'd save (Feb) | | | |
| 57 | 1 load demo | Streamlit: What If? fewer purchases | average used (Feb) | | | |
| 58 | 1 load demo | Streamlit: Spending trends | monthly chart: $0 on the axis (Feb) | | | |
| 59 | 1 load demo | Streamlit: Spending trends | monthly chart: axis labels (Feb) | | | |
| 60 | 1 load demo | Streamlit: Spending trends | monthly chart: empty values (Feb) | | | |
| 61 | 1 load demo | Streamlit: Spending trends | monthly chart: drawn values (Feb) | | | |
| 62 | 1 load demo | Streamlit: Spending trends | monthly chart: months not known to be complete (Feb) | | | |
| 63 | 1 load demo | Streamlit: Spending trends | monthly table with changes (Feb) | | | |
| 64 | 1 load demo | Streamlit: Spending trends | running total chart: $0 on the axis (Feb) | | | |
| 65 | 1 load demo | Streamlit: Spending trends | running total chart: axis labels (Feb) | | | |
| 66 | 1 load demo | Streamlit: Spending trends | running total chart: empty values (Feb) | | | |
| 67 | 1 load demo | Streamlit: Spending trends | running total chart: drawn values (Feb) | | | |
| 68 | 1 load demo | Streamlit: Spending trends | running total table (Feb) | | | |
| 69 | 1 load demo | Streamlit: Spending trends | month total sentence (Feb) | | | |
| 70 | 1 load demo | Streamlit: Monthly snapshot | Verified income (Feb) | | | |
| 71 | 1 load demo | Streamlit: Monthly snapshot | Net expenses (Feb) | | | |
| 72 | 1 load demo | Streamlit: Monthly snapshot | Verified surplus (Feb) | | | |
| 73 | 1 load demo | Streamlit: Monthly snapshot | net expenses formula (Feb) | | | |
| 74 | 1 load demo | Streamlit: Monthly snapshot | unresolved value (Feb) | | | |
| 75 | 1 load demo | Streamlit: Selected month's transactions | all rows (Feb) | | | |
| 76 | 1 load demo | Streamlit: What If? | Scenario baseline income (Feb) | | | |
| 77 | 1 load demo | Streamlit: What If? | Scenario baseline net expenses (Feb) | | | |
| 78 | 1 load demo | Streamlit: What If? | Scenario baseline surplus (Feb) | | | |
| 79 | 1 load demo | Streamlit: Guess the Damage | held back, coverage not recorded (Feb) | | | |
| 80 | 1 load demo | Streamlit: Wrapped cards | held back, coverage not recorded (Feb) | | | |
| 81 | 1 load demo | Streamlit: Money Awards | held back, coverage not recorded (Feb) | | | |
| 82 | 1 load demo | Streamlit: Every amount on the page | unknown or badly formatted amounts (Feb) | | | |
| 83 | 1 load demo | Streamlit: Financial overview | Spending (Mar) | | | |
| 84 | 1 load demo | Streamlit: Financial overview | Purchases (Mar) | | | |
| 85 | 1 load demo | Streamlit: Financial overview | Refunds (Mar) | | | |
| 86 | 1 load demo | Streamlit: Financial overview | Net recorded cash flow (Mar) | | | |
| 87 | 1 load demo | Streamlit: Financial overview | average, gross and refunds (Mar) | | | |
| 88 | 1 load demo | Streamlit: Financial overview | items left out (Mar) | | | |
| 89 | 1 load demo | Streamlit: Financial overview | activity dates (Mar) | | | |
| 90 | 1 load demo | Streamlit: Financial overview | spending by merchant (Mar) | | | |
| 91 | 1 load demo | Streamlit: Financial overview | spending by category (Mar) | | | |
| 92 | 1 load demo | Streamlit: Financial X-Ray | headline (Mar) | | | |
| 93 | 1 load demo | Streamlit: Financial X-Ray | included rows (Mar) | | | |
| 94 | 1 load demo | Streamlit: Financial X-Ray | excluded rows (Mar) | | | |
| 95 | 1 load demo | Streamlit: Financial X-Ray | check line (Mar) | | | |
| 96 | 1 load demo | Streamlit: Financial X-Ray | coverage dates (Mar) | | | |
| 97 | 1 load demo | Streamlit: What If? fewer purchases | You'd save (Mar) | | | |
| 98 | 1 load demo | Streamlit: What If? fewer purchases | average used (Mar) | | | |
| 99 | 1 load demo | Streamlit: Spending trends | monthly chart: $0 on the axis (Mar) | | | |
| 100 | 1 load demo | Streamlit: Spending trends | monthly chart: axis labels (Mar) | | | |
| 101 | 1 load demo | Streamlit: Spending trends | monthly chart: empty values (Mar) | | | |
| 102 | 1 load demo | Streamlit: Spending trends | monthly chart: drawn values (Mar) | | | |
| 103 | 1 load demo | Streamlit: Spending trends | monthly chart: months not known to be complete (Mar) | | | |
| 104 | 1 load demo | Streamlit: Spending trends | monthly table with changes (Mar) | | | |
| 105 | 1 load demo | Streamlit: Spending trends | running total chart: $0 on the axis (Mar) | | | |
| 106 | 1 load demo | Streamlit: Spending trends | running total chart: axis labels (Mar) | | | |
| 107 | 1 load demo | Streamlit: Spending trends | running total chart: empty values (Mar) | | | |
| 108 | 1 load demo | Streamlit: Spending trends | running total chart: drawn values (Mar) | | | |
| 109 | 1 load demo | Streamlit: Spending trends | running total table (Mar) | | | |
| 110 | 1 load demo | Streamlit: Spending trends | month total sentence (Mar) | | | |
| 111 | 1 load demo | Streamlit: Monthly snapshot | Verified income (Mar) | | | |
| 112 | 1 load demo | Streamlit: Monthly snapshot | Net expenses (Mar) | | | |
| 113 | 1 load demo | Streamlit: Monthly snapshot | Verified surplus (Mar) | | | |
| 114 | 1 load demo | Streamlit: Monthly snapshot | net expenses formula (Mar) | | | |
| 115 | 1 load demo | Streamlit: Monthly snapshot | unresolved value (Mar) | | | |
| 116 | 1 load demo | Streamlit: Selected month's transactions | all rows (Mar) | | | |
| 117 | 1 load demo | Streamlit: What If? | Scenario baseline income (Mar) | | | |
| 118 | 1 load demo | Streamlit: What If? | Scenario baseline net expenses (Mar) | | | |
| 119 | 1 load demo | Streamlit: What If? | Scenario baseline surplus (Mar) | | | |
| 120 | 1 load demo | Streamlit: Guess the Damage | held back, coverage not recorded (Mar) | | | |
| 121 | 1 load demo | Streamlit: Wrapped cards | held back, coverage not recorded (Mar) | | | |
| 122 | 1 load demo | Streamlit: Money Awards | held back, coverage not recorded (Mar) | | | |
| 123 | 1 load demo | Streamlit: Every amount on the page | unknown or badly formatted amounts (Mar) | | | |
| 124 | 1 load demo | Streamlit: Financial overview | Spending (Apr) | | | |
| 125 | 1 load demo | Streamlit: Financial overview | Purchases (Apr) | | | |
| 126 | 1 load demo | Streamlit: Financial overview | Refunds (Apr) | | | |
| 127 | 1 load demo | Streamlit: Financial overview | Net recorded cash flow (Apr) | | | |
| 128 | 1 load demo | Streamlit: Financial overview | average, gross and refunds (Apr) | | | |
| 129 | 1 load demo | Streamlit: Financial overview | items left out (Apr) | | | |
| 130 | 1 load demo | Streamlit: Financial overview | activity dates (Apr) | | | |
| 131 | 1 load demo | Streamlit: Financial overview | spending by merchant (Apr) | | | |
| 132 | 1 load demo | Streamlit: Financial overview | spending by category (Apr) | | | |
| 133 | 1 load demo | Streamlit: Financial X-Ray | headline (Apr) | | | |
| 134 | 1 load demo | Streamlit: Financial X-Ray | included rows (Apr) | | | |
| 135 | 1 load demo | Streamlit: Financial X-Ray | excluded rows (Apr) | | | |
| 136 | 1 load demo | Streamlit: Financial X-Ray | check line (Apr) | | | |
| 137 | 1 load demo | Streamlit: Financial X-Ray | coverage dates (Apr) | | | |
| 138 | 1 load demo | Streamlit: What If? fewer purchases | You'd save (Apr) | | | |
| 139 | 1 load demo | Streamlit: What If? fewer purchases | average used (Apr) | | | |
| 140 | 1 load demo | Streamlit: Spending trends | monthly chart: $0 on the axis (Apr) | | | |
| 141 | 1 load demo | Streamlit: Spending trends | monthly chart: axis labels (Apr) | | | |
| 142 | 1 load demo | Streamlit: Spending trends | monthly chart: empty values (Apr) | | | |
| 143 | 1 load demo | Streamlit: Spending trends | monthly chart: drawn values (Apr) | | | |
| 144 | 1 load demo | Streamlit: Spending trends | monthly chart: months not known to be complete (Apr) | | | |
| 145 | 1 load demo | Streamlit: Spending trends | monthly table with changes (Apr) | | | |
| 146 | 1 load demo | Streamlit: Spending trends | running total chart: $0 on the axis (Apr) | | | |
| 147 | 1 load demo | Streamlit: Spending trends | running total chart: axis labels (Apr) | | | |
| 148 | 1 load demo | Streamlit: Spending trends | running total chart: empty values (Apr) | | | |
| 149 | 1 load demo | Streamlit: Spending trends | running total chart: drawn values (Apr) | | | |
| 150 | 1 load demo | Streamlit: Spending trends | running total table (Apr) | | | |
| 151 | 1 load demo | Streamlit: Spending trends | month total sentence (Apr) | | | |
| 152 | 1 load demo | Streamlit: Monthly snapshot | Verified income (Apr) | | | |
| 153 | 1 load demo | Streamlit: Monthly snapshot | Net expenses (Apr) | | | |
| 154 | 1 load demo | Streamlit: Monthly snapshot | Verified surplus (Apr) | | | |
| 155 | 1 load demo | Streamlit: Monthly snapshot | net expenses formula (Apr) | | | |
| 156 | 1 load demo | Streamlit: Monthly snapshot | unresolved value (Apr) | | | |
| 157 | 1 load demo | Streamlit: Selected month's transactions | all rows (Apr) | | | |
| 158 | 1 load demo | Streamlit: What If? | Scenario baseline income (Apr) | | | |
| 159 | 1 load demo | Streamlit: What If? | Scenario baseline net expenses (Apr) | | | |
| 160 | 1 load demo | Streamlit: What If? | Scenario baseline surplus (Apr) | | | |
| 161 | 1 load demo | Streamlit: Guess the Damage | held back, coverage not recorded (Apr) | | | |
| 162 | 1 load demo | Streamlit: Wrapped cards | held back, coverage not recorded (Apr) | | | |
| 163 | 1 load demo | Streamlit: Money Awards | held back, coverage not recorded (Apr) | | | |
| 164 | 1 load demo | Streamlit: Every amount on the page | unknown or badly formatted amounts (Apr) | | | |
| 165 | 1 load demo | Streamlit: Financial overview | Spending (May) | | | |
| 166 | 1 load demo | Streamlit: Financial overview | Purchases (May) | | | |
| 167 | 1 load demo | Streamlit: Financial overview | Refunds (May) | | | |
| 168 | 1 load demo | Streamlit: Financial overview | Net recorded cash flow (May) | | | |
| 169 | 1 load demo | Streamlit: Financial overview | average, gross and refunds (May) | | | |
| 170 | 1 load demo | Streamlit: Financial overview | items left out (May) | | | |
| 171 | 1 load demo | Streamlit: Financial overview | activity dates (May) | | | |
| 172 | 1 load demo | Streamlit: Financial overview | spending by merchant (May) | | | |
| 173 | 1 load demo | Streamlit: Financial overview | spending by category (May) | | | |
| 174 | 1 load demo | Streamlit: Financial X-Ray | headline (May) | | | |
| 175 | 1 load demo | Streamlit: Financial X-Ray | included rows (May) | | | |
| 176 | 1 load demo | Streamlit: Financial X-Ray | excluded rows (May) | | | |
| 177 | 1 load demo | Streamlit: Financial X-Ray | check line (May) | | | |
| 178 | 1 load demo | Streamlit: Financial X-Ray | coverage dates (May) | | | |
| 179 | 1 load demo | Streamlit: What If? fewer purchases | You'd save (May) | | | |
| 180 | 1 load demo | Streamlit: What If? fewer purchases | average used (May) | | | |
| 181 | 1 load demo | Streamlit: Spending trends | monthly chart: $0 on the axis (May) | | | |
| 182 | 1 load demo | Streamlit: Spending trends | monthly chart: axis labels (May) | | | |
| 183 | 1 load demo | Streamlit: Spending trends | monthly chart: empty values (May) | | | |
| 184 | 1 load demo | Streamlit: Spending trends | monthly chart: drawn values (May) | | | |
| 185 | 1 load demo | Streamlit: Spending trends | monthly chart: months not known to be complete (May) | | | |
| 186 | 1 load demo | Streamlit: Spending trends | monthly table with changes (May) | | | |
| 187 | 1 load demo | Streamlit: Spending trends | running total chart: $0 on the axis (May) | | | |
| 188 | 1 load demo | Streamlit: Spending trends | running total chart: axis labels (May) | | | |
| 189 | 1 load demo | Streamlit: Spending trends | running total chart: empty values (May) | | | |
| 190 | 1 load demo | Streamlit: Spending trends | running total chart: drawn values (May) | | | |
| 191 | 1 load demo | Streamlit: Spending trends | running total table (May) | | | |
| 192 | 1 load demo | Streamlit: Spending trends | month total sentence (May) | | | |
| 193 | 1 load demo | Streamlit: Monthly snapshot | Verified income (May) | | | |
| 194 | 1 load demo | Streamlit: Monthly snapshot | Net expenses (May) | | | |
| 195 | 1 load demo | Streamlit: Monthly snapshot | Verified surplus (May) | | | |
| 196 | 1 load demo | Streamlit: Monthly snapshot | net expenses formula (May) | | | |
| 197 | 1 load demo | Streamlit: Monthly snapshot | unresolved value (May) | | | |
| 198 | 1 load demo | Streamlit: Selected month's transactions | all rows (May) | | | |
| 199 | 1 load demo | Streamlit: What If? | Scenario baseline income (May) | | | |
| 200 | 1 load demo | Streamlit: What If? | Scenario baseline net expenses (May) | | | |
| 201 | 1 load demo | Streamlit: What If? | Scenario baseline surplus (May) | | | |
| 202 | 1 load demo | Streamlit: Guess the Damage | held back, coverage not recorded (May) | | | |
| 203 | 1 load demo | Streamlit: Wrapped cards | held back, coverage not recorded (May) | | | |
| 204 | 1 load demo | Streamlit: Money Awards | held back, coverage not recorded (May) | | | |
| 205 | 1 load demo | Streamlit: Every amount on the page | unknown or badly formatted amounts (May) | | | |
| 206 | 1 load demo | Streamlit: Financial overview | Spending (Jun) | | | |
| 207 | 1 load demo | Streamlit: Financial overview | Purchases (Jun) | | | |
| 208 | 1 load demo | Streamlit: Financial overview | Refunds (Jun) | | | |
| 209 | 1 load demo | Streamlit: Financial overview | Net recorded cash flow (Jun) | | | |
| 210 | 1 load demo | Streamlit: Financial overview | average, gross and refunds (Jun) | | | |
| 211 | 1 load demo | Streamlit: Financial overview | items left out (Jun) | | | |
| 212 | 1 load demo | Streamlit: Financial overview | activity dates (Jun) | | | |
| 213 | 1 load demo | Streamlit: Financial overview | spending by merchant (Jun) | | | |
| 214 | 1 load demo | Streamlit: Financial overview | spending by category (Jun) | | | |
| 215 | 1 load demo | Streamlit: Financial X-Ray | headline (Jun) | | | |
| 216 | 1 load demo | Streamlit: Financial X-Ray | included rows (Jun) | | | |
| 217 | 1 load demo | Streamlit: Financial X-Ray | excluded rows (Jun) | | | |
| 218 | 1 load demo | Streamlit: Financial X-Ray | check line (Jun) | | | |
| 219 | 1 load demo | Streamlit: Financial X-Ray | coverage dates (Jun) | | | |
| 220 | 1 load demo | Streamlit: What If? fewer purchases | You'd save (Jun) | | | |
| 221 | 1 load demo | Streamlit: What If? fewer purchases | average used (Jun) | | | |
| 222 | 1 load demo | Streamlit: Spending trends | monthly chart: $0 on the axis (Jun) | | | |
| 223 | 1 load demo | Streamlit: Spending trends | monthly chart: axis labels (Jun) | | | |
| 224 | 1 load demo | Streamlit: Spending trends | monthly chart: empty values (Jun) | | | |
| 225 | 1 load demo | Streamlit: Spending trends | monthly chart: drawn values (Jun) | | | |
| 226 | 1 load demo | Streamlit: Spending trends | monthly chart: months not known to be complete (Jun) | | | |
| 227 | 1 load demo | Streamlit: Spending trends | monthly table with changes (Jun) | | | |
| 228 | 1 load demo | Streamlit: Spending trends | running total chart: $0 on the axis (Jun) | | | |
| 229 | 1 load demo | Streamlit: Spending trends | running total chart: axis labels (Jun) | | | |
| 230 | 1 load demo | Streamlit: Spending trends | running total chart: empty values (Jun) | | | |
| 231 | 1 load demo | Streamlit: Spending trends | running total chart: drawn values (Jun) | | | |
| 232 | 1 load demo | Streamlit: Spending trends | running total table (Jun) | | | |
| 233 | 1 load demo | Streamlit: Spending trends | month total sentence (Jun) | | | |
| 234 | 1 load demo | Streamlit: Monthly snapshot | Verified income (Jun) | | | |
| 235 | 1 load demo | Streamlit: Monthly snapshot | Net expenses (Jun) | | | |
| 236 | 1 load demo | Streamlit: Monthly snapshot | Verified surplus (Jun) | | | |
| 237 | 1 load demo | Streamlit: Monthly snapshot | net expenses formula (Jun) | | | |
| 238 | 1 load demo | Streamlit: Monthly snapshot | unresolved value (Jun) | | | |
| 239 | 1 load demo | Streamlit: Selected month's transactions | all rows (Jun) | | | |
| 240 | 1 load demo | Streamlit: What If? | Scenario baseline income (Jun) | | | |
| 241 | 1 load demo | Streamlit: What If? | Scenario baseline net expenses (Jun) | | | |
| 242 | 1 load demo | Streamlit: What If? | Scenario baseline surplus (Jun) | | | |
| 243 | 1 load demo | Streamlit: Guess the Damage | held back, coverage not recorded (Jun) | | | |
| 244 | 1 load demo | Streamlit: Wrapped cards | held back, coverage not recorded (Jun) | | | |
| 245 | 1 load demo | Streamlit: Money Awards | held back, coverage not recorded (Jun) | | | |
| 246 | 1 load demo | Streamlit: Every amount on the page | unknown or badly formatted amounts (Jun) | | | |
| 247 | 4 after correction | Streamlit: Financial overview | Spending (Jun) | | | |
| 248 | 4 after correction | Streamlit: Financial overview | Purchases (Jun) | | | |
| 249 | 4 after correction | Streamlit: Financial overview | Refunds (Jun) | | | |
| 250 | 4 after correction | Streamlit: Financial overview | Net recorded cash flow (Jun) | | | |
| 251 | 4 after correction | Streamlit: Financial overview | average, gross and refunds (Jun) | | | |
| 252 | 4 after correction | Streamlit: Financial overview | items left out (Jun) | | | |
| 253 | 4 after correction | Streamlit: Financial overview | activity dates (Jun) | | | |
| 254 | 4 after correction | Streamlit: Financial overview | spending by merchant (Jun) | | | |
| 255 | 4 after correction | Streamlit: Financial overview | spending by category (Jun) | | | |
| 256 | 4 after correction | Streamlit: Financial X-Ray | headline (Jun) | | | |
| 257 | 4 after correction | Streamlit: Financial X-Ray | included rows (Jun) | | | |
| 258 | 4 after correction | Streamlit: Financial X-Ray | excluded rows (Jun) | | | |
| 259 | 4 after correction | Streamlit: Financial X-Ray | check line (Jun) | | | |
| 260 | 4 after correction | Streamlit: Financial X-Ray | coverage dates (Jun) | | | |
| 261 | 4 after correction | Streamlit: What If? fewer purchases | You'd save (Jun) | | | |
| 262 | 4 after correction | Streamlit: What If? fewer purchases | average used (Jun) | | | |
| 263 | 4 after correction | Streamlit: Spending trends | monthly chart: $0 on the axis (Jun) | | | |
| 264 | 4 after correction | Streamlit: Spending trends | monthly chart: axis labels (Jun) | | | |
| 265 | 4 after correction | Streamlit: Spending trends | monthly chart: empty values (Jun) | | | |
| 266 | 4 after correction | Streamlit: Spending trends | monthly chart: drawn values (Jun) | | | |
| 267 | 4 after correction | Streamlit: Spending trends | monthly chart: months not known to be complete (Jun) | | | |
| 268 | 4 after correction | Streamlit: Spending trends | monthly table with changes (Jun) | | | |
| 269 | 4 after correction | Streamlit: Spending trends | running total chart: $0 on the axis (Jun) | | | |
| 270 | 4 after correction | Streamlit: Spending trends | running total chart: axis labels (Jun) | | | |
| 271 | 4 after correction | Streamlit: Spending trends | running total chart: empty values (Jun) | | | |
| 272 | 4 after correction | Streamlit: Spending trends | running total chart: drawn values (Jun) | | | |
| 273 | 4 after correction | Streamlit: Spending trends | running total table (Jun) | | | |
| 274 | 4 after correction | Streamlit: Spending trends | month total sentence (Jun) | | | |
| 275 | 4 after correction | Streamlit: Monthly snapshot | Verified income (Jun) | | | |
| 276 | 4 after correction | Streamlit: Monthly snapshot | Net expenses (Jun) | | | |
| 277 | 4 after correction | Streamlit: Monthly snapshot | Verified surplus (Jun) | | | |
| 278 | 4 after correction | Streamlit: Monthly snapshot | net expenses formula (Jun) | | | |
| 279 | 4 after correction | Streamlit: Monthly snapshot | unresolved value (Jun) | | | |
| 280 | 4 after correction | Streamlit: Selected month's transactions | all rows (Jun) | | | |
| 281 | 4 after correction | Streamlit: What If? | Scenario baseline income (Jun) | | | |
| 282 | 4 after correction | Streamlit: What If? | Scenario baseline net expenses (Jun) | | | |
| 283 | 4 after correction | Streamlit: What If? | Scenario baseline surplus (Jun) | | | |
| 284 | 4 after correction | Streamlit: Guess the Damage | held back, coverage not recorded (Jun) | | | |
| 285 | 4 after correction | Streamlit: Wrapped cards | held back, coverage not recorded (Jun) | | | |
| 286 | 4 after correction | Streamlit: Money Awards | held back, coverage not recorded (Jun) | | | |
| 287 | 4 after correction | Streamlit: Ask Compass | What was my income in June 2026? (Jun) | | | |
| 288 | 4 after correction | Streamlit: Ask Compass | What were my expenses in June 2026? (Jun) | | | |
| 289 | 4 after correction | Streamlit: Ask Compass | chart for "What were my expenses in June 2026?": $0 on the axis (Jun) | | | |
| 290 | 4 after correction | Streamlit: Ask Compass | chart for "What were my expenses in June 2026?": axis labels (Jun) | | | |
| 291 | 4 after correction | Streamlit: Ask Compass | chart for "What were my expenses in June 2026?": empty values (Jun) | | | |
| 292 | 4 after correction | Streamlit: Ask Compass | chart for "What were my expenses in June 2026?": drawn values (Jun) | | | |
| 293 | 4 after correction | Streamlit: Ask Compass | How much did I spend on Groceries in June 2026? (Jun) | | | |
| 294 | 4 after correction | Streamlit: Ask Compass | chart for "How much did I spend on Groceries in June 2026?": $0 on the axis (Jun) | | | |
| 295 | 4 after correction | Streamlit: Ask Compass | chart for "How much did I spend on Groceries in June 2026?": axis labels (Jun) | | | |
| 296 | 4 after correction | Streamlit: Ask Compass | chart for "How much did I spend on Groceries in June 2026?": empty values (Jun) | | | |
| 297 | 4 after correction | Streamlit: Ask Compass | chart for "How much did I spend on Groceries in June 2026?": drawn values (Jun) | | | |
| 298 | 4 after correction | Streamlit: Ask Compass | Show my top 5 expenses in June 2026 (Jun) | | | |
| 299 | 4 after correction | Streamlit: Ask Compass | What was my largest expense in June 2026? (Jun) | | | |
| 300 | 4 after correction | Streamlit: Ask Compass | What was my surplus in June 2026? (Jun) | | | |
| 301 | 4 after correction | Streamlit: Every amount on the page | unknown or badly formatted amounts (Jun) | | | |
| 302 | 3 evidence | Streamlit: Ask Compass | What was my income in June 2026? (Jun) | | | |
| 303 | 3 evidence | Streamlit: Ask Compass | What were my expenses in June 2026? (Jun) | | | |
| 304 | 3 evidence | Streamlit: Ask Compass | chart for "What were my expenses in June 2026?": $0 on the axis (Jun) | | | |
| 305 | 3 evidence | Streamlit: Ask Compass | chart for "What were my expenses in June 2026?": axis labels (Jun) | | | |
| 306 | 3 evidence | Streamlit: Ask Compass | chart for "What were my expenses in June 2026?": empty values (Jun) | | | |
| 307 | 3 evidence | Streamlit: Ask Compass | chart for "What were my expenses in June 2026?": drawn values (Jun) | | | |
| 308 | 3 evidence | Streamlit: Ask Compass | How much did I spend on Groceries in June 2026? (Jun) | | | |
| 309 | 3 evidence | Streamlit: Ask Compass | chart for "How much did I spend on Groceries in June 2026?": $0 on the axis (Jun) | | | |
| 310 | 3 evidence | Streamlit: Ask Compass | chart for "How much did I spend on Groceries in June 2026?": axis labels (Jun) | | | |
| 311 | 3 evidence | Streamlit: Ask Compass | chart for "How much did I spend on Groceries in June 2026?": empty values (Jun) | | | |
| 312 | 3 evidence | Streamlit: Ask Compass | chart for "How much did I spend on Groceries in June 2026?": drawn values (Jun) | | | |
| 313 | 3 evidence | Streamlit: Ask Compass | Show my top 5 expenses in June 2026 (Jun) | | | |
| 314 | 3 evidence | Streamlit: Ask Compass | What was my largest expense in June 2026? (Jun) | | | |
| 315 | 3 evidence | Streamlit: Ask Compass | What was my surplus in June 2026? (Jun) | | | |
| 316 | 3 evidence | Streamlit: Every amount on the page | unknown or badly formatted amounts (Jun) | | | |
| 317 | 2 Wrapped | Streamlit: Wrapped | Classified income (Jun) | | | |
| 318 | 2 Wrapped | Streamlit: Wrapped | Classified net expenses (Jun) | | | |
| 319 | 2 Wrapped | Streamlit: Wrapped | Classified surplus (Jun) | | | |
| 320 | 2 Wrapped | Streamlit: Wrapped | estimate chart: $0 on the axis (Jun) | | | |
| 321 | 2 Wrapped | Streamlit: Wrapped | estimate chart: axis labels (Jun) | | | |
| 322 | 2 Wrapped | Streamlit: Wrapped | estimate chart: empty values (Jun) | | | |
| 323 | 2 Wrapped | Streamlit: Wrapped | estimate chart: drawn values (Jun) | | | |
| 324 | 2 Wrapped | Streamlit: Wrapped | estimate table (Jun) | | | |
| 325 | 2 Wrapped | Streamlit: Wrapped | income sources (Jun) | | | |
| 326 | 2 Wrapped | Streamlit: Wrapped | category award (Jun) | | | |
| 327 | 2 Wrapped | Streamlit: Wrapped | Largest classified expense outflow (Jun) | | | |
| 328 | 2 Wrapped | Streamlit: Wrapped | daily totals (Jun) | | | |
| 329 | 2 Wrapped | Streamlit: Wrapped | row counts (Jun) | | | |
| 330 | 2 Wrapped | Streamlit: Every amount on the page | unknown or badly formatted amounts (Jun) | | | |
| 331 | 5 Wrapped again | Streamlit: Wrapped | Classified income (Jun) | | | |
| 332 | 5 Wrapped again | Streamlit: Wrapped | Classified net expenses (Jun) | | | |
| 333 | 5 Wrapped again | Streamlit: Wrapped | Classified surplus (Jun) | | | |
| 334 | 5 Wrapped again | Streamlit: Wrapped | estimate chart: $0 on the axis (Jun) | | | |
| 335 | 5 Wrapped again | Streamlit: Wrapped | estimate chart: axis labels (Jun) | | | |
| 336 | 5 Wrapped again | Streamlit: Wrapped | estimate chart: empty values (Jun) | | | |
| 337 | 5 Wrapped again | Streamlit: Wrapped | estimate chart: drawn values (Jun) | | | |
| 338 | 5 Wrapped again | Streamlit: Wrapped | estimate table (Jun) | | | |
| 339 | 5 Wrapped again | Streamlit: Wrapped | income sources (Jun) | | | |
| 340 | 5 Wrapped again | Streamlit: Wrapped | category award (Jun) | | | |
| 341 | 5 Wrapped again | Streamlit: Wrapped | Largest classified expense outflow (Jun) | | | |
| 342 | 5 Wrapped again | Streamlit: Wrapped | daily totals (Jun) | | | |
| 343 | 5 Wrapped again | Streamlit: Wrapped | row counts (Jun) | | | |
| 344 | 5 Wrapped again | Streamlit: Every amount on the page | unknown or badly formatted amounts (Jun) | | | |
| 345 | 6 What If? | Streamlit: What If? | rent delta (Jun) | | | |
| 346 | 6 What If? | Streamlit: What If? | Projected monthly surplus (Jun) | | | |
| 347 | 6 What If? | Streamlit: What If? | difference from baseline (Jun) | | | |
| 348 | 6 What If? | Streamlit: What If? | Six-month static extrapolation (Jun) | | | |
| 349 | 6 What If? | Streamlit: Every amount on the page | unknown or badly formatted amounts (Jun) | | | |
| 350 | 1 load demo | Public demo: Overview | Verified income (Jan) | | | |
| 351 | 1 load demo | Public demo: Overview | Net expenses (Jan) | | | |
| 352 | 1 load demo | Public demo: Overview | Verified surplus (Jan) | | | |
| 353 | 1 load demo | Public demo: Where it went | Net spending (Jan) | | | |
| 354 | 1 load demo | Public demo: Where it went | category list (Jan) | | | |
| 355 | 1 load demo | Public demo: Where it went | ring segments (Jan) | | | |
| 356 | 1 load demo | Public demo: Surplus bars | amounts (Jan) | | | |
| 357 | 1 load demo | Public demo: Surplus bars | length and direction from $0 (Jan) | | | |
| 358 | 1 load demo | Public demo: Surplus bars | missing months (Jan) | | | |
| 359 | 1 load demo | Public demo: Overview | transfers left out (Jan) | | | |
| 360 | 1 load demo | Public demo: Overview | activity dates (Jan) | | | |
| 361 | 1 load demo | Public demo: Every amount on the page | unknown or badly formatted amounts (Jan) | | | |
| 362 | 1 load demo | Public demo: Overview | Verified income (Feb) | | | |
| 363 | 1 load demo | Public demo: Overview | Net expenses (Feb) | | | |
| 364 | 1 load demo | Public demo: Overview | Verified surplus (Feb) | | | |
| 365 | 1 load demo | Public demo: Where it went | Net spending (Feb) | | | |
| 366 | 1 load demo | Public demo: Where it went | category list (Feb) | | | |
| 367 | 1 load demo | Public demo: Where it went | ring segments (Feb) | | | |
| 368 | 1 load demo | Public demo: Surplus bars | amounts (Feb) | | | |
| 369 | 1 load demo | Public demo: Surplus bars | length and direction from $0 (Feb) | | | |
| 370 | 1 load demo | Public demo: Surplus bars | missing months (Feb) | | | |
| 371 | 1 load demo | Public demo: Overview | transfers left out (Feb) | | | |
| 372 | 1 load demo | Public demo: Overview | activity dates (Feb) | | | |
| 373 | 1 load demo | Public demo: Every amount on the page | unknown or badly formatted amounts (Feb) | | | |
| 374 | 1 load demo | Public demo: Overview | Verified income (Mar) | | | |
| 375 | 1 load demo | Public demo: Overview | Net expenses (Mar) | | | |
| 376 | 1 load demo | Public demo: Overview | Verified surplus (Mar) | | | |
| 377 | 1 load demo | Public demo: Where it went | Net spending (Mar) | | | |
| 378 | 1 load demo | Public demo: Where it went | category list (Mar) | | | |
| 379 | 1 load demo | Public demo: Where it went | ring segments (Mar) | | | |
| 380 | 1 load demo | Public demo: Surplus bars | amounts (Mar) | | | |
| 381 | 1 load demo | Public demo: Surplus bars | length and direction from $0 (Mar) | | | |
| 382 | 1 load demo | Public demo: Surplus bars | missing months (Mar) | | | |
| 383 | 1 load demo | Public demo: Overview | transfers left out (Mar) | | | |
| 384 | 1 load demo | Public demo: Overview | activity dates (Mar) | | | |
| 385 | 1 load demo | Public demo: Every amount on the page | unknown or badly formatted amounts (Mar) | | | |
| 386 | 1 load demo | Public demo: Overview | Verified income (Apr) | | | |
| 387 | 1 load demo | Public demo: Overview | Net expenses (Apr) | | | |
| 388 | 1 load demo | Public demo: Overview | Verified surplus (Apr) | | | |
| 389 | 1 load demo | Public demo: Where it went | Net spending (Apr) | | | |
| 390 | 1 load demo | Public demo: Where it went | category list (Apr) | | | |
| 391 | 1 load demo | Public demo: Where it went | ring segments (Apr) | | | |
| 392 | 1 load demo | Public demo: Surplus bars | amounts (Apr) | | | |
| 393 | 1 load demo | Public demo: Surplus bars | length and direction from $0 (Apr) | | | |
| 394 | 1 load demo | Public demo: Surplus bars | missing months (Apr) | | | |
| 395 | 1 load demo | Public demo: Overview | transfers left out (Apr) | | | |
| 396 | 1 load demo | Public demo: Overview | activity dates (Apr) | | | |
| 397 | 1 load demo | Public demo: Every amount on the page | unknown or badly formatted amounts (Apr) | | | |
| 398 | 1 load demo | Public demo: Overview | Verified income (May) | | | |
| 399 | 1 load demo | Public demo: Overview | Net expenses (May) | | | |
| 400 | 1 load demo | Public demo: Overview | Verified surplus (May) | | | |
| 401 | 1 load demo | Public demo: Where it went | Net spending (May) | | | |
| 402 | 1 load demo | Public demo: Where it went | category list (May) | | | |
| 403 | 1 load demo | Public demo: Where it went | ring segments (May) | | | |
| 404 | 1 load demo | Public demo: Surplus bars | amounts (May) | | | |
| 405 | 1 load demo | Public demo: Surplus bars | length and direction from $0 (May) | | | |
| 406 | 1 load demo | Public demo: Surplus bars | missing months (May) | | | |
| 407 | 1 load demo | Public demo: Overview | transfers left out (May) | | | |
| 408 | 1 load demo | Public demo: Overview | activity dates (May) | | | |
| 409 | 1 load demo | Public demo: Every amount on the page | unknown or badly formatted amounts (May) | | | |
| 410 | 1 load demo | Public demo: Overview | Verified income (Jun) | | | |
| 411 | 1 load demo | Public demo: Overview | Net expenses (Jun) | | | |
| 412 | 1 load demo | Public demo: Overview | Verified surplus (Jun) | | | |
| 413 | 1 load demo | Public demo: Where it went | Net spending (Jun) | | | |
| 414 | 1 load demo | Public demo: Where it went | category list (Jun) | | | |
| 415 | 1 load demo | Public demo: Where it went | ring segments (Jun) | | | |
| 416 | 1 load demo | Public demo: Surplus bars | amounts (Jun) | | | |
| 417 | 1 load demo | Public demo: Surplus bars | length and direction from $0 (Jun) | | | |
| 418 | 1 load demo | Public demo: Surplus bars | missing months (Jun) | | | |
| 419 | 1 load demo | Public demo: Overview | unresolved rows (Jun) | | | |
| 420 | 1 load demo | Public demo: Overview | transfers left out (Jun) | | | |
| 421 | 1 load demo | Public demo: Overview | activity dates (Jun) | | | |
| 422 | 1 load demo | Public demo: Every amount on the page | unknown or badly formatted amounts (Jun) | | | |
| 423 | 4 after correction | Public demo: Overview | Verified income (Jun) | | | |
| 424 | 4 after correction | Public demo: Overview | Net expenses (Jun) | | | |
| 425 | 4 after correction | Public demo: Overview | Verified surplus (Jun) | | | |
| 426 | 4 after correction | Public demo: Where it went | Net spending (Jun) | | | |
| 427 | 4 after correction | Public demo: Where it went | category list (Jun) | | | |
| 428 | 4 after correction | Public demo: Where it went | ring segments (Jun) | | | |
| 429 | 4 after correction | Public demo: Surplus bars | amounts (Jun) | | | |
| 430 | 4 after correction | Public demo: Surplus bars | length and direction from $0 (Jun) | | | |
| 431 | 4 after correction | Public demo: Surplus bars | missing months (Jun) | | | |
| 432 | 4 after correction | Public demo: Overview | transfers left out (Jun) | | | |
| 433 | 4 after correction | Public demo: Overview | activity dates (Jun) | | | |
| 434 | 4 after correction | Public demo: Source rows | income formula (Jun) | | | |
| 435 | 4 after correction | Public demo: Source rows | income rows (Jun) | | | |
| 436 | 4 after correction | Public demo: Source rows | expenses formula (Jun) | | | |
| 437 | 4 after correction | Public demo: Source rows | expenses rows (Jun) | | | |
| 438 | 4 after correction | Public demo: Source rows | surplus formula (Jun) | | | |
| 439 | 4 after correction | Public demo: Source rows | surplus rows (Jun) | | | |
| 440 | 4 after correction | Public demo: Ask Compass | How much did I earn? (Jun) | | | |
| 441 | 4 after correction | Public demo: Ask Compass | What were my expenses? (Jun) | | | |
| 442 | 4 after correction | Public demo: Ask Compass | How much did I spend on groceries? (Jun) | | | |
| 443 | 4 after correction | Public demo: Ask Compass | What were my five largest expenses? (Jun) | | | |
| 444 | 4 after correction | Public demo: Ask Compass | What was my surplus? (Jun) | | | |
| 445 | 4 after correction | Public demo: Every amount on the page | unknown or badly formatted amounts (Jun) | | | |
| 446 | 3 evidence | Public demo: Source rows | income formula (Jun) | | | |
| 447 | 3 evidence | Public demo: Source rows | income rows (Jun) | | | |
| 448 | 3 evidence | Public demo: Source rows | expenses formula (Jun) | | | |
| 449 | 3 evidence | Public demo: Source rows | expenses rows (Jun) | | | |
| 450 | 3 evidence | Public demo: Source rows | surplus formula (Jun) | | | |
| 451 | 3 evidence | Public demo: Source rows | surplus rows (Jun) | | | |
| 452 | 3 evidence | Public demo: Ask Compass | How much did I earn? (Jun) | | | |
| 453 | 3 evidence | Public demo: Ask Compass | What were my expenses? (Jun) | | | |
| 454 | 3 evidence | Public demo: Ask Compass | How much did I spend on groceries? (Jun) | | | |
| 455 | 3 evidence | Public demo: Ask Compass | What were my five largest expenses? (Jun) | | | |
| 456 | 3 evidence | Public demo: Ask Compass | What was my surplus? (Jun) | | | |
| 457 | 3 evidence | Public demo: Every amount on the page | unknown or badly formatted amounts (Jun) | | | |
| 458 | 2 Wrapped | Public demo: Wrapped | Classified income (Jun) | | | |
| 459 | 2 Wrapped | Public demo: Wrapped | Net expenses (Jun) | | | |
| 460 | 2 Wrapped | Public demo: Wrapped | Classified surplus (Jun) | | | |
| 461 | 2 Wrapped | Public demo: Wrapped | estimate result (Jun) | | | |
| 462 | 2 Wrapped | Public demo: Wrapped | income from NORTHSTAR DESIGN PAYROLL (Jun) | | | |
| 463 | 2 Wrapped | Public demo: Wrapped | income from FREELANCE LOGO PROJECT (Jun) | | | |
| 464 | 2 Wrapped | Public demo: Wrapped | card 4: Expense outflows (Jun) | | | |
| 465 | 2 Wrapped | Public demo: Wrapped | card 4: Refunds (Jun) | | | |
| 466 | 2 Wrapped | Public demo: Wrapped | card 4: Net expenses (Jun) | | | |
| 467 | 2 Wrapped | Public demo: Wrapped | award row count (Jun) | | | |
| 468 | 2 Wrapped | Public demo: Wrapped | largest expense (Jun) | | | |
| 469 | 2 Wrapped | Public demo: Wrapped | daily table (Jun) | | | |
| 470 | 2 Wrapped | Public demo: Wrapped | heatmap days (Jun) | | | |
| 471 | 2 Wrapped | Public demo: Wrapped | row count (Jun) | | | |
| 472 | 2 Wrapped | Public demo: Every amount on the page | unknown or badly formatted amounts (Jun) | | | |
| 473 | 5 Wrapped again | Public demo: Wrapped | Classified income (Jun) | | | |
| 474 | 5 Wrapped again | Public demo: Wrapped | Net expenses (Jun) | | | |
| 475 | 5 Wrapped again | Public demo: Wrapped | Classified surplus (Jun) | | | |
| 476 | 5 Wrapped again | Public demo: Wrapped | estimate result (Jun) | | | |
| 477 | 5 Wrapped again | Public demo: Wrapped | income from NORTHSTAR DESIGN PAYROLL (Jun) | | | |
| 478 | 5 Wrapped again | Public demo: Wrapped | income from FREELANCE LOGO PROJECT (Jun) | | | |
| 479 | 5 Wrapped again | Public demo: Wrapped | card 4: Expense outflows (Jun) | | | |
| 480 | 5 Wrapped again | Public demo: Wrapped | card 4: Refunds (Jun) | | | |
| 481 | 5 Wrapped again | Public demo: Wrapped | card 4: Net expenses (Jun) | | | |
| 482 | 5 Wrapped again | Public demo: Wrapped | award row count (Jun) | | | |
| 483 | 5 Wrapped again | Public demo: Wrapped | largest expense (Jun) | | | |
| 484 | 5 Wrapped again | Public demo: Wrapped | daily table (Jun) | | | |
| 485 | 5 Wrapped again | Public demo: Wrapped | heatmap days (Jun) | | | |
| 486 | 5 Wrapped again | Public demo: Wrapped | row count (Jun) | | | |
| 487 | 5 Wrapped again | Public demo: Every amount on the page | unknown or badly formatted amounts (Jun) | | | |
| 488 | 6 What If? | Public demo: What If? | projected surplus (Jun) | | | |
| 489 | 6 What If? | Public demo: What If? | six months (Jun) | | | |
| 490 | 6 What If? | Public demo: What If? | change from baseline (Jun) | | | |
| 491 | 6 What If? | Public demo: What If? | rent delta (Jun) | | | |
| 492 | 6 What If? | Public demo: Every amount on the page | unknown or badly formatted amounts (Jun) | | | |
| 493 | surplus bar test file | Public demo: Surplus bars | amounts (Jun) | | | |
| 494 | surplus bar test file | Public demo: Surplus bars | length and direction from $0 (Jun) | | | |
| 495 | surplus bar test file | Public demo: Surplus bars | missing months (Jun) | | | |
| 496 | phone width | Public demo: overview at 390 px | amounts cut off or overlapping (Jun) | | | |
| 497 | phone width | Public demo: wrapped at 390 px | amounts cut off or overlapping (Jun) | | | |
| 498 | phone width | Public demo: ask at 390 px | amounts cut off or overlapping (Jun) | | | |
| 499 | phone width | Public demo: whatif at 390 px | amounts cut off or overlapping (Jun) | | | |
| 500 | dashboard | Dashboard: Scores | finance accuracy | | | |
| 501 | dashboard | Dashboard: Scores | finance accuracy interval | | | |
| 502 | dashboard | Dashboard: Scores | unverified numbers shown | | | |
| 503 | dashboard | Dashboard: Scores | answers checked and claims blocked | | | |
| 504 | dashboard | Dashboard: Scores | open P0/P1 finance bugs | | | |
| 505 | dashboard | Dashboard: Accuracy by category | number of categories | | | |
| 506 | dashboard | Dashboard: Accuracy by category | Monthly totals | | | |
| 507 | dashboard | Dashboard: Accuracy by category | Merchant totals | | | |
| 508 | dashboard | Dashboard: Accuracy by category | Category totals | | | |
| 509 | dashboard | Dashboard: Accuracy by category | Refunds | | | |
| 510 | dashboard | Dashboard: Accuracy by category | Transfers | | | |
| 511 | dashboard | Dashboard: Accuracy by category | Unknown rows | | | |
| 512 | dashboard | Dashboard: Accuracy by category | Rounding | | | |
| 513 | dashboard | Dashboard: Accuracy by category | Boundaries | | | |
| 514 | dashboard | Dashboard: Accuracy by category | Missing and partial months | | | |
| 515 | dashboard | Dashboard: Accuracy by category | Corrections | | | |
| 516 | dashboard | Dashboard: Accuracy by category | What If? and Guess | | | |
| 517 | dashboard | Dashboard: Error tables | question router cells | | | |
| 518 | dashboard | Dashboard: Error tables | question router score | | | |
| 519 | dashboard | Dashboard: Error tables | answer state cells | | | |
| 520 | dashboard | Dashboard: Error tables | answer state score | | | |
| 521 | dashboard | Dashboard: Ranking test | A: full rules | | | |
| 522 | dashboard | Dashboard: Ranking test | B: no duplicate removal | | | |
| 523 | dashboard | Dashboard: Ranking test | C: no evidence minimum | | | |
| 524 | dashboard | Dashboard: Ranking test | D: size of change only | | | |
| 525 | dashboard | Dashboard: Run details | commit 1 | | | |
| 526 | dashboard | Dashboard: Run details | commit 2 | | | |
| 527 | dashboard | Dashboard: Run details | commit 3 | | | |
| 528 | dashboard | Dashboard: Run details | commit 4 | | | |

Name, date and commit checked:
