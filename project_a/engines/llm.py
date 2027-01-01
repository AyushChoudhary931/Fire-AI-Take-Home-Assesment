"""Engine B: har request pe LLM official rule text padh ke tax nikalta hai.

Rules engine se koi correction nahi, warna comparison unfair hoga.
"""

import json
import os
from pathlib import Path

from project_a.models.tax_input import TaxInput
from project_a.models.tax_output import TaxOutput

def rule_file(year):
    name = f"official_rules_fy{year.replace('-', '_')}.md"
    return Path(__file__).parent.parent / "sources" / name

PROMPT = """You are computing Indian income tax for a salaried individual.
Use ONLY the official rule text below. All amounts are annual rupees.
Compute both the old and the new regime for the given financial year.
In "trace", list each step with its amount and the section it comes from.
Return only JSON that matches this schema:
%s

OFFICIAL RULE TEXT:
%s

USER INPUT:
%s
"""


def call_gemini(prompt):
    from dotenv import load_dotenv
    from google import genai

    load_dotenv()
    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    response = client.models.generate_content(
        model=os.getenv("GEMINI_MODEL", "gemini-3.8-flash"),
        contents=prompt,
        config={"response_mime_type": "application/json", "temperature": 0},
    )
    return response.text


def build_prompt(data: TaxInput):
    rules = rule_file(data.financial_year).read_text(encoding="utf-8")
    if not rules.strip():
        raise ValueError("rule text file khaali hai")
    if "PENDING:" in rules:
        raise ValueError("rule text adhoora hai, PENDING sections bharo")
    schema = json.dumps(TaxOutput.model_json_schema())
    return PROMPT % (schema, rules, data.model_dump_json())


def calculate(data: TaxInput, llm=call_gemini) -> TaxOutput:
    # Galat JSON aaye toh error uthega; benchmark use failure ginega
    return TaxOutput.model_validate_json(llm(build_prompt(data)))