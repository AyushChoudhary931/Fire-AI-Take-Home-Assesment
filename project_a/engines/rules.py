"""Engine A: haath se likhe rules. Numbers config/rules.yaml se aate hain.

Abhi: standard deduction, slab tax, 87A, cess. Baaki agle step mein.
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


def slab_tax(income, slabs):
    """Har slab ke andar wale hisse pe uska rate."""
    tax = Decimal("0")
    ends = [start for start, _ in slabs[1:]] + [None]
    for (start, rate), end in zip(slabs, ends):
        top = income if end is None else min(income, end)
        if top > start:
            tax += Decimal(top - start) * rate / 100
    return tax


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


def calculate_regime(data, regime, rule):
    deduction = min(data.gross_salary, Decimal(rule["standard_deduction"][regime]))
    income = round_10(data.gross_salary - deduction)

    # Surcharge abhi nahi bana, toh galat answer dene se behtar error
    if income > rule["surcharge"][regime][0][0]:
        raise NotImplementedError("surcharge abhi nahi bana")

    tax = slab_tax(income, pick_slabs(data, regime, rule))
    rebate = rebate_87a(tax, income, data.resident, rule["rebate"][regime])
    cess = (tax - rebate) * rule["cess"] / 100
    total = round_10(tax - rebate + cess)

    slab_clause = "115BAC(1A)" if regime == "new" else "First Schedule, Part I"
    trace = [
        Step(rule="standard deduction", amount=deduction, clause="16(ia)"),
        Step(rule="slab tax", amount=tax, clause=slab_clause),
        Step(rule="rebate", amount=rebate, clause="87A"),
        Step(rule="cess", amount=cess, clause="Finance Act, cess"),
        Step(rule="rounding", amount=total - (tax - rebate + cess), clause="288B"),
    ]
    return RegimeResult(taxable_income=income, slab_tax=tax, rebate=rebate,
                        surcharge=0, cess=cess, total_tax=total, trace=trace)


def calculate(data: TaxInput) -> TaxOutput:
    if data.financial_year not in RULES:
        raise NotImplementedError(f"{data.financial_year} ke rules abhi nahi hain")

    claims = [data.hra_received, data.sec_80c, data.nps_80ccd_1b, data.health_self,
              data.health_parents, data.home_loan_interest]
    if any(claims):
        raise NotImplementedError("HRA aur deductions abhi nahi bane")

    rule = RULES[data.financial_year]
    return TaxOutput(old=calculate_regime(data, "old", rule),
                     new=calculate_regime(data, "new", rule))