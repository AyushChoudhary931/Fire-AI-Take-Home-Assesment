"""Engine C (2025-26) ke review fixes. Original copy se padhta hai, toh dobara chala sakte ho."""

from pathlib import Path

root = Path(__file__).parent.parent
code = (root / "datasets" / "compiled_2025_original.py.txt").read_text(encoding="utf-8-sig")


def replace(old, new, count=1):
    global code
    assert code.count(old) == count, f"expected {count}: {old!r} mila {code.count(old)}"
    code = code.replace(old, new)


# 1. Jo method exist nahi karta, wo line hatao (asli logic neeche hai)
replace("        hl_limit = Decimal('200000') if data.home_loan_2k_if_applicable(data.home_loan_2lakh) else Decimal('30000')\n", "")

# 2. Preventive check-up: self + parents milake 5,000
replace("capped_prev_self = min(preventive_self, Decimal('5000'))",
        "capped_prev_self = min(preventive_self, Decimal('5000'), max(Decimal('0'), self_limit - max(Decimal('0'), health_self - preventive_self)))")
replace("capped_prev_parents = min(preventive_parents, Decimal('5000'))",
        "capped_prev_parents = min(preventive_parents, Decimal('5000') - capped_prev_self, max(Decimal('0'), parents_limit - max(Decimal('0'), health_parents - preventive_parents)))")

# 3. Non-resident ko rebate nahi
replace("    if taxable_income <= limit_87a:\n",
        "    if not data.resident:\n        rebate = Decimal('0')\n    elif taxable_income <= limit_87a:\n")

# 4. New regime mein 37% nahi, 25% (old regime waisa hi)
old_part, new_part = code.split("def _compute_new_regime")
assert new_part.count("Decimal('0.37')") == 1
code = old_part + "def _compute_new_regime" + new_part.replace("Decimal('0.37')", "Decimal('0.25')")

# 5. Surcharge marginal relief
old_part, new_part = code.split("def _compute_new_regime")
line = "    if surcharge > 0:\n"
assert old_part.count(line) == 1 and new_part.count(line) == 1
old_part = old_part.replace(line, "    surcharge = _relief(tax_after_rebate, surcharge, taxable_income, False)\n" + line)
new_part = new_part.replace(line, "    surcharge = _relief(tax_after_rebate, surcharge, taxable_income, True)\n" + line)
code = old_part + "def _compute_new_regime" + new_part

code += '''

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
'''
(root / "engines" / "compiled_fy2025_26.py").write_text(code, encoding="utf-8")
print("fixed")