"""Use: python -m project_a.run_all  (saved LLM replies use hote hain)"""

import importlib.util
import json
import subprocess
import sys
from importlib.machinery import SourceFileLoader
from pathlib import Path

DATA = Path(__file__).parent / "datasets"


def step(title, module, *args):
    print(f"\n===== {title} =====", flush=True)
    subprocess.run([sys.executable, "-m", f"project_a.{module}", *args], check=False)


def original_score(file, year):
    """Review se pehle wala compiled code (baseline numbers)."""
    from project_a.models.tax_input import TaxInput

    loader = SourceFileLoader(file.split(".")[0], str(DATA / file))
    module = importlib.util.module_from_spec(importlib.util.spec_from_loader(loader.name, loader))
    loader.exec_module(module)
    cases = [c for c in json.loads((DATA / "tax_cases.json").read_text())
             if c["input"]["financial_year"] == year]
    passed = errors = 0
    for case in cases:
        try:
            r = module.calculate(TaxInput(**case["input"]))
            passed += (r.old.total_tax, r.new.total_tax) == (case["expected_old"], case["expected_new"])
        except Exception:
            errors += 1
    print(f"{file} ({year}): {passed}/{len(cases)} passed, {errors} errors")


if __name__ == "__main__":
    step("Test cases", "tests.make_cases")
    step("Engine A", "tests.run_cases")
    step("Engine C 2024-25 (reviewed)", "tests.run_cases", "compiled_fy2024_25")
    step("Engine C 2025-26 (reviewed)", "tests.run_cases", "compiled_fy2025_26")
    print("\n===== Engine C before review =====")
    original_score("compiled_original.py.txt", "2024-25")
    original_score("compiled_2025_original.py.txt", "2025-26")
    step("Benchmark A and C", "evaluation.benchmark")
    step("Parser (50 cases)", "evaluation.eval_parser")
    step("Engine B", "evaluation.eval_llm")