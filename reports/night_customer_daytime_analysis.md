# Bonus 1 — Daytime Behaviour of Night Owl Customers

**Observation period:** 28 September – 22 November 2026  
**Night window:** 00:00–03:59 IST

## Key findings

| Metric | Result |
|---|---:|
| Unique Night Owl customers | 8,968 |
| Also ordered during daytime | 7,740 |
| Daytime ordering share | 86.31% |
| Night-only customers | 1,228 |
| Daytime orders by Night Owl customers | 30,842 |
| Daytime GMV by Night Owl customers | ₹1,77,25,650 |
| Average daytime orders per cross-time customer | 3.98 |
| Night orders by Night Owl customers | 29,343 |
| Night GMV by Night Owl customers | ₹1,39,40,154 |

## Direct comparison: night users versus non-night users

All 42,000 assigned users are included, even those who placed no delivered orders. Night users placed at least one delivered night order during the launch period; non-night users placed none.

| Metric | Night users | Non-night users |
|---|---:|---:|
| Assigned users | 8,968 | 33,032 |
| Daytime buyers | 7,740 | 28,612 |
| Daytime orders | 30,842 | 113,541 |
| Daytime orders per assigned user | 3.439 | 3.437 |
| Daytime buyer share | 86.31% | 86.62% |
| Daytime orders per daytime buyer | 3.985 | 3.968 |

**Answer:** Night users placed 5.11% more daytime orders than their own night orders (30,842 vs 29,343), but their daytime frequency per assigned user was almost identical to that of non-night users (3.439 vs 3.437, a relative difference of +0.05%). Even among daytime buyers the difference is small. There is no evidence here of a materially higher descriptive daytime order frequency, and this is not a statistical significance or causal test.

The comparison is computed from the validated cross-time summary and experiment group totals, which cover 42,000 assigned users and all 173,726 delivered launch orders. Daytime orders total 144,383; non-night users are the complement. The release validation additionally checks cohort counts and order totals against the delivered dataset when it is available.

Reproduce: `python src/compare_daytime_cohorts.py`.

## Business interpretation

Most Night Owl customers also place orders during daytime. This indicates that Night Owl customers participate in broader daytime shopping activity and are not exclusively night-time shoppers.

This is an observed customer association. It does not establish that Night Owl caused incremental daytime orders or GMV.

## Method

- Used the validated order-economics dataset.
- Included delivered orders during the observation period.
- Classified 00:00–03:59 IST as night and 04:00–23:59 IST as daytime.
- Identified customers with at least one night order.
- Measured daytime activity among those customers.
- GMV figures are gross GMV, not refund-adjusted revenue or contribution.

## Output files

- `night_customer_daytime_summary.csv`
- `night_customer_daytime_detail.csv`
- `night_vs_non_night_daytime.csv`