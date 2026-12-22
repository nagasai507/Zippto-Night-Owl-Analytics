# M7 — AI Judgment and Validation

## 1. Where AI helped

AI tools supported the project during:
- Understanding the dataset structure and identifying potential data-quality issues.
- Drafting Python data-cleaning and analysis workflows.
- Developing SQL queries for business questions and experiment analysis.
- Structuring dashboard components and visualisations.
- Interpreting statistical outputs and preparing the CFO memo.

AI was used as an analytical assistant, not as the final source of truth.

## 2. How AI-generated work was verified

All important outputs were independently checked against the source data.

Validation included:
- Comparing raw and cleaned row counts.
- Checking duplicate order IDs and exact duplicate records.
- Verifying city-name and timezone normalisation.
- Matching every refund record to its original delivered order.
- Reconciling refund adjustments between the cleaned dataset and unit-economics output.
- Comparing Python calculations with independent SQL results.
- Checking that city-level contributions sum to the overall night contribution.
- Recalculating experiment effects at customer level, including customers with zero orders.
- Checking confidence intervals, p-values and weekly treatment effects.

The unit-economics P&L reconciled to INR 1,345,906.95 variable contribution, INR 2,060,800 fixed store cost and -INR 714,893.05 fully loaded contribution.

## 3. A concrete AI error caught

An initial AI-generated interpretation contained incorrect or unsupported conclusions:
- It presented financial figures in USD rather than INR.
- It reported a 96.2% night conversion rate, although the dataset contains no session or visitor table to calculate true funnel conversion.
- It described weekly Night Owl demand as growing, but the validated weekly order counts declined from 3,946 in the launch week to 3,538 in the final observed week.

These claims were not accepted without verification.

The conversion metric was replaced with a clearly labelled proxy: the percentage of experiment-assigned customers who placed at least one night order (21.35%).

The weekly trend was corrected to show an initial launch spike followed by lower, relatively stable demand.

## 4. Key lesson

AI can accelerate analysis and help generate useful hypotheses, but plausible-looking outputs can still contain incorrect units, unsupported metrics or misleading interpretations.

For this project, conclusions were accepted only after checking the underlying data and reconciling independent Python and SQL calculations.