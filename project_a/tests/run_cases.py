import json
from pathlib import Path

from project_a.engines.rules import calculate
from project_a.models.tax_input import TaxInput

cases = json.loads((Path(__file__).parent.parent / "datasets" / "tax_cases.json").read_text())
failed = 0
for case in cases:
    r = calculate(TaxInput(**case["input"]))
    got = (r.old.total_tax, r.new.total_tax)
    want = (case["expected_old"], case["expected_new"])
    if got != want:
        failed += 1
        print(case["id"], case["group"], "got", got, "expected", want)
print(f"{len(cases) - failed}/{len(cases)} passed")