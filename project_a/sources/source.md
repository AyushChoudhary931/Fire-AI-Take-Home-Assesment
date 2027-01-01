# Project A — Tax rules source register

## 1. Scope and provenance
Salary-only individual tax calculator, old and new regimes. FY 2024–25 corresponds to AY 2025–26; FY 2025–26 corresponds to AY 2026–27. Amounts are INR. This is an implementation reference, not a complete reproduction of the Acts or tax advice.

## 2. Primary documents supplied

| ID | File | Act | Use |
|---|---|---|---|
| FA24 | 256436.pdf | Finance (No. 2) Act, 2024 (15 of 2024), assent 16 August 2024 | FY 2024–25; section 37 amends 115BAC(1A); First Schedule for rates, surcharge and cess |
| FA25 | Finance-Acts_2025.pdf | Finance Act, 2025 (7 of 2025) | FY 2025–26; sections 20 and 25 amend 87A and 115BAC(1A); First Schedule for rates, surcharge and cess |

Use section and schedule references rather than PDF page numbers: the 2025 PDF has separately printed page numbers. The Acts are amendments, not a consolidated Income-tax Act. A provision absent from these Acts must be checked in the applicable Income-tax Act and Rules. Do not assume every rule below originates in these two files.

## 3. Source mapping

| Topic | Statutory reference | Source / status |
|---|---|---|
| Old regime slabs, surcharge, cess | FY 2024-25: FA24 First Schedule Part III, Paragraph A. FY 2025-26: confirm part in FA25 | Part III of FA24 checked against the PDF |
| New regime slabs | 115BAC(1A) | FA24 section 37; FA25 section 25 |
| Rebate | 87A | FA25 section 20 for FY 2025–26; prior version for FY 2024–25 |
| Standard deduction | 16(ia) | Income-tax Act; check applicable version |
| HRA | 10(13A), Rule 2A, Fourth Schedule Part A rule 2(h) | Official text pasted by developer 2027-01-01, in official_rules_fy2024_25.md (add page URL) |
| 80C and combined cap | 80C, 80CCE | 1,50,000 cap matched 2026-12-31 (page labelled 2018, check later amendments): https://www.incometaxindia.gov.in/w/section-80cce-21 |
| Additional NPS | 80CCD(1B) | 50,000 matched 2026-12-31: https://www.incometaxindia.gov.in/w/individual-and-huf-benefits-allowable |
| Health insurance | 80D | 25,000 and preventive 5,000 matched 2026-12-31: https://wm.incometaxindia.gov.in/w/section-80d-59 ; senior 50,000: https://www.incometaxindia.gov.in/w/individual-and-huf-benefits-allowable (check year) |
| Self-occupied home loan interest | 24(b), 71(3A), 115BAC(2) | Official text pasted by developer 2027-01-01, in official_rules_fy2024_25.md (add page URL) |
| Rounding | 288A, 288B | Income-tax Act; check applicable version |

## 4. New regime slabs — FY 2024–25
Source: FA24 section 37, substituted 115BAC(1A)(ii).

| Taxable income band | Marginal rate |
|---|---:|
| Up to 300,000 | 0% |
| 300,000–700,000 | 5% |
| 700,000–1,000,000 | 10% |
| 1,000,000–1,200,000 | 15% |
| 1,200,000–1,500,000 | 20% |
| Above 1,500,000 | 30% |

Apply rates progressively to the portion in each band, not the entire income.

## 5. New regime slabs — FY 2025–26
Source: FA25 section 25, new 115BAC(1A)(iii), effective AY 2026–27.

| Taxable income band | Marginal rate |
|---|---:|
| Up to 400,000 | 0% |
| 400,000–800,000 | 5% |
| 800,000–1,200,000 | 10% |
| 1,200,000–1,600,000 | 15% |
| 1,600,000–2,000,000 | 20% |
| 2,000,000–2,400,000 | 25% |
| Above 2,400,000 | 30% |

## 6. Old regime slabs
Source for FY 2024-25: FA24 First Schedule, Part III, Paragraph A. Same slabs for both years. Senior slabs apply to residents only; non-residents use the below-60 row regardless of age.

| Age | 0% | 5% | 20% | 30% |
|---|---|---|---|---|
| Below 60 | up to 250,000 | 250,000–500,000 | 500,000–1,000,000 | above 1,000,000 |
| 60–79 (resident) | up to 300,000 | 300,000–500,000 | 500,000–1,000,000 | above 1,000,000 |
| 80+ (resident) | up to 500,000 | none | 500,000–1,000,000 | above 1,000,000 |

## 7. Rebate and marginal relief
Section 87A applies to resident individuals. Rebate reduces tax, not taxable income.

| Year | Regime | Total income ceiling | Maximum rebate |
|---|---|---:|---:|
| FY 2024–25 | Old | 500,000 | 12,500 |
| FY 2024–25 | New | 700,000 | 25,000 |
| FY 2025–26 | Old | 500,000 | 12,500 |
| FY 2025–26 | New | 1,200,000 | 60,000 |

Rebate cannot exceed eligible tax. FY 2024–25 new-regime slab tax at 700,000 is 20,000, fully covered by the rebate (statutory maximum 25,000). New-regime marginal relief applies just above the rebate threshold; implement the applicable 87A proviso, not an unconditional rebate. FA25 section 20 also limits rebate to tax at 115BAC(1A) rates. Special-rate income is outside project scope.

## 8. Surcharge and cess
Source: applicable First Schedule, Part I, and cess provisions in each Act. For salary-only individuals:

| Total income | Old surcharge | New surcharge |
|---|---:|---:|
| Up to 50 lakh | 0% | 0% |
| Above 50 lakh to 1 crore | 10% | 10% |
| Above 1 crore to 2 crore | 15% | 15% |
| Above 2 crore to 5 crore | 25% | 25% |
| Above 5 crore | 37% | 25% |

Surcharge is a percentage of income tax, not income. Apply applicable marginal relief at surcharge thresholds before cess. Health and education cess is 4% of income tax plus applicable surcharge after relief. Verify boundary cases against the schedule.

## 9. Additional statutory rules to verify
These are working implementation notes; the two Finance Acts alone are not a consolidated source for all conditions.

- Standard deduction, 16(ia): old 50,000; new 75,000 in both years, limited by eligible salary.
- HRA, 10(13A) and Rule 2A: old regime only; least of actual HRA, rent less 10% of eligible salary, and 50% of eligible salary in Delhi, Mumbai, Kolkata or Chennai (40% elsewhere). Floor exemption at zero. Eligible salary has a statutory definition; capture qualifying DA and turnover commission where applicable.
- 80C and 80CCE: old regime; combined cap 150,000 for 80C, 80CCC and 80CCD(1). Do not double count contributions.
- 80CCD(1B): old regime; additional eligible personal NPS contribution up to 50,000, without double counting.
- 80D: old regime; self/family and parents have separate limits, generally 25,000 each, with 50,000 limits for qualifying senior-citizen groups. Check eligibility, payment modes, preventive checkup sublimit and medical expenditure conditions.
- 24(b): self-occupied house interest, old regime, generally up to 200,000 for qualifying acquisition/construction loans; 30,000 in specified other cases. Check loan date and completion conditions. New regime does not allow this self-occupied interest deduction.
- 288A/288B: round total income and final tax payable/refund to nearest 10 under the statutory rules. Preserve precision until the relevant rounding stage.

## 10. Supplementary official sources

- Income-tax Act and Rules: https://www.incometax.gov.in/ (consult historical versions of sections and Rule 2A).
- Official deductions guide: https://www.incometax.gov.in/iec/foportal/help/all-topics/tax-payer/individual/deductions-on-which-i-get-tax-benefit
- Official tax calculator: https://www.incometax.gov.in/iec/foportal/help/all-topics/e-filing-services/income-tax-calculator-um (select Income Tax Act, 1961)

## 11. Verification checklist

- Record the applicable year, source section and source file for each implemented rule.
- Verify 30 or more cases using the official calculator, as required by the assignment; retain inputs and outputs.
- Test slab boundaries, rebate and surcharge marginal relief, eligibility, rounding and both regimes.
- Keep FY 2024–25 rules unchanged when adding FY 2025–26.
- Exclude capital gains, business income and other income heads. Do not use this document as a substitute for checking statutory eligibility.

Source access date: 2026-12-31 (uploaded documents reviewed). Supplementary links are reference pointers, not independently verified in this document.