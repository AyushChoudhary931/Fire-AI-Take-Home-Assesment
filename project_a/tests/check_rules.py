from project_a.engines.rules import calculate
from project_a.models.tax_input import TaxInput
for gross, new, old in [(775000, 0, 59800), (785000, 10400, 61880), (1200000, 71500, 163800)]:
    r = calculate(TaxInput(financial_year="2024-25", age=30, resident=True, gross_salary=gross))
    print(gross, r.new.total_tax, r.old.total_tax, "PASS" if (r.new.total_tax, r.old.total_tax) == (new, old) else "FAIL")