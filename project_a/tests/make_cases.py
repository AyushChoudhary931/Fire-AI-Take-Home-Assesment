"""Test cases banata hai. Engine ya rules.yaml import NAHI karna.

Tareeka alag hai: har slab ka 'base tax + rate' table (SOURCES.md se type kiya).
"""

import json
import random
from fractions import Fraction as F
from pathlib import Path

L = 100000
# (income is se upar, yahan tak ka tax, rate %)
NEW = [(0, 0, 0), (3*L, 0, 5), (7*L, 20000, 10), (10*L, 50000, 15), (12*L, 80000, 20), (15*L, 140000, 30)]
# FY 2025-26 (Finance Act, 2025 section 25)
NEW_2025 = [(0, 0, 0), (4*L, 0, 5), (8*L, 20000, 10), (12*L, 60000, 15), (16*L, 120000, 20),
            (20*L, 200000, 25), (24*L, 300000, 30)]
OLD = [(0, 0, 0), (250000, 0, 5), (5*L, 12500, 20), (10*L, 112500, 30)]
OLD_60 = [(0, 0, 0), (3*L, 0, 5), (5*L, 10000, 20), (10*L, 110000, 30)]
OLD_80 = [(0, 0, 0), (5*L, 0, 20), (10*L, 100000, 30)]


def lookup(income, table):
    for low, base, rate in reversed(table):
        if income > low:
            return base + F((income - low) * rate, 100)
    return F(0)


def round10(x):
    return int((x + 5) // 10) * 10


def old_deductions(c):
    g = c.get
    total = 50000
    if g("hra_received") and g("rent_paid"):
        share = 50 if g("city") in ("Delhi", "Mumbai", "Kolkata", "Chennai") else 40
        total += sorted([g("hra_received"), max(g("rent_paid") - F(g("basic_da"), 10), 0),
                         F(g("basic_da") * share, 100)])[0]
    total += min(g("sec_80c", 0), 150000) + min(g("nps_80ccd_1b", 0), 50000)
    base, extra = 0, 0
    for who, senior in (("self", "self_senior"), ("parents", "parents_senior")):
        limit = 50000 if g(senior) else 25000
        check = g("preventive_" + who, 0)
        premium = min(g("health_" + who, 0) - check, limit)
        base += premium
        extra += min(check, limit - premium)
    total += base + min(extra, 5000)
    total += min(g("home_loan_interest", 0), 200000 if g("home_loan_2lakh", True) else 30000)
    return total


def tax(c, regime):
    if regime == "new":
        later = c["financial_year"] == "2025-26"
        table, deduction, limit = (NEW_2025, 75000, 12*L) if later else (NEW, 75000, 7*L)
        cuts = [(50*L, 10), (100*L, 15), (200*L, 25)]
    else:
        age = c["age"] if c["resident"] else 0
        table = OLD_80 if age >= 80 else OLD_60 if age >= 60 else OLD
        deduction, limit = old_deductions(c), 5*L
        cuts = [(50*L, 10), (100*L, 15), (200*L, 25), (500*L, 37)]

    income = round10(max(c["gross_salary"] - deduction, 0))
    t = lookup(income, table)

    if c["resident"] and income <= limit:
        t = F(0)
    elif c["resident"] and regime == "new":
        t = min(t, F(income - limit))

    previous = 0
    best = None
    for cut, rate in cuts:
        if income > cut:
            best = (cut, previous, rate)
        previous = rate
    if best:
        cut, low_rate, rate = best
        cap = lookup(cut, table) * F(100 + low_rate, 100) + (income - cut)
        t = min(t * F(100 + rate, 100), cap)

    return round10(t * F(104, 100))


cases = []


def add(group, gross, age=30, resident=True, **extra):
    c = dict(financial_year=YEAR, age=age, resident=resident, gross_salary=gross, **extra)
    cases.append(dict(id=f"T{len(cases)+1:03}", group=group, input=c,
                      expected_old=tax(c, "old"), expected_new=tax(c, "new")))


SETUP = {  # year: (new regime slab edges, rebate wala gross, uske aas paas ke steps)
    "2024-25": ([3*L, 7*L, 10*L, 12*L, 15*L], 775000, (-5000, 100, 5000, 15000, 20000, 22220, 22230, 30000)),
    "2025-26": ([4*L, 8*L, 12*L, 16*L, 20*L, 24*L], 1275000, (-5000, 100, 5000, 30000, 70580, 70600, 90000)),
}

for YEAR, (NEW_EDGES, REBATE_GROSS, REBATE_STEPS) in SETUP.items():
    for std, edges in ((75000, NEW_EDGES), (50000, [250000, 5*L, 10*L])):
        for edge in edges:
            for d in (-1000, -10, 0, 10, 1000):
                add("slab", edge + std + d)

    for d in REBATE_STEPS:
        add("rebate", REBATE_GROSS + d)
    for d in (-5000, 100, 5000):
        add("rebate", 550000 + d)

    for cut in (50*L, 100*L, 200*L, 500*L):
        for d in (-10, 0, 10, 1000, L, 10*L, 30*L):
            add("surcharge", cut + 75000 + d)
        for d in (0, 1000, L):
            add("surcharge", cut + 50000 + d)

    for city in ("Delhi", "Mumbai", "Pune", "Jaipur"):
        for rent in (0, 50000, 60000, 180000, 600000):
            add("hra", 1500000, basic_da=600000, hra_received=240000, rent_paid=rent, city=city)
    for hra in (1000, 100000, 299999, 300000, 400000):
        add("hra", 1800000, basic_da=600000, hra_received=hra, rent_paid=480000, city="Delhi")
        add("hra", 1800000, basic_da=600000, hra_received=hra, rent_paid=480000, city="Pune")

    for c80 in (0, 50000, 149999, 150000, 150001, 300000):
        for nps in (0, 49999, 50000, 80000):
            add("80c_nps", 1600000, sec_80c=c80, nps_80ccd_1b=nps)

    for own in (0, 20000, 25000, 30000, 60000):
        for parents, senior in ((0, False), (40000, False), (40000, True), (60000, True)):
            add("80d", 1400000, health_self=own, health_parents=parents, parents_senior=senior)
    for check in (1000, 5000, 8000):
        add("80d", 1400000, health_self=22000, preventive_self=check)
        add("80d", 1400000, health_parents=30000, preventive_parents=check, parents_senior=True)

    for interest in (0, 100000, 199999, 200000, 200001, 500000):
        for higher in (True, False):
            add("home_loan", 1600000, home_loan_interest=interest, home_loan_2lakh=higher)

    for age in (59, 60, 79, 80):
        for resident in (True, False):
            for gross in (350000, 550000, 900000):
                add("age_residency", gross, age=age, resident=resident)

    for d in (4, 5, 6, 14, 15, 16, 24, 25, 33, 35):
        add("rounding", 1200000 + d)

    rng = random.Random(1)
    for _ in range(25):
        basic = rng.randrange(3*L, 12*L, 1000)
        add("combined", basic * 2 + rng.randrange(0, 5*L, 500), age=rng.choice([28, 45, 63, 82]),
            basic_da=basic, hra_received=basic // 2, rent_paid=rng.randrange(0, basic, 1000),
            city=rng.choice(["Delhi", "Pune"]), sec_80c=rng.randrange(0, 2*L, 500),
            health_self=rng.randrange(0, 40000, 500), home_loan_interest=rng.randrange(0, 3*L, 500))

out = Path(__file__).parent.parent / "datasets" / "tax_cases.json"
out.write_text(json.dumps(cases, indent=1))
print(len(cases), "cases saved")