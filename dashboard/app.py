
from pathlib import Path
import re

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="Zippto | Night Owl Analytics",
    page_icon="🌙",
    layout="wide",
    initial_sidebar_state="expanded"
)

BASE = Path(__file__).resolve().parent.parent
DATA = BASE / "data" / "processed"
REPORTS = BASE / "reports"

LAUNCH_START = pd.Timestamp("2026-09-28")
LAUNCH_END = pd.Timestamp("2026-11-22")
NIGHT_STORE_COST = 2300
STORES_PER_CITY = 4

def question_topic(question):
    """Match supported topics in priority order, otherwise decline."""
    q = " ".join(re.findall(r"[a-z0-9]+", question.lower()))

    # Specific topics take priority over generic words such as day or profit.
    if re.search(r"\b(forecast|forecasts|predict|prediction|future|next four weeks|next 4 weeks)\b", q):
        return "forecast"
    if re.search(r"\b(free delivery|experiment|control group|treatment group|waiver|a b test)\b", q):
        return "experiment"
    if re.search(r"\b(daytime|day time|during the day|day orders|day order)\b", q):
        return "daytime"
    if re.search(r"\b(city|cities|location|bengaluru|mumbai|gurugram|hyderabad)\b", q):
        return "city"
    if re.search(r"\b(profit|profitable|profitability|loss|losses|break even|margin contribution)\b", q):
        return "profitability"
    if re.search(r"\b(how many|number of|count|active)\b", q) and re.search(r"\bcustomers\b", q):
        if not re.search(r"\b(cancelled|canceled|repeat|retention|new|regular)\b", q):
            return "customers"
    if not re.search(r"\b(cancelled|canceled|refund|refunds|rejected|regular|daytime|weekly|daily|hourly|customer|customers|per)\b", q):
        if re.search(r"\b(how many|number of|count|total|volume|delivered)\b", q) and re.search(r"\b(orders|order)\b", q):
            return "orders"
    return "unknown"


# --------------------------------------------------
# STYLING
# --------------------------------------------------

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&display=swap');

html, body, [class*="css"] {
    font-family: 'DM Sans', sans-serif;
}

.stApp {
    background: #0b1020;
    color: #f1f5f9;
}

[data-testid="stSidebar"] {
    background: #111827;
    border-right: 1px solid #263247;
}

/* Transparent Streamlit header while preserving sidebar toggle */
[data-testid="stHeader"] {
    background: transparent !important;
    box-shadow: none !important;
    border-bottom: none !important;
}

[data-testid="stAppDeployButton"] {
    display: none !important;
}
#MainMenu {
    visibility: hidden;
}

footer {
    visibility: hidden;
}

.block-container {
    padding-top: 2rem;
    max-width: 1500px;
}

[data-testid="stMetric"] {
    background: #151e30;
    border: 1px solid #263247;
    padding: 18px;
    border-radius: 14px;
}

[data-testid="stMetricLabel"] {
    color: #94a3b8;
}

[data-testid="stMetricValue"] {
    color: #f8fafc;
    font-weight: 700;
}

hr {
    border-color: #263247;
}
</style>
""", unsafe_allow_html=True)


# --------------------------------------------------
# DATA LOADING
# --------------------------------------------------

@st.cache_data
def load_data():
    orders = pd.read_csv(DATA / "order_economics.csv.gz", compression="gzip")
    orders["order_date"] = pd.to_datetime(
        orders["order_date"]
    ).dt.normalize()

    pnl = pd.read_csv(REPORTS / "night_pnl_summary.csv")
    city = pd.read_csv(REPORTS / "night_economics_by_city.csv")
    experiment = pd.read_csv(REPORTS / "experiment_group_summary.csv")
    weekly = pd.read_csv(REPORTS / "experiment_weekly_trend.csv")
    effects = pd.read_csv(REPORTS / "experiment_weekly_effects.csv")

    weekly["week_start"] = pd.to_datetime(weekly["week_start"])
    effects["week_start"] = pd.to_datetime(effects["week_start"])

    return orders, pnl, city, experiment, weekly, effects


try:
    orders, pnl_report, city_report, experiment, weekly, effects = load_data()
except Exception as error:
    st.error(f"Could not load dashboard data: {error}")
    st.stop()


# --------------------------------------------------
# SIDEBAR FILTERS
# --------------------------------------------------

with st.sidebar:
    st.markdown("# 🌙 ZIPTTO")
    st.caption("NIGHT OWL ANALYTICS")
    st.divider()

    page = st.radio(
        "NAVIGATION",
        [
            "Executive Overview",
            "Night Profitability",
            "City Performance",
            "Hourly Analysis",
            "Experiment Analysis",
            "Weekly Trends",
            "Data Explorer",
            "Ask the Data"
        ]
    )

    st.divider()
    st.caption("BUSINESS INTELLIGENCE")
    st.caption("Analysis period")

    start_date = st.date_input(
        "Start date",
        value=LAUNCH_START.date(),
        min_value=LAUNCH_START.date(),
        max_value=LAUNCH_END.date()
    )

    end_date = st.date_input(
        "End date",
        value=LAUNCH_END.date(),
        min_value=LAUNCH_START.date(),
        max_value=LAUNCH_END.date()
    )

    cities = ["All cities"] + sorted(orders["city"].dropna().unique().tolist())

    selected_city = st.selectbox("City", cities)

    st.caption("All amounts in Indian Rupees (₹)")


if start_date > end_date:
    st.error("Start date must be on or before end date.")
    st.stop()


# --------------------------------------------------
# FILTER DATA
# --------------------------------------------------

filtered = orders[
    (orders["order_date"] >= pd.Timestamp(start_date))
    & (orders["order_date"] <= pd.Timestamp(end_date))
].copy()

if selected_city != "All cities":
    filtered = filtered[filtered["city"] == selected_city]

filtered["is_night"] = filtered["hour"].between(0, 3)

night = filtered[filtered["is_night"]].copy()
regular = filtered[~filtered["is_night"]].copy()

night_orders = len(night)
night_gmv = night["adjusted_gmv"].sum()
night_variable = night["variable_contribution"].sum()

number_of_days = (end_date - start_date).days + 1

number_of_stores = (
    STORES_PER_CITY
    if selected_city != "All cities"
    else 16
)

fixed_cost = number_of_days * number_of_stores * NIGHT_STORE_COST

fully_loaded = night_variable - fixed_cost

contribution_per_order = (
    fully_loaded / night_orders if night_orders else 0
)

on_time_data = night.dropna(
    subset=["delivered_minutes", "promised_minutes"]
)

on_time_pct = (
    (
        on_time_data["delivered_minutes"]
        <= on_time_data["promised_minutes"]
    ).mean() * 100
    if len(on_time_data)
    else 0
)

# --------------------------------------------------
# HEADER
# --------------------------------------------------

st.markdown(
    "<span style='color:#38bdf8;font-size:12px;"
    "font-weight:700;letter-spacing:3px'>"
    "ZIPTTO · BUSINESS INTELLIGENCE</span>",
    unsafe_allow_html=True
)

st.title(page)

if page in ["Experiment Analysis", "Weekly Trends", "Ask the Data"]:
    st.caption("Analysis: 28 Sep 2026 – 22 Nov 2026 | All cities")
    st.info(
        "This page uses full-period project reports across all four cities. "
        "Sidebar city and date filters do not apply here."
    )
else:
    st.caption(
        f"Analysis: {start_date.strftime('%d %b %Y')} – "
        f"{end_date.strftime('%d %b %Y')} | "
        f"{selected_city}"
    )

st.divider()


# --------------------------------------------------
# EXECUTIVE OVERVIEW
# --------------------------------------------------

if page == "Executive Overview":

    st.subheader("Executive Snapshot")

    c1, c2, c3, c4 = st.columns(4)

    c1.metric("Night Orders", f"{night_orders:,}")
    c2.metric("Refund-adjusted GMV", f"₹{night_gmv / 10000000:.2f} Cr")
    c3.metric("Fully Loaded / Order", f"₹{contribution_per_order:,.2f}")
    c4.metric("On-time Delivery", f"{on_time_pct:.2f}%")

    st.info(
        "Night Owl generates positive variable contribution, "
        "but allocated night-store fixed costs can make the "
        "fully loaded business contribution negative."
    )

    st.subheader("Night vs Regular Business")

    comparison = pd.DataFrame({
        "Period": ["Night Owl", "Regular Hours"],
        "Orders": [len(night), len(regular)],
        "Adjusted GMV": [
            night["adjusted_gmv"].sum(),
            regular["adjusted_gmv"].sum()
        ],
        "Variable Contribution": [
            night["variable_contribution"].sum(),
            regular["variable_contribution"].sum()
        ]
    })

    col1, col2 = st.columns(2)

    with col1:
        fig = px.bar(
            comparison,
            x="Period",
            y="Orders",
            color="Period",
            title="Delivered Orders",
            template="plotly_dark"
        )
        fig.update_layout(showlegend=False)
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        fig = px.bar(
            comparison,
            x="Period",
            y="Variable Contribution",
            color="Period",
            title="Variable Contribution (₹)",
            template="plotly_dark"
        )
        fig.update_layout(showlegend=False)
        st.plotly_chart(fig, use_container_width=True)

    st.subheader("Daily Night Order Trend")

    if not night.empty:
        daily = (
            night.groupby("order_date")
            .size()
            .reset_index(name="Orders")
        )

        fig = px.line(
            daily,
            x="order_date",
            y="Orders",
            markers=True,
            title="Night Orders by Day",
            template="plotly_dark"
        )
        st.plotly_chart(fig, use_container_width=True)

    st.subheader("City Performance")

    if not night.empty:
        city_data = (
            night.groupby("city")
            .agg(
                Orders=("order_id", "count"),
                Variable_Contribution=("variable_contribution", "sum"),
                Adjusted_GMV=("adjusted_gmv", "sum")
            )
            .reset_index()
        )

        fig = px.bar(
            city_data,
            x="city",
            y="Orders",
            color="Variable_Contribution",
            title="Night Orders by City",
            template="plotly_dark",
            color_continuous_scale="Blues"
        )
        st.plotly_chart(fig, use_container_width=True)


# --------------------------------------------------
# NIGHT PROFITABILITY
# --------------------------------------------------


elif page == "Night Profitability":

    st.subheader("Night Owl Unit Economics")

    net_revenue = night["net_revenue"].sum()
    rider_cost = night["rider_cost_per_order"].sum()
    packaging = night["packaging_cost"].sum()

    variable_contribution = night["variable_contribution"].sum()
    allocated_fixed_cost = fixed_cost
    fully_loaded_contribution = (
        variable_contribution - allocated_fixed_cost
    )

    variable_per_order = (
        variable_contribution / night_orders if night_orders else 0
    )

    fixed_cost_per_order = (
        allocated_fixed_cost / night_orders if night_orders else 0
    )

    break_even_gap = (
        max(0, -fully_loaded_contribution) / night_orders
        if night_orders else 0
    )

    # KPI cards
    c1, c2, c3 = st.columns(3)

    c1.metric("Net Revenue", f"₹{net_revenue:,.0f}")
    c2.metric("Variable Contribution", f"₹{variable_contribution:,.0f}")
    c3.metric("Fixed Store Cost", f"₹{allocated_fixed_cost:,.0f}")

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "Fully Loaded Contribution",
        f"₹{fully_loaded_contribution:,.0f}"
    )

    c2.metric(
        "Variable Contribution / Order",
        f"₹{variable_per_order:,.2f}"
    )

    c3.metric(
        "Break-even Gap / Order",
        f"₹{break_even_gap:,.2f}"
    )

    st.divider()

    # Contribution waterfall
    st.subheader("Revenue-to-Profitability Waterfall")

    waterfall = go.Figure(
        go.Waterfall(
            name="Night Economics",
            orientation="v",
            measure=[
                "absolute",
                "relative",
                "relative",
                "relative",
                "total"
            ],
            x=[
                "Net Revenue",
                "Rider Cost",
                "Packaging",
                "Fixed Store Cost",
                "Fully Loaded Contribution"
            ],
            y=[
                net_revenue,
                -rider_cost,
                -packaging,
                -allocated_fixed_cost,
                0
            ],
            connector={"line": {"color": "#64748b"}},
            textposition="outside",
            text=[
                f"₹{net_revenue:,.0f}",
                f"-₹{rider_cost:,.0f}",
                f"-₹{packaging:,.0f}",
                f"-₹{allocated_fixed_cost:,.0f}",
                f"₹{fully_loaded_contribution:,.0f}"
            ],
            increasing={"marker": {"color": "#22c55e"}},
            decreasing={"marker": {"color": "#ef4444"}},
            totals={"marker": {"color": "#38bdf8"}}
        )
    )

    waterfall.update_layout(
        template="plotly_dark",
        title="How Night Owl Contribution Is Calculated",
        yaxis_title="Amount (₹)",
        showlegend=False,
        height=500
    )

    st.plotly_chart(waterfall, use_container_width=True)

    # Break-even analysis
    st.subheader("Break-even Analysis")

    break_even_variable_total = allocated_fixed_cost
    shortfall = max(0, -fully_loaded_contribution)

    left, right = st.columns(2)

    with left:
        st.metric(
            "Variable Contribution Required to Break Even",
            f"₹{break_even_variable_total:,.0f}"
        )

        st.metric(
            "Additional Contribution Needed",
            f"₹{shortfall:,.0f}"
        )

    with right:
        st.metric(
            "Current Variable Contribution / Order",
            f"₹{variable_per_order:,.2f}"
        )

        st.metric(
            "Fixed Cost / Delivered Order",
            f"₹{fixed_cost_per_order:,.2f}"
        )

    st.caption(
        "Break-even assumes the selected period's store coverage "
        "and fixed cost remain unchanged. Fixed store costs are "
        "₹2,300 per night-enabled store per calendar night."
    )



# --------------------------------------------------
# CITY PERFORMANCE
# --------------------------------------------------

elif page == "City Performance":

    st.subheader("Night Performance by City")

    city_data = (
        night.groupby("city")
        .agg(
            Orders=("order_id", "count"),
            Adjusted_GMV=("adjusted_gmv", "sum"),
            Variable_Contribution=("variable_contribution", "sum")
        )
        .reset_index()
    )

    selected_cities = (
        cities[1:] if selected_city == "All cities" else [selected_city]
    )
    city_data = (
        city_data.set_index("city")
        .reindex(selected_cities, fill_value=0)
        .rename_axis("city")
        .reset_index()
    )

    city_data["Allocated_Fixed_Cost"] = (
        number_of_days * STORES_PER_CITY * NIGHT_STORE_COST
    )

    city_data["Fully_Loaded_Contribution"] = (
        city_data["Variable_Contribution"]
        - city_data["Allocated_Fixed_Cost"]
    )

    city_data["Contribution_Per_Order"] = (
        city_data["Fully_Loaded_Contribution"]
        / city_data["Orders"].where(city_data["Orders"] > 0)
    )

    st.dataframe(
        city_data,
        use_container_width=True,
        hide_index=True
    )

    fig = px.bar(
        city_data,
        x="city",
        y="Fully_Loaded_Contribution",
        color="Fully_Loaded_Contribution",
        title="Fully Loaded Contribution by City",
        template="plotly_dark"
    )
    st.plotly_chart(fig, use_container_width=True)


# --------------------------------------------------
# HOURLY ANALYSIS
# --------------------------------------------------

elif page == "Hourly Analysis":

    st.subheader("Hourly Demand and Economics")

    if not filtered.empty:

        hourly = (
            filtered.groupby("hour")
            .agg(
                Orders=("order_id", "count"),
                Total_Contribution=("variable_contribution", "sum"),
                Average_Contribution=("variable_contribution", "mean")
            )
            .reindex(range(24), fill_value=0)
            .rename_axis("hour")
            .reset_index()
        )

        hourly["Average_Contribution"] = (
            hourly["Average_Contribution"].fillna(0)
        )

        col1, col2 = st.columns(2)

        with col1:
            fig = px.bar(
                hourly,
                x="hour",
                y="Orders",
                title="Delivered Orders by Hour",
                template="plotly_dark",
                labels={"hour": "Hour of Day", "Orders": "Orders"}
            )
            st.plotly_chart(fig, use_container_width=True)

        with col2:
            fig = px.line(
                hourly,
                x="hour",
                y="Average_Contribution",
                markers=True,
                title="Average Variable Contribution per Order",
                template="plotly_dark",
                labels={
                    "hour": "Hour of Day",
                    "Average_Contribution": "₹ per Order"
                }
            )
            fig.add_hline(y=0, line_dash="dash")
            st.plotly_chart(fig, use_container_width=True)

        st.dataframe(
            hourly,
            use_container_width=True,
            hide_index=True
        )

    else:
        st.warning("No orders found for the selected filters.")


# --------------------------------------------------
# EXPERIMENT ANALYSIS
# --------------------------------------------------


elif page == "Experiment Analysis":

    st.subheader("Free Delivery Experiment")

    st.caption(
        "Customer-level results across the full experiment period "
        "(28 Sep–22 Nov 2026). Includes assigned customers with zero orders. "
        "The KPI deltas below are unadjusted group differences; "
        "adjusted weekly estimates are shown in Weekly Trends."
    )

    control = experiment[
        experiment["experiment_group"] == "control"
    ].iloc[0]

    free = experiment[
        experiment["experiment_group"] == "free_delivery"
    ].iloc[0]

    order_lift = (
        free["night_orders_per_assigned_customer"]
        - control["night_orders_per_assigned_customer"]
    )

    contribution_change = (
        free["night_contribution_per_assigned_customer"]
        - control["night_contribution_per_assigned_customer"]
    )

    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric(
            "Night Orders / Customer",
            f'{free["night_orders_per_assigned_customer"]:.3f}',
            f"{order_lift:+.3f} vs control"
        )

    with col2:
        st.metric(
            "Night Contribution / Customer",
            f'₹{free["night_contribution_per_assigned_customer"]:.2f}',
            f"{contribution_change:+.2f} INR vs control",
            delta_color="normal"
        )

    with col3:
        st.metric(
            "Night Contribution / Order",
            f'₹{free["night_variable_contribution_per_order"]:.2f}',
            f'{free["night_variable_contribution_per_order"] - control["night_variable_contribution_per_order"]:+.2f} INR vs control',
            delta_color="normal"
        )

    st.divider()

    st.subheader("Experiment Group Summary")

    st.dataframe(
        experiment,
        use_container_width=True,
        hide_index=True
    )

    col1, col2 = st.columns(2)

    with col1:
        fig = px.bar(
            experiment,
            x="experiment_group",
            y="night_orders_per_assigned_customer",
            color="experiment_group",
            title="Night Orders per Assigned Customer",
            template="plotly_dark",
            text_auto=".3f"
        )
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        fig = px.bar(
            experiment,
            x="experiment_group",
            y="night_contribution_per_assigned_customer",
            color="experiment_group",
            title="Night Contribution per Assigned Customer (₹)",
            template="plotly_dark",
            text_auto=".2f"
        )
        st.plotly_chart(fig, use_container_width=True)

    st.info(
        "Business interpretation: Free delivery increased night "
        "ordering frequency, but reduced contribution per assigned "
        "customer. More orders did not translate into better economics."
    )



# --------------------------------------------------
# WEEKLY TRENDS
# --------------------------------------------------


elif page == "Weekly Trends":

    st.subheader("Experiment Weekly Trends")

    metric = st.selectbox(
        "Select metric",
        [
            "night_orders_per_customer",
            "total_orders_per_customer"
        ],
        format_func=lambda x: x.replace("_", " ").title()
    )

    fig = px.line(
        weekly,
        x="week_start",
        y=metric,
        color="experiment_group",
        markers=True,
        title=metric.replace("_", " ").title(),
        template="plotly_dark",
        labels={
            "week_start": "Week Starting",
            metric: "Orders per Customer",
            "experiment_group": "Experiment Group"
        }
    )

    st.plotly_chart(fig, use_container_width=True)

    st.divider()

    st.subheader("Adjusted Free Delivery Effect")

    selected_effect = effects[
        effects["metric"] == "night_orders"
    ].copy()

    selected_effect = selected_effect.sort_values("week_start")

    fig = px.line(
        selected_effect,
        x="week_start",
        y="adjusted_effect",
        markers=True,
        title="Adjusted Effect on Night Orders per Assigned Customer",
        template="plotly_dark",
        labels={
            "week_start": "Week Starting",
            "adjusted_effect": "Treatment Effect"
        }
    )

    fig.add_scatter(
        x=selected_effect["week_start"],
        y=selected_effect["ci_upper"],
        mode="lines",
        line=dict(width=0),
        showlegend=False,
        hoverinfo="skip"
    )

    fig.add_scatter(
        x=selected_effect["week_start"],
        y=selected_effect["ci_lower"],
        mode="lines",
        fill="tonexty",
        fillcolor="rgba(0, 180, 255, 0.15)",
        line=dict(width=0),
        name="95% Confidence Interval",
        hoverinfo="skip"
    )

    fig.add_hline(
        y=0,
        line_dash="dash",
        annotation_text="No treatment effect"
    )

    st.plotly_chart(fig, use_container_width=True)

    st.subheader("Weekly Statistical Results")

    st.dataframe(
        selected_effect[
            [
                "week_start",
                "adjusted_effect",
                "ci_lower",
                "ci_upper",
                "p_value"
            ]
        ],
        use_container_width=True,
        hide_index=True
    )

    st.info(
        "Interpretation: The night-order frequency advantage of free "
        "delivery weakened over time and was no longer statistically "
        "detectable in the final week. This is consistent with a fading "
        "novelty effect, but does not prove novelty was the cause."
    )


# --------------------------------------------------
# DATA EXPLORER
# --------------------------------------------------


elif page == "Data Explorer":

    st.subheader("Explore Delivered Orders")

    st.caption(
        "Inspect and download delivered-order records using "
        "the selected date and city filters."
    )

    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric("Filtered Orders", f"{len(filtered):,}")

    with col2:
        st.metric(
            "Cities Included",
            filtered["city"].nunique() if not filtered.empty else 0
        )

    with col3:
        st.metric(
            "Total Adjusted GMV",
            f'₹{filtered["adjusted_gmv"].sum():,.0f}'
            if not filtered.empty else "₹0"
        )

    st.divider()

    if not filtered.empty:

        st.write("### Order Records")

        st.dataframe(
            filtered,
            use_container_width=True,
            hide_index=True,
            height=500
        )

        csv = filtered.to_csv(index=False).encode("utf-8")

        st.download_button(
            label="Download Filtered Orders (CSV)",
            data=csv,
            file_name="zippto_filtered_orders.csv",
            mime="text/csv"
        )

    else:
        st.warning("No delivered orders found for the selected filters.")




# --------------------------------------------------
# ASK THE DATA
# --------------------------------------------------

elif page == "Ask the Data":

    st.subheader("Ask the Data")
    st.caption(
        "Ask business questions about Zippto Night Owl. "
        "Answers are retrieved from validated project reports."
    )

    st.info(
        "This is a rule-based analytics assistant. "
        "It does not use an external AI API or generate unsupported figures."
    )

    official = pd.read_csv(REPORTS / "business_questions_answers.csv")
    st.markdown("### Official 12 business questions")
    st.caption("Full-period answers and reproducible SQLite queries. Select a question to view its complete SQL and calculation definition.")
    st.dataframe(
        official[["question_number", "business_question", "calculated_answer"]].rename(
            columns={"question_number": "Q", "business_question": "Question", "calculated_answer": "Answer"}
        ),
        use_container_width=True, hide_index=True
    )
    selected = st.selectbox(
        "Select an official question to view its answer and SQL",
        official["question_number"].tolist(),
        format_func=lambda n: f"Q{n}. {official.loc[official.question_number == n, 'business_question'].iloc[0]}"
    )
    detail = official.loc[official.question_number == selected].iloc[0]
    st.markdown(f"**Answer:** {detail.calculated_answer}")
    st.caption(detail.calculation_definition)
    st.caption(detail.verification_source)
    st.code(detail.sql_query, language="sql")
    st.download_button(
        "Download all 12 answers and SQL (CSV)",
        (REPORTS / "business_questions_answers.csv").read_bytes(),
        file_name="business_questions_answers.csv", mime="text/csv"
    )

    with st.expander("Bonus: Do night users order more during the day too?"):
        comparison_bonus = pd.read_csv(REPORTS / "night_vs_non_night_daytime.csv")
        st.dataframe(comparison_bonus.round(3), use_container_width=True, hide_index=True)
        st.caption("Daytime orders per assigned user are nearly identical: 3.439 vs 3.437. All assigned users, including those with no orders, are included. Descriptive, not causal.")

    examples = [
        "Is Night Owl profitable?",
        "Which city performs best?",
        "How many Night Owl orders were delivered?",
        "What happened when free delivery was offered?",
        "How many Night Owl customers also order during daytime?",
        "Do night users order more during the day too?",
        "What is the four-week demand forecast?"
    ]

    with st.expander("Example questions", expanded=True):
        for example in examples:
            st.markdown(f"- {example}")

    question = st.chat_input("Ask a question about Zippto Night Owl...")

    if question:

        topic = question_topic(question)
        normalized = " ".join(re.findall(r"[a-z0-9]+", question.lower()))
        official_matches = official.loc[
            official.business_question.map(
                lambda q: " ".join(re.findall(r"[a-z0-9]+", q.lower()))
            ).eq(normalized)
        ]
        numbered = re.fullmatch(r"(?:q|question) ?(1[0-2]|[1-9])", normalized)
        if numbered:
            official_matches = official.loc[official.question_number == int(numbered.group(1))]
        if not official_matches.empty:
            topic = "official"
        answer = None

        night_orders = int(pnl_report["delivered_night_orders"].iloc[0])
        fully_loaded = float(
            pnl_report["fully_loaded_contribution"].iloc[0]
        )
        contribution_per_order = float(
            pnl_report["fully_loaded_contribution_per_order"].iloc[0]
        )
        variable_contribution = float(
            pnl_report["variable_contribution"].iloc[0]
        )
        fixed_cost = float(pnl_report["fixed_store_cost"].iloc[0])

        if topic == "official":
            matched = official_matches.iloc[0]
            answer = (
                f"**Q{matched.question_number}. {matched.business_question}**\n\n"
                f"{matched.calculated_answer}\n\n"
                f"{matched.calculation_definition}\n\n"
                f"Verification: {matched.verification_source}"
            )
        elif topic == "profitability":
            answer = (
                f"**Night Owl is currently loss-making after fixed store costs.**\n\n"
                f"- Delivered night orders: {night_orders:,}\n"
                f"- Variable contribution: ₹{variable_contribution:,.2f}\n"
                f"- Fixed store costs: ₹{fixed_cost:,.2f}\n"
                f"- Fully loaded contribution: ₹{fully_loaded:,.2f}\n"
                f"- Fully loaded contribution per order: ₹{contribution_per_order:,.2f}\n\n"
                "Orders generate positive variable contribution, but this "
                "does not cover the allocated night store costs."
            )

        elif topic == "city":
            best = city_report.loc[
                city_report["delivered_orders"].idxmax()
            ]
            closest = city_report.loc[
                city_report["fully_loaded_contribution_per_order"].idxmax()
            ]
            worst = city_report.loc[
                city_report["fully_loaded_contribution_per_order"].idxmin()
            ]

            city_table = city_report[
                [
                    "city",
                    "delivered_orders",
                    "fully_loaded_contribution",
                    "fully_loaded_contribution_per_order"
                ]
            ].sort_values("delivered_orders", ascending=False)

            answer = (
                f"**{best['city']} has the highest night order volume** "
                f"with {int(best['delivered_orders']):,} orders.\n\n"
                f"**{closest['city']} is closest to break-even** at "
                f"₹{closest['fully_loaded_contribution_per_order']:,.2f} per order.\n\n"
                f"**{worst['city']} has the weakest fully loaded "
                f"contribution per order** at "
                f"₹{worst['fully_loaded_contribution_per_order']:,.2f}.\n\n"
                "See the city performance table below."
            )

        elif topic == "daytime":
            daytime = pd.read_csv(
                REPORTS / "night_customer_daytime_summary.csv"
            )
            metrics = dict(zip(daytime["metric"], daytime["value"]))
            comparison = pd.read_csv(REPORTS / "night_vs_non_night_daytime.csv")
            night_rate = comparison.loc[comparison.cohort.eq("Night users"), "daytime_orders_per_user"].iloc[0]
            non_night_rate = comparison.loc[comparison.cohort.eq("Non-night users"), "daytime_orders_per_user"].iloc[0]
            relative = 100 * (night_rate / non_night_rate - 1)

            answer = (
                f"**{metrics['Also ordered during daytime']:,.0f} of "
                f"{metrics['Night Owl customers']:,.0f} Night Owl customers "
                f"also placed daytime orders.**\n\n"
                f"- Daytime ordering share: "
                f"{metrics['Daytime ordering share among Night Owl customers']:.2f}%\n"
                f"- Daytime orders by these customers: "
                f"{metrics['Daytime orders by Night Owl customers']:,.0f}\n"
                f"- Daytime GMV: "
                f"₹{metrics['Daytime GMV by Night Owl customers']:,.2f}\n\n"
                f"**Do they order more during the day than non-night users?** "
                f"Daytime orders per assigned user were {night_rate:.3f} for night users "
                f"and {non_night_rate:.3f} for non-night users ({relative:+.2f}% relative difference). "
                "The rates are nearly identical when zero-order users are included. "
                "This is a descriptive association, not proof of incremental daytime demand."
            )

        elif topic == "forecast":
            forecast = pd.read_csv(
                REPORTS / "night_demand_forecast.csv"
            )

            answer = (
                "**Four-week Night Owl order forecast**\n\n"
                + "The forecast table is displayed below."
                + "\n\nThe recent-trend scenario is the recommended base "
                "case. The full-period scenario is a downside case. "
                "These are indicative linear forecasts based on eight "
                "historical weeks, with a forecast origin of 22 November "
                "2026. These are projections for 23 November–20 December "
                "2026, not actual results or a forecast from today's date."
            )

        elif topic == "experiment":
            control = experiment.loc[
                experiment["experiment_group"] == "control"
            ].iloc[0]

            treatment = experiment.loc[
                experiment["experiment_group"] == "free_delivery"
            ].iloc[0]

            order_lift = (
                treatment["night_orders_per_assigned_customer"]
                - control["night_orders_per_assigned_customer"]
            )

            contribution_change = (
                treatment["night_contribution_per_assigned_customer"]
                - control["night_contribution_per_assigned_customer"]
            )

            contribution_order_change = (
                treatment["night_variable_contribution_per_order"]
                - control["night_variable_contribution_per_order"]
            )

            answer = (
                "**Free delivery increased night order frequency but "
                "reduced contribution.**\n\n"
                f"- Control night orders/customer: "
                f"{control['night_orders_per_assigned_customer']:.3f}\n"
                f"- Free-delivery night orders/customer: "
                f"{treatment['night_orders_per_assigned_customer']:.3f}\n"
                f"- Frequency difference: +{order_lift:.3f} orders/customer\n"
                f"- Relative lift: {100 * order_lift / control['night_orders_per_assigned_customer']:.2f}%\n"
                f"- Night contribution/customer change: "
                f"₹{contribution_change:,.2f}\n"
                f"- Night variable contribution/order change: "
                f"₹{contribution_order_change:,.2f}\n\n"
                "These are unadjusted group differences. Adjusted weekly "
                "results show that the order-frequency advantage faded and "
                "was no longer statistically detectable in the final observed week."
            )

        elif topic == "customers":
            daytime = pd.read_csv(REPORTS / "night_customer_daytime_summary.csv")
            metrics = dict(zip(daytime["metric"], daytime["value"]))
            answer = (
                f"**{metrics['Night Owl customers']:,.0f} distinct customers** "
                "placed at least one delivered Night Owl order during the "
                "full launch period (28 September–22 November 2026)."
            )

        elif topic == "orders":
            answer = (
                f"**Night Owl delivered {night_orders:,} orders** "
                "between 28 September and 22 November 2026."
            )

        else:
            answer = (
                "I couldn't confidently match that question to the "
                "validated analysis yet.\n\n"
                "Try asking about profitability, city performance, "
                "free delivery, daytime customers, order volume or "
                "the four-week forecast."
            )

        st.markdown("### Answer")
        st.markdown(answer)
        if topic == "official":
            st.code(matched.sql_query, language="sql")

        if topic == "city":
            st.dataframe(city_table, use_container_width=True, hide_index=True)

        if topic == "daytime":
            st.dataframe(
                comparison.round({"daytime_orders_per_user": 3, "daytime_buyer_pct": 2,
                                  "daytime_orders_per_daytime_buyer": 3}),
                use_container_width=True, hide_index=True
            )
            st.caption("All experiment-assigned users, 28 September–22 November 2026; zero-order users included.")
        if topic == "forecast":
            st.dataframe(forecast, use_container_width=True, hide_index=True)

# --------------------------------------------------
# FOOTER
# --------------------------------------------------

st.divider()

st.caption(
    "ZIPTTO NIGHT OWL ANALYTICS · 2026 · INTERNAL BUSINESS ANALYSIS"
)
