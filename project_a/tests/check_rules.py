from project_a.engines.rules import calculate
from project_a.models.tax_input import TaxInput

# (naam, input, expected new, expected old)
CASES = [
    ("C01", dict(gross_salary=775000), 0, 59800),
    ("C02", dict(gross_salary=785000), 10400, 61880),
    ("C03", dict(gross_salary=1200000), 71500, 163800),
    ("HRA", dict(gross_salary=1200000, basic_da=600000, hra_received=240000,
                 rent_paid=300000, city="Delhi"), 71500, 98280),
    ("CAPS", dict(gross_salary=1200000, sec_80c=200000, nps_80ccd_1b=60000, health_self=30000,
                  health_parents=60000, parents_senior=True, home_loan_interest=250000), 71500, 49400),
    ("PREVENTIVE", dict(gross_salary=1200000, health_self=22000, preventive_self=8000), 71500, 157870),
    ("SUR_RELIEF", dict(gross_salary=5085000), 1248000, 1401400),
    ("SUR_10", dict(gross_salary=6075000), 1704560, 1853280),
    ("SUR_TOP", dict(gross_salary=60075000), 22997000, 25389940),
]

for name, fields, new, old in CASES:
    r = calculate(TaxInput(financial_year="2024-25", age=30, resident=True, **fields))
    got = (r.new.total_tax, r.old.total_tax)
    print(name, *got, "PASS" if got == (new, old) else f"FAIL, expected {new} {old}")