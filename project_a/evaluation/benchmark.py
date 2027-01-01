"""Engine A aur C ka benchmark (API nahi lagti): accuracy, 10-run, latency, trace."""

import importlib
import json
import platform
import re
import statistics
import time
from decimal import Decimal
from pathlib import Path

from project_a.engines.rules import RULES, pick_slabs
from project_a.models.tax_input import TaxInput

DATA = Path(__file__).parent.parent / "datasets"
SECTION = re.compile(r"Schedule|Finance Act|Section \d|\b\d{1,3}[A-Z]{1,4}\b|16\(|24\(|\b288")


def load(name, year):
    """Compiled engine har saal ka alag hota hai."""
    if name == "compiled":
        name = f"compiled_fy{year.replace('-', '_')}"
    return importlib.import_module(f"project_a.engines.{name}").calculate


def slab_parts(data, regime, income):
    """Har slab ka expected tax, trace mein dhoondne ke liye."""
    slabs = pick_slabs(data, regime, RULES[data.financial_year])
    ends = [start for start, _ in slabs[1:]] + [10**12]
    parts = [Decimal(min(income, end) - start) * rate / 100 for (start, rate), end in zip(slabs, ends)
             if income > start]
    return [p for p in parts if p > 0]


def run(name, cases):
    passed = stable = working = 0
    sections = steps = 0
    times = []
    for case in cases:
        data = TaxInput(**case["input"])
        outputs = set()
        try:
            calculate = load(name, data.financial_year)
            for _ in range(10):
                start = time.perf_counter()
                result = calculate(data)
                times.append((time.perf_counter() - start) * 1000)
                outputs.add(result.model_dump_json())
        except Exception as error:
            print(name, case["id"], "ERROR", repr(error)[:80])
            continue

        passed += (result.old.total_tax, result.new.total_tax) == (case["expected_old"], case["expected_new"])
        stable += len(outputs) == 1

        shown = True
        for regime, r in (("old", result.old), ("new", result.new)):
            amounts = [s.amount for s in r.trace]
            shown &= all(part in amounts for part in slab_parts(data, regime, r.taxable_income))
            steps += len(r.trace)
            sections += sum(bool(SECTION.search(f"{s.rule} {s.clause}")) for s in r.trace)
        working += shown

    n = len(cases)
    return {
        "cases": n,
        "accuracy": f"{passed}/{n}",
        "same_output_10_runs": f"{stable}/{n}",
        "mean_ms": round(statistics.mean(times), 3) if times else None,
        "p95_ms": round(statistics.quantiles(times, n=20)[-1], 3) if times else None,
        "per_slab_working": f"{working}/{n}",
        "steps_with_section": f"{sections}/{steps}",
        "api_cost_per_1000": 0,
    }


if __name__ == "__main__":
    cases = json.loads((DATA / "tax_cases.json").read_text())
    report = {"python": platform.python_version(), "machine": platform.platform(),
              "rules": run("rules", cases), "compiled": run("compiled", cases)}
    (DATA / "benchmark.json").write_text(json.dumps(report, indent=1))
    print(json.dumps(report, indent=1))