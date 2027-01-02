"""Engine B ka chhota evaluation: accuracy, 10-run, latency, tokens.

Har reply save hota hai, toh quota khatam ho toh agle din wahin se chalega.
"""

import hashlib
import json
import os
import statistics
import time
from pathlib import Path

from project_a.engines.llm import build_prompt
from project_a.models.tax_input import TaxInput
from project_a.models.tax_output import TaxOutput

DATA = Path(__file__).parent.parent / "datasets"
SAVED = DATA / "engine_b_responses.json"
GROUPS = ["slab", "rebate", "surcharge", "hra"]  # x 2 saal = 8 cases
REPEATS = 10  # pehle case ko total itni baar


def call(prompt):
    from dotenv import load_dotenv
    from google import genai

    load_dotenv()
    model = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")
    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    response = client.models.generate_content(
        model=model, contents=prompt,
        config={"response_mime_type": "application/json", "temperature": 0})
    u = response.usage_metadata
    return {"model": model, "reply": response.text,
            "tokens_in": u.prompt_token_count,
            "tokens_out": (u.candidates_token_count or 0) + (u.thoughts_token_count or 0)}


def pick_cases():
    """Har group aur saal se beech wala ek case (chunav fixed hai)."""
    cases = json.loads((DATA / "tax_cases.json").read_text())
    chosen = []
    for group in GROUPS:
        for year in ("2024-25", "2025-26"):
            match = [c for c in cases if c["group"] == group and c["input"]["financial_year"] == year]
            chosen.append(match[len(match) // 2])
    return chosen


def totals(reply):
    try:
        r = TaxOutput.model_validate_json(reply)
        return r.old.total_tax, r.new.total_tax
    except ValueError:
        return None  # kharab JSON bhi failure hai


def main(llm=call, wait=6):
    cases = pick_cases()
    saved = json.loads(SAVED.read_text(encoding="utf-8")) if SAVED.exists() else {}
    jobs = [(c, 1) for c in cases] + [(cases[0], n) for n in range(2, REPEATS + 1)]
    done = []
    for case, run in jobs:
        prompt = build_prompt(TaxInput(**case["input"]))
        key = f"{case['id']}-{run}-{hashlib.sha256(prompt.encode()).hexdigest()[:12]}"
        if key not in saved:
            try:
                start = time.time()
                item = llm(prompt)
                item["seconds"] = time.time() - start
            except Exception as error:
                print("Ruk gaya:", str(error)[:150])
                break
            saved[key] = item
            SAVED.write_text(json.dumps(saved, indent=1), encoding="utf-8")
            time.sleep(wait)
        done.append((case, run, saved[key]))

    if not done:
        return
    correct, repeats = 0, []
    for case, run, item in done:
        got = totals(item["reply"])
        want = (case["expected_old"], case["expected_new"])
        if case["id"] == cases[0]["id"]:
            repeats.append(str(got))
        if run == 1:
            correct += got == want
            print(case["id"], case["input"]["financial_year"], case["group"],
                  "PASS" if got == want else f"FAIL got {got and [int(x) for x in got]} expected {list(want)}")

    items = [item for _, _, item in done]
    print(f"\nCalls done: {len(done)}/{len(jobs)} | models: {sorted({i['model'] for i in items})}")
    print(f"Accuracy: {correct}/{sum(run == 1 for _, run, _ in done)}")
    print(f"Repeat: {len(repeats)} runs, {len(set(repeats))} different answers")
    seconds = sorted(i["seconds"] for i in items)
    print(f"Latency mean {statistics.mean(seconds):.2f}s, max {seconds[-1]:.2f}s")
    print(f"Tokens per request: in {statistics.mean(i['tokens_in'] for i in items):.0f}, "
          f"out {statistics.mean(i['tokens_out'] for i in items):.0f}")


if __name__ == "__main__":
    main()