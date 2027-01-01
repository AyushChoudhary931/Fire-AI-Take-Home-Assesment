"""Use: python -m project_a.tests.run_cases [rules | compiled_fy2024_25]"""

import importlib
import json
import re
import sys
from pathlib import Path

from project_a.models.tax_input import TaxInput

name = sys.argv[1] if len(sys.argv) > 1 else "rules"
calculate = importlib.import_module(f"project_a.engines.{name}").calculate

cases = json.loads((Path(__file__).parent.parent / "datasets" / "tax_cases.json").read_text())
# compiled engine ek hi saal ka hota hai
year = re.search(r"fy(\d{4})_(\d\d)", name)
if year:
    cases = [c for c in cases if c["input"]["financial_year"] == "-".join(year.groups())]
failed, errors = {}, 0
for case in cases:
    try:
        r = calculate(TaxInput(**case["input"]))
        got = (r.old.total_tax, r.new.total_tax)
    except Exception as error:
        got, errors = f"ERROR {error!r}", errors + 1
    want = (case["expected_old"], case["expected_new"])
    if got != want:
        failed[case["group"]] = failed.get(case["group"], 0) + 1
        print(case["id"], case["group"], "got", got, "expected", want)

total_failed = sum(failed.values())
print(f"\n{name}: {len(cases) - total_failed}/{len(cases)} passed")
print("Failed by group:", failed)
print("Errors:", errors, "| Silent wrong answers:", total_failed - errors)