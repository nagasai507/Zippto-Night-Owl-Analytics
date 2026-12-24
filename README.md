# Zippto Night Owl Analytics

**Business Analytics | Unit Economics | A/B Testing | Python | Streamlit**

## Project Overview

Zippto introduced midnight-to-4 AM grocery delivery across four cities. This project evaluates whether the Night Owl service creates sustainable business value or burns cash.

The analysis covers 8 weeks of order data, customer behaviour, delivery economics, and a randomized free-delivery experiment.

## Live Dashboard

[Open the Zippto Night Owl Dashboard](https://zippto-night-owl-analytics-by-nagasai.streamlit.app/)

## Final Report

[Read the final 10-page PDF report](reports/Zippto_Night_Owl_Final_Report.pdf)

## Dashboard Features

1. Executive Overview
2. Night Profitability
3. City Performance
4. Hourly Analysis
5. Experiment Analysis
6. Weekly Trends
7. Data Explorer
8. Ask the Data

The Executive Overview, Night Profitability, City Performance, Hourly Analysis and Data Explorer use the selected city and date filters. Experiment Analysis, Weekly Trends and Ask the Data use the full-period validated reports.

## Key Findings

- Night delivery generated positive variable contribution but negative fully loaded contribution after fixed store costs.
- Fully loaded night contribution was approximately INR -714,893 across the analysis period.
- Bengaluru had the strongest night-order volume and the best city-level fully loaded contribution per order.
- Free delivery increased order frequency but reduced contribution per customer.
- Approximately 86.31% of Night Owl customers also placed daytime orders.
- Recent weekly demand was relatively stable after an initial decline.

## Methodology

- Python and Pandas for data cleaning and analysis.
- SQL for business questions and validation.
- Statistical testing and regression for experiment analysis.
- Streamlit and Plotly for the interactive dashboard.
- ReportLab for PDF report generation.

## Run Locally

Install dependencies:

```bash
pip install -r requirements.txt
```

Run the dashboard:

```bash
streamlit run dashboard/app.py
```

## Reproduce the release checks

After installing dashboard dependencies, run:

```bash
python src/validate_submission.py
```

The read-only checks reconcile the committed processed dataset with the P&L, store-night allocation, city and weekly summaries, experiment aggregates and forecasts. They also check the dashboard's question routing, Python syntax and report references. Install `pypdf` to additionally verify the PDF page count and headline figures.

The dashboard is self-contained using the committed compressed processed dataset and CSV reports. Rebuilding the upstream cleaning and regression outputs requires the original raw challenge dataset and additional analysis packages (NumPy, SciPy, statsmodels and ReportLab).

See the [quality audit](reports/final_quality_audit.md) and [submission checklist](reports/final_submission_checklist.md).

## Project Structure

```text
Zippto-Night-Owl-Analytics/
|-- .streamlit/
|-- dashboard/
|-- data/
|-- reports/
|-- sql/
|-- src/
|-- requirements.txt
|-- README.md
```

## Important Assumptions

- Night Owl operating hours are 00:00–03:59 IST.
- Refund adjustments are linked to their original orders.
- Fixed store costs are allocated across enabled store-nights.
- Experiment analysis accounts for city and signup-date differences.
- Forecasts are indicative linear projections, not guaranteed demand.

---

**Project:** Zippto Night Owl Analytics
**Focus:** Business Analytics, Data Analysis, Experimentation and Decision Support
