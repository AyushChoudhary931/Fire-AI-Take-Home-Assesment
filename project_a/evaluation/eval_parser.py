"""50 language cases pe parser ka score. Raw replies save hote hain,
toh dobara chalane pe API call nahi lagti."""

import hashlib
import json
import time
from pathlib import Path

from project_a.models.tax_input import TaxInput
from project_a.parser.parser import PROMPT, call_gemini, parse

DATA = Path(__file__).parent.parent / "datasets"
SAVED = DATA / "parser_responses.json"


def main(call=call_gemini, wait=6):
    cases = json.loads((DATA / "language_cases.json").read_text(encoding="utf-8"))
    saved = json.loads(SAVED.read_text(encoding="utf-8")) if SAVED.exists() else {}
    passed, guessed, seconds = 0, [], []

    for case in cases:
        # prompt ya text badla toh key badlegi aur naya call hoga
        key = hashlib.sha256((PROMPT + case["text"]).encode()).hexdigest()
        if key not in saved:
            for attempt in range(1, 6):
                try:
                    start = time.time()
                    reply = call(case["text"])
                    break
                except Exception as error:
                    # daily quota khatam ho toh retry bekaar hai
                    if attempt == 5 or "PerDay" in str(error):
                        raise
                    print(case["id"], "retry", attempt, "|", str(error)[:60])
                    time.sleep(30 * attempt)
            saved[key] = {"id": case["id"], "reply": reply, "seconds": time.time() - start}
            SAVED.write_text(json.dumps(saved, indent=1), encoding="utf-8")
            time.sleep(wait)  # free tier ki per-minute limit

        seconds.append(saved[key]["seconds"])
        data, ask = parse(case["text"], llm=lambda _: saved[key]["reply"])

        if case["status"] == "ok":
            ok = data == TaxInput(**case["fields"])
        else:
            ok = data is None and set(case["ask"]) <= set(ask)
            if data is not None:
                guessed.append(case["id"])

        passed += ok
        if not ok:
            print(case["id"], "FAIL | asked:", ask, "|", case["text"])

    print(f"\n{passed}/{len(cases)} passed")
    print("Guess kiya jahan poochhna tha:", guessed)
    print(f"Average latency: {sum(seconds) / len(seconds):.2f}s")


if __name__ == "__main__":
    main()
