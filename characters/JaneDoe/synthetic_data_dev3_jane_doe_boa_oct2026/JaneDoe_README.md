# Fictional Jane Doe / Bank of America-style October statements

This directory contains 20 generated **fictional** CSV statements for test and evaluation use.

- Account owner: Jane Doe (fictional)
- Institution label: Bank of America (fictional test metadata; not an official bank export)
- Period: October 2026
- Account: Checking
- Files: 20 statements, 15 rows each
- Generator: `scripts/generate_jane_doe_boa_october.py`
- Statement-style renderings: `statement_style/`

The CSV schema remains Compass-compatible: `date`, `description`, `amount`, `account`, and `transaction_id`. No real customer, account, routing, or bank data is included. Do not use these files to imply a connection to Bank of America or to test real account access.

The `statement_style/` files are presentation-oriented text renderings with a fictional Bank of America-style header, masked account number, statement period, account summary, and transaction detail. They are intentionally not official documents and are separate from the importer-ready CSV files.

