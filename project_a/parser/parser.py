"""Free text se TaxInput. Gemini sirf facts nikalta hai, faisla code karta hai."""

import json
import os

from pydantic import ValidationError

from project_a.models.tax_input import TaxInput

REQUIRED = ["financial_year", "age", "resident", "gross_salary"]

MIN_YEARLY_SALARY = 300000  # isse kam bina period ke ho toh monthly ho sakti hai

PROMPT = """Extract salary tax facts from the user text (English or Hinglish).
Return only JSON: {"values": {}, "unclear": [], "others_confirmed": false}

Rules:
- Put in "values" only what the user clearly stated. Never guess or assume.
- Allowed keys: %s
- Money keys: {"amount": rupees, "period": "yearly", "monthly", or null if the text does not say}. Do not multiply.
- financial_year is "2024-25" or "2025-26". resident is true/false. age is a number.
- "unclear": key names that are contradictory, ambiguous (e.g. two different salaries,
  in-hand salary), or mentioned without an amount. A missing period alone is not unclear. Do not also put them in "values".
- "others_confirmed": true only if the user says there are no other deductions or claims.

User text:
""" % ", ".join(TaxInput.model_fields)


def call_gemini(text):
    from dotenv import load_dotenv
    from google import genai

    load_dotenv()
    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    response = client.models.generate_content(
        model=os.getenv("GEMINI_MODEL", "gemini-3.8-flash"),
        contents=PROMPT + text,
        config={"response_mime_type": "application/json", "temperature": 0},
    )
    return response.text


def parse(text, llm=call_gemini):
    """Return: (TaxInput, []) ya (None, [jin fields ke baare mein poochhna hai])."""
    try:
        reply = json.loads(llm(text))
        ask = set(reply.get("unclear", []))
        values = {}
        for key, value in reply["values"].items():
            if isinstance(value, dict):  # paisa: monthly ko yahan code yearly banata hai
                period, amount = value.get("period"), value["amount"]
                # Policy: period na ho toh rent aur chhoti salary pe poochho, baaki yearly
                if period is None and (key == "rent_paid" or
                                       (key == "gross_salary" and amount < MIN_YEARLY_SALARY)):
                    ask.add(key)
                    continue
                value = amount * {"yearly": 1, "monthly": 12, None: 1}[period]
            if value is not None:
                values[key] = value
    except (ValueError, KeyError, TypeError, AttributeError):
        return None, ["could_not_understand"]

    ask |= {key for key in REQUIRED if key not in values and key not in ask}

    if values.get("rent_paid") or values.get("hra_received") or ask & {"rent_paid", "hra_received"}:
        ask |= {k for k in ["rent_paid", "hra_received", "basic_da", "city"] if k not in values}

    if ask:
        return None, sorted(ask)

    try:
        data = TaxInput(**values)
    except ValidationError as error:
        return None, sorted({str(e["loc"][0]) for e in error.errors()})

    # Aapas mein takraane wali values
    if data.basic_da + data.hra_received > data.gross_salary:
        return None, ["basic_da", "gross_salary", "hra_received"]
    if data.preventive_self > data.health_self:
        return None, ["health_self", "preventive_self"]
    if data.preventive_parents > data.health_parents:
        return None, ["health_parents", "preventive_parents"]

    if not reply.get("others_confirmed"):
        return None, ["other_claims"]
    return data, []