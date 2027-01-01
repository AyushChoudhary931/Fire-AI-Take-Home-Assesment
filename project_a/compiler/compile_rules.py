"""Engine C: LLM rule text ko EK BAAR Python code mein badalta hai.

Compiler ko Engine A ka code, rules.yaml ya test answers NAHI dikhate.
"""

import json
import os
import re
import sys
import time
from pathlib import Path

from project_a.engines.llm import rule_file
from project_a.models.tax_input import TaxInput
from project_a.models.tax_output import TaxOutput

ENGINES = Path(__file__).parent.parent / "engines"

PROMPT = """Write a Python module that computes Indian income tax for a salaried individual
for FY %s, using ONLY the official rule text below.

Requirements:
- Define: calculate(data: TaxInput) -> TaxOutput, computing both old and new regimes.
- Imports: from decimal import Decimal, ROUND_HALF_UP
  from project_a.models.tax_input import TaxInput
  from project_a.models.tax_output import Step, RegimeResult, TaxOutput
- Use Decimal for all money. No file, network or other imports.
- Add one trace Step (rule, amount, clause) for every deduction, every slab, rebate,
  surcharge, cess and rounding.
- Plain small functions with short comments. Return only the Python code.

Input meaning: all amounts are annual rupees. gross_salary includes HRA. basic_da is basic
plus qualifying dearness allowance. preventive_* is already included in health_*.
home_loan_2lakh is True if the self-occupied home loan qualifies for the higher limit.

INPUT SCHEMA:
%s

OUTPUT SCHEMA:
%s

OFFICIAL RULE TEXT:
%s
"""


def call_gemini_text(prompt):
    # Engine B wala call JSON mode mein hai; yahan plain text (code) chahiye
    from dotenv import load_dotenv
    from google import genai

    load_dotenv()
    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    response = client.models.generate_content(
        model=os.getenv("GEMINI_MODEL", "gemini-3.8-flash"),
        contents=prompt,
        config={"temperature": 0},
    )
    return response.text


def compile_rules(year, llm=call_gemini_text, out=None):
    out = out or ENGINES / f"compiled_fy{year.replace('-', '_')}.py"
    # Review ke baad ke manual fixes overwrite na ho jayein
    if out.exists():
        raise SystemExit(f"{out.name} pehle se hai. Dobara compile karna ho toh rename karo.")

    prompt = PROMPT % (
        year,
        json.dumps(TaxInput.model_json_schema()),
        json.dumps(TaxOutput.model_json_schema()),
        rule_file(year).read_text(encoding="utf-8"),
    )
    start = time.time()
    reply = llm(prompt)
    seconds = time.time() - start

    block = re.search(r"```(?:python)?\s*\n(.*?)```", reply, re.DOTALL)
    code = block.group(1) if block else reply
    out.write_text(code, encoding="utf-8")
    print(f"Saved {out.name} in {seconds:.1f}s. Chalane se pehle padho.")


if __name__ == "__main__":
    compile_rules(sys.argv[1])  # jaise: 2025-26