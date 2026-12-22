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