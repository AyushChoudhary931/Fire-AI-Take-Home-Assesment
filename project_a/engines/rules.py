"""Engine A: haath se likhe rules. Numbers config/rules.yaml se aate hain.

Abhi: deductions, HRA, slab tax, 87A, cess. Surcharge aur uska marginal relief bhi.
"""

from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

import yaml

from project_a.models.tax_input import TaxInput
from project_a.models.tax_output import RegimeResult, Step, TaxOutput

RULES = yaml.safe_load((Path(__file__).parent.parent / "config" / "rules.yaml").read_text())


def round_10(amount):
    """Nearest 10 rupees, 5 upar jata hai (288A, 288B)."""
    return (amount / 10).quantize(Decimal("1"), ROUND_HALF_UP) * 10


def slab_parts(income, slabs):
    """Har slab ka (start, rate, tax)."""
    parts = []
    ends = [start for start, _ in slabs[1:]] + [None]
    for (start, rate), end in zip(slabs, ends):
        top = income if end is None else min(income, end)
        if top > start:
            parts.append((start, rate, Decimal(top - start) * rate / 100))
    return parts


def slab_tax(income, slabs):
    return sum((tax for _, _, tax in slab_parts(income, slabs)), Decimal("0"))


def pick_slabs(data, regime, rule):
    if regime == "new":
        return rule["slabs"]["new"]
    if data.resident and data.age >= 80:
        return rule["slabs"]["old_80_plus"]
    if data.resident and data.age >= 60:
        return rule["slabs"]["old_60_to_79"]
    return rule["slabs"]["old_below_60"]


def rebate_87a(tax, income, resident, limits):
    if not resident:
        return Decimal("0")
    if income <= limits["income_limit"]:
        return min(tax, Decimal(limits["max"]))
    if limits["marginal_relief"]:
        # tax, limit se upar wali income se zyada nahi ho sakta
        excess = income - limits["income_limit"]
        return max(tax - excess, Decimal("0"))
    return Decimal("0")


def hra_exemption(data, rule):
    """Teen mein se sabse chhota (10(13A), Rule 2A)."""
    if not data.hra_received or not data.rent_paid:
        return Decimal("0")
    if not data.basic_da or not data.city:
        raise ValueError("HRA ke liye basic_da aur city chahiye")
    hra = rule["hra"]
    metro = data.city.strip().lower() in hra["metro_cities"]
    percent = hra["metro_percent"] if metro else hra["other_percent"]
    rent_extra = data.rent_paid - data.basic_da * hra["rent_minus_percent"] / 100
    return min(data.hra_received, max(rent_extra, Decimal("0")), data.basic_da * percent / 100)


def health_deduction(data, rule):
    """80D: self aur parents ki alag limit, preventive check-up total 5,000."""
    limits = rule["health"]
    preventive_left = Decimal(limits["preventive_total"])
    total = Decimal("0")
    groups = [(data.health_self, data.preventive_self, data.self_senior),
              (data.health_parents, data.preventive_parents, data.parents_senior)]
    for paid, preventive, senior in groups:
        limit = limits["senior"] if senior else limits["normal"]
        premium = min(paid - preventive, limit)
        used = min(preventive, preventive_left, limit - premium)
        preventive_left -= used
        total += premium + used
    return total


def deductions(data, regime, rule):
    """(naam, amount, clause) ki list. Standard deduction ke alawa sab sirf old regime mein."""
    items = [("standard deduction",
              min(data.gross_salary, Decimal(rule["standard_deduction"][regime])), "16(ia)")]
    if regime == "old":
        loan_limit = rule["home_loan"]["higher" if data.home_loan_2lakh else "lower"]
        items += [
            ("HRA exemption", hra_exemption(data, rule), "10(13A), Rule 2A"),
            ("80C", min(data.sec_80c, rule["limit_80c"]), "80C, 80CCE"),
            ("NPS", min(data.nps_80ccd_1b, rule["limit_80ccd_1b"]), "80CCD(1B)"),
            ("health insurance", health_deduction(data, rule), "80D"),
            ("home loan interest", min(data.home_loan_interest, loan_limit), "24(b)"),
        ]
    return items


def surcharge_after_relief(tax, income, slabs, bands):
    """Threshold paar karne pe extra tax, extra income se zyada nahi ho sakta."""
    threshold, old_rate, rate = None, 0, 0
    for start, band_rate in bands:
        if income > start:
            threshold, old_rate, rate = start, rate, band_rate
    if threshold is None:
        return Decimal("0")

    normal = tax + tax * rate / 100
    at_threshold = slab_tax(Decimal(threshold), slabs) * (100 + old_rate) / 100
    most_allowed = at_threshold + (income - threshold)
    return min(normal, most_allowed) - tax


def calculate_regime(data, regime, rule):
    items = deductions(data, regime, rule)
    total_deduction = sum(amount for _, amount, _ in items)
    income = round_10(max(data.gross_salary - total_deduction, Decimal("0")))

    slabs = pick_slabs(data, regime, rule)
    tax = slab_tax(income, slabs)
    rebate = rebate_87a(tax, income, data.resident, rule["rebate"][regime])
    surcharge = surcharge_after_relief(tax, income, slabs, rule["surcharge"][regime])
    before_cess = tax - rebate + surcharge
    cess = before_cess * rule["cess"] / 100
    total = round_10(before_cess + cess)

    slab_clause = "115BAC(1A)" if regime == "new" else "Finance Act, First Schedule"
    trace = [
        *[Step(rule=name, amount=amount, clause=clause) for name, amount, clause in items if amount],
        *[Step(rule=f"slab {rate}% above {start}", amount=part, clause=slab_clause)
          for start, rate, part in slab_parts(income, slabs) if part],
        Step(rule="rebate", amount=rebate, clause="87A"),
        Step(rule="surcharge", amount=surcharge, clause="Finance Act, First Schedule"),
        Step(rule="cess", amount=cess, clause="Finance Act, cess"),
        Step(rule="rounding", amount=total - (before_cess + cess), clause="288B"),
    ]
    return RegimeResult(taxable_income=income, slab_tax=tax, rebate=rebate,
                        surcharge=surcharge, cess=cess, total_tax=total, trace=trace)


def calculate(data: TaxInput) -> TaxOutput:
    if data.financial_year not in RULES:
        raise NotImplementedError(f"{data.financial_year} ke rules abhi nahi hain")

    rule = RULES[data.financial_year]
    return TaxOutput(old=calculate_regime(data, "old", rule),
                     new=calculate_regime(data, "new", rule))