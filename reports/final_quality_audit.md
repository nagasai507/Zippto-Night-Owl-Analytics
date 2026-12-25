# Final Quality Audit — 24 December 2026

## Scope and result

Reviewed the public GitHub repository, the deployed Streamlit application, the committed final PDF and the analytical CSV reports. The audit started from main commit `d03414bbf9555919cdba54d0bfcef2af49c2a267`. The final deployed dashboard code was verified after commit `d7a3f3c17211ef8554d9b8a127b30d4bb633b541`.

**Result:** The release checks passed. The dashboard remains operational, the audited figures reconcile, and the issues found during testing were corrected.

## Live dashboard checks

| Page | Observed result |
|---|---|
| Executive Overview | Loaded; 29,343 night orders, INR 1.36 crore adjusted GMV, INR -24.36 fully loaded per order and 80.31% on-time delivery. |
| Night Profitability | Unit economics and revenue-to-profitability waterfall loaded. |
| City Performance | City-level contribution table and chart loaded. |
| Hourly Analysis | Hourly demand and economics charts loaded. |
| Experiment Analysis | Experiment summary loaded; contribution declines display as negative red deltas. |
| Weekly Trends | Weekly chart, adjusted treatment effects and statistical results loaded; metric selector exercised. |
| Data Explorer | Filtered records and the CSV export worked; downloaded both filtered and full launch-period files. |
| Ask the Data | Order count, forecast and experiment answers verified in the live UI; 13 question-routing cases checked programmatically. |

All eight pages were smoke-tested after the dashboard fixes. The sidebar collapsed and reopened successfully before and after the theme changes. Selecting Bengaluru returned 10,070 night orders and INR -4.69 fully loaded contribution per night order, matching the city report. Selecting an end date of 15 November returned 8,847 Bengaluru night orders. The corresponding downloaded CSV contained 51,517 delivered orders, all from Bengaluru within the selected dates.

The full-period export contained **173,726 unique delivered orders**, across four cities and all 56 launch days. It was used for the independent read-only reconciliation below.

## Numerical reconciliation

| Check | Verified result |
|---|---:|
| Launch-period delivered orders | 173,726 |
| Delivered Night Owl orders | 29,343 |
| Night order share | 16.89% |
| Night gross GMV | INR 13,940,154.26 |
| Night refund-adjusted GMV | INR 13,561,155.98 |
| Variable night contribution | INR 1,345,906.95 |
| Fixed night-store cost (896 store-nights) | INR 2,060,800.00 |
| Fully loaded night contribution | INR -714,893.05 |
| Fully loaded contribution per night order | INR -24.36 |
| On-time night deliveries | 23,566 / 29,343 (80.31%) |
| Night vs regular gross AOV | INR 475.08 / INR 575.30 |
| Night rider cost per delivered order | INR 58.00 |
| Night purchasers | 8,968 / 42,000 assigned (21.35% proxy) |
| Night customers also ordering in daytime | 7,740 / 8,968 (86.31%) |
| Raw free-delivery night-order frequency lift | +0.097 orders per assigned customer |
| Raw free-delivery night contribution change | INR -12.73 per assigned customer |

The city-level P&Ls, store-night allocation, eight weekly night-order counts, customer cross-time activity, experiment group and weekly aggregates, and both four-week linear forecasts all reconcile to the available launch-period records and committed summaries. The deterministic half-up forecast rounding preserves all published scenario counts. The adjusted experiment result in the CFO memo is separately labelled; the dashboard's raw group difference is not a regression estimate.

## Corrections made

- Set a dark Streamlit theme to improve readability of the sidebar, select controls, chat input and status elements while preserving the transparent header and sidebar toggle.
- Corrected contribution delta signs and colors on Experiment Analysis.
- Clarified that Experiment Analysis, Weekly Trends and Ask the Data use all-city, full-period reports rather than sidebar filters.
- Improved rule-based question routing so forecasts containing "days" and free-delivery profitability questions are not misclassified. Unsupported questions fall back rather than invent figures.
- Clarified forecast dates relative to the original dataset cutoff, and made rounding of half-integer forecasts deterministic across platforms.
- Retained fixed-cost allocation for selected cities even when no night deliveries are present.
- Added a reusable, read-only release validation script and updated README links and instructions.

## Repository and PDF verification

- GitHub repository visibility: public; default branch: main. The README rendered in a signed-out browser, and its PDF link opened the public GitHub PDF preview successfully.
- Dashboard URL loaded without sign-in after waking the sleeping Streamlit app.
- All four SQL modules were present and nonempty. The 26 Python files, including the release validator, parsed successfully.
- The committed final PDF was retrieved from GitHub, opened, text-extracted and rendered. All 10 pages were visually reviewed; headline orders, contribution, fixed costs and customer share figures matched the source reports.
- README references the live dashboard, PDF, release validator, audit and checklist.

## Repeat the checks

From the repository root:

```bash
pip install -r requirements.txt
pip install pypdf
python src/validate_submission.py
```

The validator can also accept a full-period, all-city Data Explorer CSV via `--orders-csv`. It was executed during this audit with the downloaded live export and completed successfully, including the optional PDF checks. It does not overwrite reports or data.

## Limitations

This is a release audit of committed analytical outputs and the live dashboard, not a new upstream pipeline run. The original raw challenge dataset, customer assignment/covariate inputs and complete local SQLite database were not available in the public repository. The four SQL scripts were checked for presence, not independently executed again; adjusted regressions were not refitted. The pre-launch cleaning and full-dataset repeat-rate claims remain based on the earlier reports. Final challenge submission has not yet been made.

## 25 December 2026: official M3 correction

The 24 December audit above describes the earlier release. The official challenge question wording was subsequently supplied and compared with the M3 outputs; the previous set contained different questions. All twelve were replaced with the official wording and matching SQL. Q1-Q9 were executed against the full committed cleaned dataset, including complete store-night costs for Q6-Q7. Q10 uses the original cleaning audit; Q11 (102,224 raw UTC rows) uses the 21 December raw timestamp audit recorded in `raw_timestamp_audit.csv`; Q12 uses the original assignment-group counts (14.85% relative lift). Raw Q10-Q12 SQL was not reexecuted without the raw orders and assignment files. Night repeat is now 85.72% (7,687 of 8,968), not the previous overall repeat metric of 93.25%.

The answer CSV, SQL, text summary, dashboard, PDF generator, final PDF and release validation were aligned to the official questions. The prior 10-page PDF and live UI checks describe the earlier version, not the updated deployment.

## 25 December 2026: bonus cohort comparison

Added the direct daytime frequency comparison between night and non-night users, with all assigned users (including non-buyers) in the denominator. Recomputed from the published cross-time and experiment totals: night users 30,842 / 8,968 = 3.439; non-night users (144,383 - 30,842) / (42,000 - 8,968) = 3.437. Relative difference +0.05%; no causal or statistical-significance claim. The published aggregates were checked against each other; the release validator now also reconciles the cohort comparison to the underlying delivered orders when run with the dataset.

## 25 December 2026: final submission formatting check

The public repository was created on 21 December 2026 at 09:55 IST and contains commits dated 21, 22, 23, 24 and 25 December IST. The final report now includes the complete CFO decision memo on one dedicated PDF page. The report was rebuilt from the existing validated reports and its rendered pages, M3 fields, bonus figures and complete CFO memo were inspected. No analytical values were changed by the layout update. The updated M3 and bonus comparison were verified on live Streamlit after their respective pushes. Official submission and personal attestation remain pending.
