from decimal import Decimal, ROUND_HALF_UP
from project_a.models.tax_input import TaxInput
from project_a.models.tax_output import Step, RegimeResult, TaxOutput

def _d(val) -> Decimal:
    """Convert input to Decimal securely."""
    if val is None:
        return Decimal('0')
    return Decimal(str(val))

def _round_10(val: Decimal) -> Decimal:
    """Round to nearest multiple of 10 as per sections 288A and 288B."""
    remainder = val % Decimal('10')
    if remainder >= Decimal('5'):
        return val + (Decimal('10') - remainder)
    else:
        return val - remainder

def _compute_hra_exemption(data: TaxInput) -> Decimal:
    """Compute HRA exemption under Section 10(13A) and Rule 2A."""
    hra_received = _d(data.hra_received)
    if hra_received <= 0:
        return Decimal('0')
    
    rent_paid = _d(data.rent_paid)
    basic_da = _d(data.basic_da)
    
    if rent_paid <= 0:
        return Decimal('0')
        
    # (a) Actual HRA received
    cond_a = hra_received
    
    # (b) Rent paid minus 10% of basic_da
    cond_b = max(Decimal('0'), rent_paid - (basic_da * Decimal('0.10')))
    
    # (c) 50% for metro (Bombay, Calcutta, Delhi, Madras), 40% for others
    city_lower = data.city.strip().lower()
    metro_cities = {"bombay", "calcutta", "delhi", "madras", "mumbai", "kolkata", "chennai"}
    if city_lower in metro_cities:
        cond_c = basic_da * Decimal('0.50')
    else:
        cond_c = basic_da * Decimal('0.40')
        
    return min(cond_a, cond_b, cond_c)

def _compute_80d(data: TaxInput) -> Decimal:
    """Compute section 80D health insurance and medical deductions."""
    # Self / Family deduction
    self_limit = Decimal('50000') if data.self_senior else Decimal('25000')
    health_self = _d(data.health_self)
    preventive_self = _d(data.preventive_self)
    
    # Preventive check-up is capped at 5000 within the overall self limit
    capped_prev_self = min(preventive_self, Decimal('5000'), max(Decimal('0'), self_limit - max(Decimal('0'), health_self - preventive_self)))
    actual_self_ins = max(Decimal('0'), health_self - preventive_self)
    allowed_self = min(self_limit, actual_self_ins + capped_prev_self)
    
    # Parents deduction
    parents_limit = Decimal('50000') if data.parents_senior else Decimal('25000')
    health_parents = _d(data.health_parents)
    preventive_parents = _d(data.preventive_parents)
    
    capped_prev_parents = min(preventive_parents, Decimal('5000') - capped_prev_self, max(Decimal('0'), parents_limit - max(Decimal('0'), health_parents - preventive_parents)))
    actual_parents_ins = max(Decimal('0'), health_parents - preventive_parents)
    allowed_parents = min(parents_limit, actual_parents_ins + capped_prev_parents)
    
    return allowed_self + allowed_parents

def _compute_old_regime(data: TaxInput) -> RegimeResult:
    trace = []
    gross_salary = _d(data.gross_salary)
    
    # Standard deduction under section 16(ia) - 50,000 for old regime
    std_deduction = Decimal('50000')
    trace.append(Step(rule="Section 16(ia)", amount=std_deduction, clause="Standard deduction"))
    
    # HRA exemption
    hra_exemp = _compute_hra_exemption(data)
    if hra_exemp > 0:
        trace.append(Step(rule="Section 10(13A)", amount=hra_exemp, clause="HRA exemption"))
        
    salary_after_deductions = max(Decimal('0'), gross_salary - std_deduction - hra_exemp)
    
    # Section 24(b) Home loan interest (max 2,000,000 for self-occupied if qualified)
    hl_interest = _d(data.home_loan_interest)
    if hl_interest > 0:
        # Wait, simple check for home_loan_2lakh boolean flag
        if data.home_loan_2lakh:
            hl_allowed = min(hl_interest, Decimal('200000'))
        else:
            hl_allowed = min(hl_interest, Decimal('30000'))
        trace.append(Step(rule="Section 24(b)", amount=hl_allowed, clause="Home loan interest deduction"))
    else:
        hl_allowed = Decimal('0')
        
    income_from_hp = -hl_allowed
    
    # Chapter VI-A deductions
    sec_80c = min(_d(data.sec_80c), Decimal('150000'))
    if sec_80c > 0:
        trace.append(Step(rule="Section 80C", amount=sec_80c, clause="80C deduction"))
        
    nps_80ccd = min(_d(data.nps_80ccd_1b), Decimal('50000'))
    if nps_80ccd > 0:
        trace.append(Step(rule="Section 80CCD(1B)", amount=nps_80ccd, clause="NPS deduction"))
        
    ded_80d = _compute_80d(data)
    if ded_80d > 0:
        trace.append(Step(rule="Section 80D", amount=ded_80d, clause="Health insurance deduction"))
        
    total_deductions_vi_a = sec_80c + nps_80ccd + ded_80d
    
    gross_total_income = salary_after_deductions + income_from_hp
    taxable_income_raw = max(Decimal('0'), gross_total_income - total_deductions_vi_a)
    taxable_income = _round_10(taxable_income_raw)
    trace.append(Step(rule="Section 288A", amount=taxable_income, clause="Rounded total income"))
    
    # Slab tax calculation (Old Regime FY 2024-25 / standard slabs)
    age = data.age
    resident = data.resident
    
    if resident and age >= 80:
        # Super senior citizen slab
        if taxable_income <= Decimal('500000'):
            slab_tax = Decimal('0')
        elif taxable_income <= Decimal('1000000'):
            slab_tax = (taxable_income - Decimal('500000')) * Decimal('0.20')
        else:
            slab_tax = Decimal('100000') + (taxable_income - Decimal('1000000')) * Decimal('0.30')
    elif resident and age >= 60:
        # Senior citizen slab
        if taxable_income <= Decimal('300000'):
            slab_tax = Decimal('0')
        elif taxable_income <= Decimal('500000'):
            slab_tax = (taxable_income - Decimal('300000')) * Decimal('0.05')
        elif taxable_income <= Decimal('1000000'):
            slab_tax = Decimal('10000') + (taxable_income - Decimal('500000')) * Decimal('0.20')
        else:
            slab_tax = Decimal('110000') + (taxable_income - Decimal('1000000')) * Decimal('0.30')
    else:
        # Normal individual slab
        if taxable_income <= Decimal('250000'):
            slab_tax = Decimal('0')
        elif taxable_income <= Decimal('500000'):
            slab_tax = (taxable_income - Decimal('250000')) * Decimal('0.05')
        elif taxable_income <= Decimal('1000000'):
            slab_tax = Decimal('12500') + (taxable_income - Decimal('500000')) * Decimal('0.20')
        else:
            slab_tax = Decimal('112500') + (taxable_income - Decimal('1000000')) * Decimal('0.30')
            
    trace.append(Step(rule="First Schedule Part III", amount=slab_tax, clause="Slab tax computed"))
    
    # Rebate under section 87A (Old regime: resident, total income <= 5,00,000, max 12,500)
    rebate = Decimal('0')
    if resident and taxable_income <= Decimal('500000'):
        rebate = min(slab_tax, Decimal('12500'))
    trace.append(Step(rule="Section 87A", amount=rebate, clause="Rebate under old regime"))
    
    tax_after_rebate = max(Decimal('0'), slab_tax - rebate)
    
    # Surcharge (Old regime, if taxable_income > 50,000,000 etc., standard thresholds)
    surcharge = Decimal('0')
    if taxable_income > Decimal('50000000'):
        surcharge = tax_after_rebate * Decimal('0.37')
    elif taxable_income > Decimal('20000000'):
        surcharge = tax_after_rebate * Decimal('0.25')
    elif taxable_income > Decimal('10000000'):
        surcharge = tax_after_rebate * Decimal('0.15')
    elif taxable_income > Decimal('5000000'):
        surcharge = tax_after_rebate * Decimal('0.10')
        
    surcharge = _relief(tax_after_rebate, surcharge, taxable_income, False)
    if surcharge > 0:
        trace.append(Step(rule="Finance Act Surcharge", amount=surcharge, clause="Surcharge computed"))
        
    tax_plus_surcharge = tax_after_rebate + surcharge
    
    # Health and Education Cess @ 4%
    cess = (tax_plus_surcharge * Decimal('0.04')).quantize(Decimal('1'), rounding=ROUND_HALF_UP)
    trace.append(Step(rule="Health and Education Cess", amount=cess, clause="Cess @ 4%"))
    
    total_tax_raw = tax_plus_surcharge + cess
    total_tax = _round_10(total_tax_raw)
    trace.append(Step(rule="Section 288B", amount=total_tax, clause="Rounded total tax liability"))
    
    return RegimeResult(
        taxable_income=taxable_income,
        slab_tax=slab_tax,
        rebate=rebate,
        surcharge=surcharge,
        cess=cess,
        total_tax=total_tax,
        trace=trace
    )

def _compute_new_regime(data: TaxInput) -> RegimeResult:
    trace = []
    gross_salary = _d(data.gross_salary)
    
    # Standard deduction under section 16(ia) - 75,000 for new regime (FY 2025-26)
    std_deduction = Decimal('75000')
    trace.append(Step(rule="Section 16(ia) Proviso", amount=std_deduction, clause="Standard deduction new regime"))
    
    salary_after_deductions = max(Decimal('0'), gross_salary - std_deduction)
    
    # Under new regime, exemptions like HRA, LTA, standard 24(b) for self-occupied, and most 80 deductions are NOT allowed.
    # Only 80CCD(2), 80CCH(2), 80JJAA are allowed. We assume no other inputs qualify.
    taxable_income_raw = salary_after_deductions
    taxable_income = _round_10(taxable_income_raw)
    trace.append(Step(rule="Section 288A", amount=taxable_income, clause="Rounded total income new regime"))
    
    # Slab tax calculation for FY 2025-26 under section 115BAC(1A):
    # Up to 4L: Nil
    # 4L to 8L: 5%
    # 8L to 12L: 10%
    # 12L to 16L: 15%
    # 16L to 20L: 20%
    # 20L to 24L: 25%
    # Above 24L: 30%
    slab_tax = Decimal('0')
    if taxable_income <= Decimal('400000'):
        slab_tax = Decimal('0')
    elif taxable_income <= Decimal('800000'):
        slab_tax = (taxable_income - Decimal('400000')) * Decimal('0.05')
    elif taxable_income <= Decimal('1200000'):
        slab_tax = Decimal('20000') + (taxable_income - Decimal('800000')) * Decimal('0.10')
    elif taxable_income <= Decimal('1600000'):
        slab_tax = Decimal('20000') + Decimal('40000') + (taxable_income - Decimal('1200000')) * Decimal('0.15')
    elif taxable_income <= Decimal('2000000'):
        slab_tax = Decimal('20000') + Decimal('40000') + Decimal('60000') + (taxable_income - Decimal('1600000')) * Decimal('0.20')
    elif taxable_income <= Decimal('2400000'):
        slab_tax = Decimal('20000') + Decimal('40000') + Decimal('60000') + Decimal('80000') + (taxable_income - Decimal('2000000')) * Decimal('0.25')
    else:
        slab_tax = Decimal('20000') + Decimal('40000') + Decimal('60000') + Decimal('80000') + Decimal('100000') + (taxable_income - Decimal('2400000')) * Decimal('0.30')
        
    trace.append(Step(rule="Section 115BAC(1A)", amount=slab_tax, clause="New regime slab tax computed"))
    
    # Section 87A rebate for new regime (FY 2025-26, Finance Act 2025 amendments):
    # Maximum rebate of Rs. 60,000 if total income does not exceed Rs. 12,00,000.
    # Marginal relief if total income exceeds 12,00,000 up to where tax payable exceeds (total income - 12,00,000).
    rebate = Decimal('0')
    limit_87a = Decimal('1200000')
    max_rebate = Decimal('60000')
    
    if not data.resident:
        rebate = Decimal('0')
    elif taxable_income <= limit_87a:
        rebate = min(slab_tax, max_rebate)
    else:
        # Marginal relief under section 87A for new regime
        excess_income = taxable_income - limit_87a
        tax_payable_normal = slab_tax
        if tax_payable_normal > excess_income:
            potential_rebate = tax_payable_normal - excess_income
            rebate = min(max_rebate, potential_rebate)
            if rebate < 0:
                rebate = Decimal('0')
                
    trace.append(Step(rule="Section 87A (New Regime)", amount=rebate, clause="Rebate and marginal relief"))
    
    tax_after_rebate = max(Decimal('0'), slab_tax - rebate)
    
    # Surcharge under new regime
    surcharge = Decimal('0')
    if taxable_income > Decimal('50000000'):
        surcharge = tax_after_rebate * Decimal('0.25')
    elif taxable_income > Decimal('20000000'):
        surcharge = tax_after_rebate * Decimal('0.25')
    elif taxable_income > Decimal('10000000'):
        surcharge = tax_after_rebate * Decimal('0.15')
    elif taxable_income > Decimal('5000000'):
        surcharge = tax_after_rebate * Decimal('0.10')
        
    surcharge = _relief(tax_after_rebate, surcharge, taxable_income, True)
    if surcharge > 0:
        trace.append(Step(rule="Finance Act Surcharge (New Regime)", amount=surcharge, clause="Surcharge computed"))
        
    tax_plus_surcharge = tax_after_rebate + surcharge
    
    # Health and Education Cess @ 4%
    cess = (tax_plus_surcharge * Decimal('0.04')).quantize(Decimal('1'), rounding=ROUND_HALF_UP)
    trace.append(Step(rule="Health and Education Cess", amount=cess, clause="Cess @ 4%"))
    
    total_tax_raw = tax_plus_surcharge + cess
    total_tax = _round_10(total_tax_raw)
    trace.append(Step(rule="Section 288B", amount=total_tax, clause="Rounded total tax liability"))
    
    return RegimeResult(
        taxable_income=taxable_income,
        slab_tax=slab_tax,
        rebate=rebate,
        surcharge=surcharge,
        cess=cess,
        total_tax=total_tax,
        trace=trace
    )

def calculate(data: TaxInput) -> TaxOutput:
    """Calculate tax for FY 2025-26 under both old and new regimes."""
    old_res = _compute_old_regime(data)
    new_res = _compute_new_regime(data)
    return TaxOutput(old=old_res, new=new_res)


def _relief(tax, surcharge, income, is_new):
    """Threshold ke upar extra tax, extra income se zyada nahi. Yahan sab top 30% slab mein hain."""
    bands = [(5000000, '0'), (10000000, '0.10'), (20000000, '0.15')]
    if not is_new:
        bands.append((50000000, '0.25'))
    passed = [b for b in bands if income > b[0]]
    if not passed:
        return surcharge
    threshold, lower = passed[-1]
    extra = income - threshold
    at_threshold = (tax - extra * Decimal('0.30')) * (1 + Decimal(lower))
    return min(surcharge, max(at_threshold + extra - tax, Decimal('0')))
