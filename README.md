# Zippto Night Owl Analytics

**Business Analytics | Unit Economics | A/B Testing | Python | Streamlit**

## Project Overview

Zippto, a 10-minute grocery delivery platform, introduced midnight-to-4 AM delivery across four Indian cities. This project evaluates whether its Night Owl service creates sustainable business value or increases operating losses.

The analysis covers approximately 16 weeks of order data, including an eight-week night delivery experiment in which randomly assigned customers received free night delivery.

## Business Objectives

- Evaluate night delivery profitability using contribution margin.
- Identify performance differences across cities and hourly periods.
- Measure the impact of free delivery on customer ordering behaviour.
- Test whether the promotional effect persists over time.
- Provide evidence-based recommendations for business leadership.

## Technology Stack

- Python
- Pandas and NumPy
- SciPy and Statsmodels
- Plotly
- Streamlit
- Git and GitHub

## Key Findings

- **29,343** delivered Night Owl orders were recorded during the analysis period.
- Refund-adjusted Night Owl GMV was approximately **₹1.36 crore**.
- Variable contribution was positive at approximately **₹45.87 per order**.
- After allocating fixed night-store costs, fully loaded contribution was approximately **-₹7.15 lakh**, or **-₹24.36 per order**.
- Free delivery increased night ordering frequency, but reduced contribution per assigned customer.
- The ordering-frequency advantage faded and was no longer statistically detectable in the final experiment week.

## Dashboard

The interactive Streamlit dashboard includes:

1. Executive Overview
2. Night Profitability
3. City Performance
4. Hourly Analysis
5. Experiment Analysis
6. Weekly Trends
7. Data Explorer

_Public dashboard link will be added after deployment._

## Repository Structure

```text
Zippto-Night-Owl-Analytics/
├── dashboard/
│   └── app.py
├── data/
│   └── processed/
│       └── order_economics.csv.gz
├── reports/
├── src/
├── requirements.txt
├── inspect_dataset.py
└── README.md
```

## Methodology

- Standardized city names and timestamps to Indian Standard Time.
- Removed duplicate orders and excluded test orders.
- Linked refund adjustments to their original delivered orders.
- Calculated net revenue using the supplied gross-margin assumption.
- Subtracted rider and packaging costs.
- Allocated fixed night-store costs across store-nights.
- Evaluated the free-delivery experiment at customer level, including confidence intervals and adjusted regression analysis.

## Running the Project Locally

1. Clone this repository.
2. Install dependencies:

```bash
pip install -r requirements.txt
```

3. Run the dashboard:

```bash
streamlit run dashboard/app.py
```

The dashboard uses the compressed processed dataset included in the repository.

## Important Assumptions and Limitations

- Night Owl hours are defined as 00:00–03:59 IST.
- The Night Owl operating period is analyzed from 28 September to 22 November 2026.
- Refund adjustments are linked to original delivered orders.
- Fixed store costs are allocated across all night-enabled store-nights.
- True funnel conversion cannot be calculated because session or visitor data is not available.
- Weekly experiment trends are interpreted cautiously because multiple weekly comparisons were performed.

## Project Purpose

This project demonstrates practical data analytics skills through data quality auditing, financial analysis, statistical experimentation, interactive visualization and business decision-making.
