"""Make 12 months of invented bank history for the three businesses.

    python3 data/generate_transactions.py

All accounts go into one ledger, data/account_history.csv, told apart by
account_id. The output is the same every run. Amounts are worked in cents so
they add up.
"""
import csv, datetime, os, random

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


def corvane():
    random.seed(1)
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
    return rows


def quillfield():
    """Cabinetry: paid in stages, with one large project."""
    random.seed(2)
    rows = [(day(2026, 4, 20), 144_000_00, "DUNMARROW BUILDERS", "ACH CR DEPOSIT INV QM-2604"),
            (day(2026, 9, 18), 192_000_00, "DUNMARROW BUILDERS", "ACH CR DELIVERY INV QM-2609")]
    wages = split(640_000_00, 24)
    materials = split(560_000_00, 24)
    supplies = split(64_000_00, 12)
    customers = ("HOLLOWBECK FITOUT CO", "SABLEMERE HOMES", "TANNERGILL DEVELOPMENTS")
    for i, ((year, month), income) in enumerate(zip(MONTHS, split(1_264_000_00, 12))):
        ref = f"{year}{month:02d}"
        for n, (name, amount) in enumerate(zip(customers, split(income, 3))):
            rows.append((day(year, month, 8 + 7 * n), amount, name, f"ACH CR PROGRESS INV QM-{ref}-{n + 1}"))
        for n, date in enumerate((12, 26)):
            rows.append((day(year, month, date), -wages[2 * i + n], "PAYROLL", "PAYROLL DIRECT DEP"))
        rows.append((day(year, month, 5), -materials[2 * i], "OAKSTRAND TIMBER SUPPLY", "SHEET AND TIMBER"))
        rows.append((day(year, month, 19), -materials[2 * i + 1], "GRIMSDYKE HARDWARE", "FITTINGS AND HARDWARE"))
        rows.append((day(year, month, 1), -8_000_00, "FERNHOLT PROPERTY CO", "WORKSHOP RENT"))
        rows.append((day(year, month, 3), -4_000_00, "KESTREVAN EQUIPMENT FINANCE", "MACHINERY LEASE"))
        rows.append((day(year, month, 7), -3_500_00, "COPPERHITHE MUTUAL", "INSURANCE PREMIUM"))
        rows.append((day(year, month, 16), -supplies[i], "UTILITIES AND SUPPLIES", "UTILITIES AND SUPPLIES"))
        rows.append((day(year, month, 27), -10_000_00, "MEMBER DISTRIBUTION", "TRANSFER TO OWNERS"))
        if i % 3 == 0:
            rows.append((day(year, month, 15), -5_000_00, "TAX AUTHORITY", "ESTIMATED TAX"))
    return rows


def coldharbor():
    """Freight broking: large sums in from shippers and out to carriers."""
    random.seed(3)
    rows = []
    wages = split(560_000_00, 24)
    other = split(40_000_00, 12)
    shippers = ("MARROWGATE BUILDING SUPPLY", "THISTLEDOWN PAPER CO", "VANTERHOLM PACKAGING")
    carriers = ("SKELDMOOR CARRIERS", "HARNWICK TRANSPORT", "DUSKRIDGE FREIGHT", "WYVERSLEY TRUCKING")
    months = zip(MONTHS, split(5_800_000_00 - 12 * 96_000_00, 12), split(4_930_000_00, 12))
    for i, ((year, month), income, paid_out) in enumerate(months):
        ref = f"{year}{month:02d}"
        rows.append((day(year, month, 15), 96_000_00, "PELLQUIST FOODS", f"ACH CR INV CH-PF-{ref}"))
        for n, amount in enumerate(split(income, 9)):
            rows.append((day(year, month, 2 + 3 * n), amount, shippers[n % 3], f"ACH CR INV CH-{ref}-{n + 1}"))
        for n, amount in enumerate(split(paid_out, 16)):
            rows.append((day(year, month, 4 + 7 * (n // 4)), -amount, carriers[n % 4], f"CARRIER PAY LOADS {ref}-{n + 1:02d}"))
        for n, date in enumerate((13, 27)):
            rows.append((day(year, month, date), -wages[2 * i + n], "PAYROLL", "PAYROLL DIRECT DEP"))
        rows.append((day(year, month, 1), -4_000_00, "STOTHERN PROPERTY CO", "OFFICE RENT"))
        rows.append((day(year, month, 5), -3_500_00, "TRELLISGATE SOFTWARE", "LOAD BOARD SUBSCRIPTION"))
        rows.append((day(year, month, 7), -5_000_00, "COPPERHITHE MUTUAL", "INSURANCE AND BOND"))
        rows.append((day(year, month, 9), -2_500_00, "LINE OF CREDIT", "LINE OF CREDIT REPAYMENT"))
        rows.append((day(year, month, 20), -other[i], "OFFICE EXPENSES", "OFFICE EXPENSES"))
        rows.append((day(year, month, 26), -6_000_00, "MEMBER DISTRIBUTION", "TRANSFER TO OWNERS"))
        if i % 3 == 0:
            rows.append((day(year, month, 15), -4_000_00, "TAX AUTHORITY", "ESTIMATED TAX"))
    return rows


ACCOUNTS = [("TEST-ACCT-0001", 210_000_00, corvane),
            ("TEST-ACCT-0002", 200_000_00, quillfield),
            ("TEST-ACCT-0003", 420_000_00, coldharbor)]

path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "account_history.csv")
with open(path, "w", newline="") as f:
    out = csv.writer(f, lineterminator="\n")
    out.writerow(["account_id", "date", "amount", "balance_after", "name", "description"])
    for account, balance, make in ACCOUNTS:
        rows = make()
        lowest = balance
        for date, amount, name, text in sorted(rows, key=lambda r: (r[0], -r[1])):
            balance += amount
            lowest = min(lowest, balance)
            out.writerow([account, date, f"{amount / 100:.2f}", f"{balance / 100:.2f}", name, text])
        money_in = sum(r[1] for r in rows if r[1] > 0)
        print(f"{account}: {len(rows)} rows, in {money_in / 100:,.2f}, "
              f"lowest {lowest / 100:,.2f}, closing {balance / 100:,.2f}")
