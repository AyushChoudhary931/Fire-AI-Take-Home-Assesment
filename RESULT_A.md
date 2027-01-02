# Project A results

## Comparison

Measured 2027-01-01, Python 3.14.3, Windows 10. A and C: 488 cases (FY 2024-25 and 2025-26), 10 runs each.

| Metric | A: hand-coded | B: runtime LLM | C: LLM-compiled |
|---|---|---|---|
| Accuracy | 488/488 | 0/8 cases (7 silent wrong, 1 invalid output) | 488/488 after fixes; 205/242 and 173/246 before |
| Same output on repeat | 488/488 (10 runs) | No: 8 different answers in 10 runs | 488/488 (10 runs) |
| Latency mean / p95 | 0.093 / 0.183 ms | 3.24 s mean, 6.93 s max | 0.080 / 0.118 ms |
| API cost per 1,000 requests | 0 | About USD 5.08 at paid rates (free tier: 0) | 0 at run time; one compile call per year |
| Per-slab working in trace | 488/488 | No | 272/488 |
| Trace steps naming a section | 8171/8171 | Not measured | 4476/6886 |

Limits of these numbers:
- Expected values were written by the same AI that wrote Engine A. The calculator checks below are the independent part.
- Official calculator checks: 30 cases (C01-C04 and the 26 in calculator_checks_26.csv), all reported as matching by the developer. None has HRA or Chapter VI-A deductions, because the basic calculator takes net taxable income.
- Engine B: 8 cases plus repeats (17 calls) on gemini-3.5-flash-lite, 11,196 input and 690 output tokens per request on average. The sample is small.
- Cost assumes USD 0.30 per 1M input and 2.50 per 1M output tokens (https://ai.google.dev/gemini-api/docs/pricing, read 2027-01-02).

## Engine A (hand-coded), FY 2024-25

| Check | Result | Note |
|---|---|---|
| Official calculator, C01-C04 | 4/4 matched (both regimes) | C04 is FY 2025-26; checks the calculator only, Engine A does not support that year yet |
| Generated test suite | 242/242 passed (run in Claude's environment; re-run locally) | Expected values come from make_cases.py, written by the same AI as the engine, so this is not independent proof |

## Parser: run 1 (baseline, before fix)

- Date: 2027-01-01
- Model: gemini-3.8-flash, temperature 0
- Cases run: 21 of 50 (L01-L21); stopped by the free-tier limit of 20 requests per day
- Result: 12 passed, 9 failed
- Failed: L03, L06, L07, L08, L11, L12, L16, L19, L21
- Cause (from the fields asked): salary amounts had no "yearly/monthly" word, and the prompt told the model to treat that as unclear, so the parser asked a question where the case expected an answer

## Fix after run 1

- The model now returns period = null when the text does not say.
- Code decides: rent, or salary below 3,00,000, without a period: ask. Other amounts: assume yearly.
- This is an assumption and must be shown to the user.
- The fix was designed from these same cases, so later scores on them are optimistic. Check with new, unseen sentences too.

## API problems seen

- 503 UNAVAILABLE (model under high demand)
- 429 daily quota: 20 requests per day for gemini-3.8-flash on the free tier

## Parser: run 2 (after the period fix)

| Item | Value |
|---|---|
| Model | not recorded (model ID from .env) |
| Passed | 43 / 50 |
| Answered when it should have asked | 0 |
| Average latency | 1.64s |
| New unseen sentences | not recorded |

| Cases | What happened | Type |
|---|---|---|
| L03, L14, L22 | Asked "any other claims?" although the text said nothing was invested, or "bas itna" | Extra question (safe) |
| L29 | Rent mentioned without amount; asked only for rent, not the other HRA fields | Code gap, fixed after this run |
| L33 | "I pay health insurance": asked for self only, not parents | Partial question |
| L38 | "No rent, I own my flat" plus HRA on 20k rent: contradiction not flagged | Missed contradiction |
| L40 | FY 2024-25 with AY 2024-25: contradiction not flagged | Missed contradiction |

After the L29 code fix, replaying the same saved replies (no new API calls): **44 / 50**, answered when it should have asked: 0.

The 0 in "answered when it should have asked" depends partly on the "any other claims?" question. In L40 it stopped an answer, but the year contradiction itself was missed, so a "no" reply would compute tax without resolving it.

## Engine B (runtime LLM): first run

Case C03 (gross 12,00,000, FY 2024-25, no claims), model not recorded, temperature 0.

| Regime | Expected | Engine B | Difference |
|---|---|---|---|
| Old | 1,63,800 | 1,69,000 | +5,200 |
| New | 71,500 | 70,200 | -1,300 |

Both totals wrong, with no error raised (silent failure). The trace was not saved for this run, so the cause is not known.

Run 2, same input:

| Item | Expected | Engine B run 2 |
|---|---|---|
| Old taxable income | 11,50,000 | 11,50,000 |
| Old slab tax | 1,57,500 | 1,62,500 |
| Old total | 1,63,800 | 1,69,000 (same as run 1) |
| New taxable income | 11,25,000 | 11,25,000 |
| New slab tax | 68,750 | 75,000 |
| New total | 71,500 | 78,000 (run 1: 70,200) |

- Deductions and taxable income were right; slab arithmetic was wrong in both regimes.
- New regime changed between two runs at temperature 0: not deterministic.
- The trace gives one slab-tax figure with a correct-looking clause and no per-slab working, so the wrong rupees cannot be traced.
- Raw output of run 2: project_a/datasets/engine_b_C03_run2.json

## Engine C (LLM-compiled rules): first run, no manual edits

- Compile: one API call, 19.5s, model not recorded. Original kept as project_a/datasets/compiled_original.py.txt
- Test suite: **205 / 242 passed**, 0 errors, **37 silent wrong answers**

| Group | Failed | Pattern seen in output |
|---|---|---|
| surcharge | 29 | Tax too high above surcharge thresholds: marginal relief appears not applied (to confirm in code) |
| age_residency | 4 | Non-resident given the new-regime rebate |
| 80d | 2 | Old regime slightly low; cause not yet checked |
| combined | 2 | Old regime 1,04,000 high; cause not yet checked |

- The non-resident failure is partly a fault in our rule text: the new-regime 87A paragraph we pasted does not state the residence condition.
- Expected values come from make_cases.py (same AI author as Engine A), so failures should be confirmed with the official calculator or by hand.

### Engine C after review

| Bug in Gemini's code | Failed cases |
|---|---|
| Surcharge marginal relief not implemented (a bare `pass` under a comment) | 29 |
| New-regime rebate given to non-residents | 4 |
| 80D preventive check-up limit of 5,000 ignored | 2 |
| Age 80+: 1,00,000 tax added twice | 2 |

- After fixes: 242 / 242, confirmed on the developer's machine (2027-01-01).
- Fixes were written by Claude, guided by the failing cases, not by the developer alone. Claude also shortened and restructured the file (shared slab and regime functions), so this is more than a 4-line diff from the original.
- Human review and fix time: not recorded.

## Task 5: FY 2025-26 change log

Values confirmed in the Finance Act, 2025 PDF (sections 20 and 25).

Before any change, input with financial_year 2025-26:

| Engine | Behaviour |
|---|---|
| A | NotImplementedError (loud failure) |
| C (FY 2024-25 compile) | Answered with FY 2024-25 rules, no error (**silent failure**): gross 12,75,000 new tax 83,200, correct is 0 |

Engine A change: one new block in config/rules.yaml (new slabs and new-regime rebate), no code change. FY 2024-25 suite still 242/242. C04 matches the official calculator values (new 0, old 1,87,200); gross 12,85,000 gives new tax 10,400 (marginal relief, not yet calculator-checked). Change made by Claude; developer time not recorded.

### Engine C recompiled for FY 2025-26 (first run, no edits)

- Test suite: **173 / 246 passed**, 35 errors (loud), 38 silent wrong answers. Compile time: not recorded.
- Failed by group: surcharge 30, home loan 10, age/residency 8, combined 25.
- Seen in code: call to a method that does not exist; no surcharge marginal relief; 37% surcharge in the new regime; non-resident rebate; preventive check-up limit applied per group.
- Marginal relief, non-resident rebate and preventive limit were fixed by hand in the FY 2024-25 file and **came back on recompile**: manual fixes do not carry over.

After the fix script (project_a/compiler/fix_compiled_2025.py): **246 / 246**, confirmed on the developer's machine. The fixes were written by Claude from the code and the failure groups. Fix time: not recorded.

## Benchmark

- First benchmark run: Engine A showed per-slab working in only 60 / 488 cases (one combined slab-tax step). Fixed by adding one trace step per slab; 488 / 488 tests still pass.
- Trace rubric: (1) every slab's tax appears as its own step, (2) share of steps that name a section or schedule.
- Final numbers are in the comparison table.

## Engine B: 8-case evaluation (gemini-3.5-flash-lite)

| Case | Year | Group | Expected (old, new) | Engine B |
|---|---|---|---|---|
| T021 | 2024-25 | slab | 2,80,490 / 1,45,390 | 2,75,290 / 1,40,240 |
| T265 | 2025-26 | slab | 4,36,800 / 2,08,000 | 4,44,600 / 2,49,600 |
| T046 | 2024-25 | rebate | 64,420 / 23,110 | 64,420 / 0 |
| T293 | 2025-26 | rebate | 2,09,230 / 73,410 | 2,19,627 / 1,09,782 |
| T072 | 2024-25 | surcharge | 69,77,740 / 68,05,240 | Invalid output |
| T318 | 2025-26 | surcharge | 69,77,740 / 66,73,680 | 83,99,191 / 44,19,996 |
| T107 | 2024-25 | hra | 2,57,400 / 1,30,000 | 2,41,800 / 1,32,600 |
| T353 | 2025-26 | hra | 2,57,400 / 97,500 | 2,41,800 / 1,07,900 |

The earlier two C03 runs (section above) were also wrong in both regimes.

## Final design for 100,000 users

| Component | Type | Why (measurement) |
|---|---|---|
| Free text to facts | LLM | Handles English and Hinglish; 44/50 with the code checks below, mean 1.64s |
| Missing or conflicting facts | Rule | Code decides when to ask; 0 cases answered that should have been asked. Two contradictions (L38, L40) were not detected |
| Tax calculation | Rule (Engine A) | 488/488, deterministic, under 0.2 ms at p95, full per-slab trace, no API cost |
| Runtime LLM calculation | Not used | 0/8 correct, 8 different answers in 10 runs, about USD 508 per 100,000 requests |
| LLM-compiled rules | Not shipped; optional second draft at a law change | First compiles had silent errors, and fixed bugs came back on recompile |
| Explanation to the user | Rule | Built from the trace, so the text cannot disagree with the numbers |

Flow: user text, LLM extraction, code validation, clarifying question if needed, Engine A, result with trace.

### Keeping it correct through the next Budget

1. Read the Finance Act and list every changed section in SOURCES.md.
2. Write the new year's test cases first, with official calculator checks at every changed threshold.
3. Add a new year block to rules.yaml. Never edit an old year. The FY 2025-26 change needed no code change.
4. Run all years' tests; a second person reviews the change before release.
5. An unsupported year must raise an error. The FY 2024-25 compiled file answered a 2025-26 input with old rules and no error.

### At 100,000 users

- The calculator is not the bottleneck at under 0.2 ms per request. It can run as a stateless service.
- The parser is: about 1.6s per call, and the free tier is far too small. It needs a paid tier, timeouts, retries and a manual form as fallback. Paid cost has not been measured.
- Do not log raw user text with salary details.

### Known limitations

- Salary income only. Payment mode for health premiums is not asked.
- A salary with no period is assumed yearly if it is 3,00,000 or more.