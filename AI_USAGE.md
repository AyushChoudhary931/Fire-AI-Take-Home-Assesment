# AI usage note

## Tools used

| Tool | Used for |
|---|---|
| Claude | Corrected the blueprint; wrote most of the Project A code (engines, parser, tests, evaluation scripts, app); extracted rule text from the Finance Act PDFs; review fixes to the compiled rules; drafted the reports |
| Gemini (runtime, part of the system) | Parser extraction; Engine B calculation; Engine C rule compilation |

I ran the code, collected official section text, ran the official calculator checks and committed the work.

## Where the AI was wrong and how it was caught

**Main example: Gemini's compiled rules had no surcharge marginal relief.** The function ended in a bare `pass` under a comment saying relief was applied. The code ran without errors. The test suite caught it: 29 surcharge cases failed (205/242 overall). The same kind of bug came back when the rules were compiled again for FY 2025-26.

## Other AI mistakes

| Mistake | By | Caught by |
|---|---|---|
| Gave a calculator link that did not offer the 1961 Act years | Claude | Developer, on opening it |
| FY 2024-25 slabs in SOURCES.md were the previous year's (3-6, 6-9 lakh) | AI draft | Claude, checking the Budget memorandum |
| "Fixed" the correct tax at 7,00,000 (20,000) to 25,000 | Claude | Claude, in the same check |
| Pointed FY 2024-25 old-regime slabs to Part I of the 2024 Act instead of Part III | AI draft | Claude, reading the PDF |
| Engine A trace had one slab-tax figure instead of per-slab working | Claude | Benchmark trace check |
| Wrong slab arithmetic, and 8 different answers in 10 runs | Gemini (Engine B) | Comparison with expected values |

## Independence of checks

Claude wrote both Engine A and the expected-value script (make_cases.py), so their agreement is not proof. The independent check is 30 cases on the official calculator, none of which has HRA or Chapter VI-A deductions.