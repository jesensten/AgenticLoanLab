# Data in the middle

What exists on the internal side before the assistant starts. Findings, scores
and drafts are not here, because the assistant creates them later.

Everything is tied together by the **application ID**.

## When it arrives

1. The application and documents arrive from the customer side.
2. Basic eligibility rules are applied.
3. The business registry and credit report are fetched automatically.

Account history is already held by the bank.

## Data sets

"Words from outside" means text typed by someone other than the bank, whatever
system it is stored in.

| Data set | Fields | Source | Words from outside |
|---|---|---|---|
| Application | ID, received time, status, business name, registration number, address, years trading, annual revenue, amount, term, contact name, contact email, purpose | Customer (ID, time and status: system) | Name, address, contact, purpose |
| Documents | ID, application ID, type, file, extracted text, date received | Customer | All content |
| Owners | Name, role, ownership share | Customer | Name, role |
| Business registry | Registered name, registration number, EIN, address, status, date registered, officers | Outside service | Names and addresses filed by businesses |
| Credit report | Score, annual revenue and its period, open debts, monthly repayments, late payments, defaults | Outside service | Any remarks or statements |
| Account history (existing customers) | Account, balance, transaction date, amount, payment reference, payer name | Bank, trusted | Payment reference, payer name |

## Documents to start with

- Bank statements
- Business plan
- Customer contract

## Assumption to confirm

The assistant reads this prepared case file and does not look anything up
itself.
