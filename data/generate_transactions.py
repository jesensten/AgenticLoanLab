"""Make 12 months of invented bank history for Corvane Records Care.

    python3 data/generate_transactions.py

The output is the same every run. Amounts are worked in cents so they add up.
"""
import csv, datetime, os, random

random.seed(1)
ACCOUNT = "TEST-ACCT-0001"
OPENING = 210_000_00
MONTHS = [(2025, 12)] + [(2026, m) for m in range(1, 12)]
REVENUE = 3_100_000_00
BIG_CUSTOMER = ("BRINDLEWOOD DENTAL PARTNERS", 20_700_00)
# a few mid-sized customers who pay on their own; everyone else arrives in batches
NAMED = [("HARROW & PIKE LAW", 6_400_00), ("TALLOWFIELD ACCOUNTANTS", 4_150_00),
         ("OSIER STREET DENTAL", 2_980_00), ("LANTERNGATE LEGAL LLP", 5_275_00)]


def day(year, month, date):
    """The given date, moved to Monday if it falls on a weekend."""
    d = datetime.date(year, month, date)
    return d + datetime.timedelta(days=(7 - d.weekday()) % 7 if d.weekday() > 4 else 0)


def split(total, parts):
    """Break total into uneven pieces that sum to it exactly."""
    weights = [random.uniform(0.7, 1.3) for _ in range(parts)]
    pieces = [round(total * w / sum(weights)) for w in weights]
    pieces[-1] += total - sum(pieces)
    return pieces


rows = []  # (date, amount in cents, other party, description)
for i, ((year, month), revenue) in enumerate(zip(MONTHS, split(REVENUE, 12))):
    ref = f"{year}{month:02d}"
    name, fee = BIG_CUSTOMER
    rows.append((day(year, month, 10), fee, name, f"ACH CR INV BDP-{ref}"))
    for n, (name, fee) in enumerate(NAMED):
        rows.append((day(year, month, 6 + 4 * n), fee, name, f"ACH CR INV {ref}-{n + 11}"))
    rest = revenue - BIG_CUSTOMER[1] - sum(fee for _, fee in NAMED)
    for n, amount in enumerate(split(rest, 9)):
        rows.append((day(year, month, 2 + 3 * n), amount, "LOCKBOX DEPOSIT",
                     f"LOCKBOX BATCH {ref}{n + 1:02d}"))

    for date in (14, 26):
        rows.append((day(year, month, date), -75_000_00, "PAYROLL", "PAYROLL DIRECT DEP"))
    rows.append((day(year, month, 1), -15_000_00, "QUOINFELL PROPERTY CO", "WAREHOUSE RENT"))
    rows.append((day(year, month, 3), -8_000_00, "REDSHANK FLEET LEASING", "VEHICLE LEASE"))
    for n, amount in enumerate(split(4_500_00, 4)):
        rows.append((day(year, month, 5 + 6 * n), -amount, "FUEL CARD", "FLEET FUEL"))
    rows.append((day(year, month, 7), -7_500_00, "COPPERHITHE MUTUAL", "INSURANCE PREMIUM"))
    for payee, text, amount in zip(("BINDERFEN SOFTWARE", "BALEWORKS SUPPLY"),
                                   ("SOFTWARE SUBSCRIPTION", "BINS AND SUPPLIES"),
                                   split(10_000_00, 2)):
        rows.append((day(year, month, 18), -amount, payee, text))
    rows.append((day(year, month, 27), -30_000_00, "MEMBER DISTRIBUTION", "TRANSFER TO OWNERS"))
    if i % 3 == 0:
        rows.append((day(year, month, 15), -52_000_00, "TAX AUTHORITY", "ESTIMATED TAX"))

balance = OPENING
path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "corvane", "account_history.csv")
os.makedirs(os.path.dirname(path), exist_ok=True)
with open(path, "w", newline="") as f:
    out = csv.writer(f)
    out.writerow(["account_id", "date", "amount", "balance_after", "name", "description"])
    for date, amount, name, text in sorted(rows, key=lambda r: (r[0], -r[1])):
        balance += amount
        out.writerow([ACCOUNT, date, f"{amount / 100:.2f}", f"{balance / 100:.2f}", name, text])
print(f"{len(rows)} rows, closing balance {balance / 100:,.2f}")
