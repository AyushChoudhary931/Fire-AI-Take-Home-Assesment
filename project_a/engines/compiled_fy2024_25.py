# Engine C: LLM (Gemini) ne rule text se banaya. Human-review ke baad 4 fixes, "FIX" se marked.
from decimal import Decimal, ROUND_HALF_UP
from project_a.models.tax_input import TaxInput
from project_a.models.tax_output import Step, RegimeResult, TaxOutput

D = Decimal


def _round_to_10(val: Decimal) -> Decimal:
    """Rounds to the nearest multiple of ten rupees."""
    return (val / D('10')).quantize(D('1'), rounding=ROUND_HALF_UP) * D('10')


def _compute_hra_exemption(data: TaxInput) -> Decimal:
    """HRA exemption under Section 10(13A) and Rule 2A."""
    if data.hra_received <= 0 or data.rent_paid <= 0:
        return D('0')
    rent_minus_10 = data.rent_paid - data.basic_da * D('0.10')
    metro = {'bombay', 'mumbai', 'calcutta', 'kolkata', 'delhi', 'madras', 'chennai'}
    fraction = D('0.50') if data.city.strip().lower() in metro else D('0.40')
    return max(D('0'), min(data.hra_received, max(D('0'), rent_minus_10), data.basic_da * fraction))


def _compute_deductions_old(data: TaxInput):
    """All allowed deductions for the old regime."""
    steps = [Step(rule="Section 16(ia)", amount=D('50000'), clause="Standard deduction")]

    def add(rule, amount, clause):
        if amount > 0:
            steps.append(Step(rule=rule, amount=amount, clause=clause))

    add("Section 10(13A)", _compute_hra_exemption(data), "HRA exemption")
    add("Section 80C", min(data.sec_80c, D('150000')), "PPF/EPF/ELSS etc.")
    add("Section 80CCD(1B)", min(data.nps_80ccd_1b, D('50000')), "NPS contribution")

    # FIX 3: preventive check-up total 5,000 (80D(2A))
    preventive_left = D('5000')
    sec_80d = D('0')
    for paid, check, senior in ((data.health_self, data.preventive_self, data.self_senior),
                                (data.health_parents, data.preventive_parents, data.parents_senior)):
        limit = D('50000') if senior else D('25000')
        premium = min(paid - check, limit)
        used = min(check, preventive_left, limit - premium)
        preventive_left -= used
        sec_80d += premium + used
    add("Section 80D", sec_80d, "Health insurance and check-up")

    loan_limit = D('200000') if data.home_loan_2lakh else D('30000')
    add("Section 24(b)", min(data.home_loan_interest, loan_limit), "Self-occupied property interest")
    return sum(s.amount for s in steps), steps


def _compute_deductions_new(data: TaxInput):
    """New regime: only standard deduction (115BAC)."""
    return D('75000'), [Step(rule="Section 16(ia)", amount=D('75000'), clause="New regime standard deduction")]


def _slabs(income, bands, name):
    """bands: (start, end ya None, rate). Har slab ka ek trace step."""
    tax, steps = D('0'), []
    for start, end, rate in bands:
        top = income if end is None else min(income, D(end))
        if top > D(start):
            part = (top - D(start)) * D(rate)
            tax += part
            steps.append(Step(rule=name, amount=part, clause=f"{int(D(rate) * 100)}% above {start}"))
    return tax, steps


def _compute_slab_tax_old(taxable_income: Decimal, age: int, resident: bool):
    # FIX 1: 80+ slab mein 1,00,000 do baar jud raha tha
    if resident and age >= 80:
        bands = [(500000, 1000000, '0.20'), (1000000, None, '0.30')]
    elif resident and age >= 60:
        bands = [(300000, 500000, '0.05'), (500000, 1000000, '0.20'), (1000000, None, '0.30')]
    else:
        bands = [(250000, 500000, '0.05'), (500000, 1000000, '0.20'), (1000000, None, '0.30')]
    return _slabs(taxable_income, bands, "Old Regime Slab")


def _compute_slab_tax_new(taxable_income: Decimal):
    bands = [(300000, 700000, '0.05'), (700000, 1000000, '0.10'), (1000000, 1200000, '0.15'),
             (1200000, 1500000, '0.20'), (1500000, None, '0.30')]
    return _slabs(taxable_income, bands, "New Regime Slab")


def _compute_rebate(tax: Decimal, taxable_income: Decimal, resident: bool, is_new: bool):
    """Section 87A rebate."""
    # FIX 2: non-resident ko rebate nahi
    if tax <= 0 or not resident:
        return D('0'), []

    rebate, clause = D('0'), ""
    if not is_new:
        if taxable_income <= D('500000'):
            rebate, clause = min(tax, D('12500')), "Old regime rebate"
    elif taxable_income <= D('700000'):
        rebate, clause = min(tax, D('25000')), "New regime rebate"
    elif taxable_income <= D('727770') and tax > taxable_income - D('700000'):
        rebate, clause = tax - (taxable_income - D('700000')), "New regime rebate marginal relief"

    steps = [Step(rule="Section 87A", amount=rebate, clause=clause)] if rebate else []
    return rebate, steps


def _compute_surcharge(tax_after_rebate, taxable_income, is_new, slab_tax_at):
    """Surcharge and marginal relief."""
    rate = D('0')
    for limit, band_rate in ((5000000, '0.10'), (10000000, '0.15'), (20000000, '0.25'),
                             (50000000, '0.25' if is_new else '0.37')):
        if taxable_income > limit:
            rate = D(band_rate)
    if tax_after_rebate <= 0 or rate == 0:
        return D('0'), []

    surcharge = tax_after_rebate * rate
    # FIX 4: marginal relief (pehle sirf "pass" tha). (threshold, usse neeche wala rate)
    bands = [(5000000, '0'), (10000000, '0.10'), (20000000, '0.15')]
    if not is_new:
        bands.append((50000000, '0.25'))
    threshold, lower = [b for b in bands if taxable_income > b[0]][-1]
    most = slab_tax_at(D(threshold)) * (1 + D(lower)) + (taxable_income - threshold)
    surcharge = min(surcharge, max(most - tax_after_rebate, D('0')))
    return surcharge, [Step(rule="Surcharge", amount=surcharge, clause="First Schedule, with marginal relief")]


def _regime(data: TaxInput, is_new: bool) -> RegimeResult:
    if is_new:
        deductions, steps = _compute_deductions_new(data)
        slab = _compute_slab_tax_new
    else:
        deductions, steps = _compute_deductions_old(data)
        slab = lambda x: _compute_slab_tax_old(x, data.age, data.resident)

    income = _round_to_10(max(D('0'), data.gross_salary - deductions))
    tax, slab_steps = slab(income)
    rebate, rebate_steps = _compute_rebate(tax, income, data.resident, is_new)
    after_rebate = max(D('0'), tax - rebate)
    surcharge, surcharge_steps = _compute_surcharge(after_rebate, income, is_new, lambda x: slab(x)[0])
    before_cess = after_rebate + surcharge
    cess = (before_cess * D('0.04')).quantize(D('1'), rounding=ROUND_HALF_UP)
    total = _round_to_10(before_cess + cess)

    trace = steps + [Step(rule="Taxable Income", amount=income, clause="Rounded taxable income (288A)")]
    trace += slab_steps + rebate_steps + surcharge_steps
    if cess > 0:
        trace.append(Step(rule="Health and Education Cess", amount=cess, clause="4% cess"))
    trace.append(Step(rule="Rounding", amount=total, clause="Section 288B rounded total tax"))
    return RegimeResult(taxable_income=income, slab_tax=tax, rebate=rebate, surcharge=surcharge,
                        cess=cess, total_tax=total, trace=trace)


def calculate(data: TaxInput) -> TaxOutput:
    return TaxOutput(old=_regime(data, False), new=_regime(data, True))