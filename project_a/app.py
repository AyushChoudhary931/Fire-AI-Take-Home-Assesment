"""Plain text se tax: samjho, zaroorat ho toh poochho, calculate karo, wajah batao."""

from project_a.engines.rules import calculate
from project_a.parser.parser import parse

QUESTIONS = {
    "financial_year": "Kaunsa financial year: 2024-25 ya 2025-26?",
    "age": "Aapki umar kya hai?",
    "resident": "Kya aap India ke resident hain?",
    "gross_salary": "Poori gross salary kitni hai, aur wo monthly hai ya yearly?",
    "basic_da": "Yearly basic + DA kitna hai?",
    "hra_received": "Yearly HRA kitna milta hai?",
    "rent_paid": "Rent kitna dete hain, monthly ya yearly?",
    "city": "Kis city mein rent dete hain?",
    "other_claims": "Koi aur claim hai (80C, NPS, health insurance, home loan)? Nahi ho toh 'aur kuch nahi' likhein.",
    "could_not_understand": "Samajh nahi aaya, dobara likhein.",
}


def run(ask=input, show=print, understand=parse):
    text = ask("Apni salary ke baare mein batayein: ")
    for _ in range(5):  # zyada se zyada 5 baar sawaal
        data, missing = understand(text)
        if data:
            break
        for field in missing:
            question = QUESTIONS.get(field, f"'{field}' saaf karein (amount aur period).")
            text += f"\nQuestion: {question}\nAnswer: {ask(question + ' ')}"
    else:
        show("Poori jaankari nahi mili, isliye calculate nahi kiya.")
        return

    try:
        result = calculate(data)
    except ValueError as error:
        show(f"Calculate nahi ho saka: {error}")
        return

    used = {k: str(v) for k, v in data.model_dump().items() if v not in (0, "", False) and k != "home_loan_2lakh"}
    show(f"\nMaine ye samjha (annual rupees): {used}")
    for name, regime in (("OLD", result.old), ("NEW", result.new)):
        show(f"\n{name} regime: tax Rs {regime.total_tax} (taxable income Rs {regime.taxable_income})")
        for step in regime.trace:
            if step.amount:
                show(f"  {step.rule:<28} {step.amount:>14,.2f}   [{step.clause}]")

    better = result.better_regime()
    if better == "either":
        show("\nDono regime mein tax barabar hai.")
    else:
        show(f"\nBehtar: {better.upper()} regime, Rs {result.savings()} ki bachat.")


if __name__ == "__main__":
    run()