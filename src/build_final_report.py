from pathlib import Path
import pandas as pd
import json

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from xml.sax.saxutils import escape

from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    PageBreak, KeepTogether
)

BASE = Path(__file__).resolve().parent.parent
REPORTS = BASE / "reports"
OUTPUT = REPORTS / "Zippto_Night_Owl_Final_Report.pdf"

FONT_PATH = Path("C:/Windows/Fonts/ARIALUNI.TTF")
pdfmetrics.registerFont(TTFont("ArialUnicode", str(FONT_PATH)))

styles = getSampleStyleSheet()
for style_name in styles.byName:
    styles[style_name].fontName = "ArialUnicode"
styles.add(ParagraphStyle(
    name="CoverTitle", parent=styles["Title"],
    fontSize=25, leading=31, alignment=TA_CENTER,
    textColor=colors.HexColor("#17365D"), spaceAfter=14
))
styles.add(ParagraphStyle(
    name="SubTitle", parent=styles["Normal"],
    fontSize=11, leading=17, alignment=TA_CENTER,
    textColor=colors.HexColor("#526579")
))
styles.add(ParagraphStyle(
    name="Section", parent=styles["Heading1"],
    fontSize=17, leading=22, textColor=colors.HexColor("#17365D"),
    spaceBefore=12, spaceAfter=9
))
styles.add(ParagraphStyle(
    name="SubSection", parent=styles["Heading2"],
    fontSize=12, leading=16, textColor=colors.HexColor("#24527A"),
    spaceBefore=9, spaceAfter=5
))
styles.add(ParagraphStyle(
    name="BodyCustom", parent=styles["BodyText"],
    fontSize=9, leading=14, spaceAfter=7
))
styles.add(ParagraphStyle(
    name="SmallCustom", parent=styles["BodyText"],
    fontSize=7, leading=9
))
styles.add(ParagraphStyle(
    name="Question", parent=styles["BodyText"],
    fontSize=9, leading=13, spaceBefore=6, spaceAfter=3,
    textColor=colors.HexColor("#17365D")
))

story = []

def P(text, style="BodyCustom"):
    story.append(Paragraph(escape(str(text)), styles[style]))

def section(title):
    P(title, "Section")

def subsection(title):
    P(title, "SubSection")

def para(text):
    P(text)

def money(value):
    return f"INR {float(value):,.2f}"

def load_csv(name):
    path = REPORTS / name
    return pd.read_csv(path) if path.exists() else pd.DataFrame()

def add_table(headers, rows, widths=None, font=7):
    data = [[Paragraph(escape(str(x)), styles["SmallCustom"]) for x in headers]]
    for row in rows:
        data.append([
            Paragraph(escape(str(x)), styles["SmallCustom"]) for x in row
        ])
    table = Table(data, colWidths=widths, repeatRows=1, hAlign="LEFT")
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#17365D")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#D5DDE5")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1),
         [colors.white, colors.HexColor("#F2F6FA")]),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    story.append(table)
    story.append(Spacer(1, 7))

def add_csv_table(filename, columns, labels=None, widths=None, decimals=2):
    df = load_csv(filename)
    if df.empty:
        para(f"Source file unavailable: {filename}")
        return
    available = [c for c in columns if c in df.columns]
    if not available:
        para(f"Expected columns unavailable in {filename}.")
        return
    labels = labels or available
    rows = []
    for _, record in df[available].iterrows():
        row = []
        for col in available:
            value = record[col]
            if pd.isna(value):
                row.append("—")
            elif isinstance(value, (float,)):
                row.append(f"{value:,.{decimals}f}")
            else:
                row.append(str(value))
        rows.append(row)
    add_table(labels, rows, widths)

def add_markdown_file(filename):
    path = REPORTS / filename
    if not path.exists():
        para(f"Source document unavailable: {filename}")
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            story.append(Spacer(1, 3))
        elif line.startswith("# "):
            P(line[2:], "Section")
        elif line.startswith("## "):
            P(line[3:], "SubSection")
        elif line.startswith("- "):
            para("• " + line[2:])
        else:
            para(line.replace("**", "").replace("`", ""))

def footer(canvas, doc):
    canvas.saveState()
    width, height = A4
    canvas.setStrokeColor(colors.HexColor("#D5DDE5"))
    canvas.line(18*mm, 15*mm, width-18*mm, 15*mm)
    canvas.setFont("ArialUnicode", 7)
    canvas.setFillColor(colors.HexColor("#64748B"))
    canvas.drawString(18*mm, 10*mm, "ZIPPTO NIGHT OWL | ANALYTICS REPORT")
    canvas.drawRightString(width-18*mm, 10*mm, f"Page {doc.page}")
    canvas.restoreState()

# COVER
story.append(Spacer(1, 38*mm))
P("ZIPPTO NIGHT OWL", "CoverTitle")
P("Data Analytics, Unit Economics & Experiment Evaluation", "SubTitle")
story.append(Spacer(1, 10*mm))
P("Final Challenge Report", "SubTitle")
story.append(Spacer(1, 7*mm))
P("Analysis period: 28 September – 22 November 2026", "SubTitle")
P("Four cities | Midnight–4 AM delivery | 8-week experiment", "SubTitle")
story.append(Spacer(1, 30*mm))
P("Executive conclusion", "SubSection")
para(
    "Night Owl demonstrates positive variable contribution, but its "
    "allocated night-store fixed costs exceed that contribution. The "
    "observed programme therefore produces a fully loaded loss. Free "
    "delivery increases ordering frequency, but the experiment also "
    "shows a material reduction in contribution. The evidence supports "
    "optimisation and targeted testing rather than unconditional expansion."
)
story.append(PageBreak())

# EXECUTIVE SUMMARY
section("1. Executive Summary")
add_table(
    ["Metric", "Verified result"],
    [
        ["Delivered Night Owl orders", "29,343"],
        ["Gross GMV", "INR 13,940,154.26"],
        ["Refund-adjusted GMV", "INR 13,561,155.98"],
        ["Variable contribution", "INR 1,345,906.95"],
        ["Allocated fixed store costs", "INR 2,060,800.00"],
        ["Fully loaded contribution", "INR -714,893.05"],
        ["Fully loaded contribution/order", "INR -24.36"],
        ["On-time delivery", "80.31%"],
        ["Night Owl active customers", "8,968"],
    ]
)
para(
    "Decision: optimise the operating model before expanding. The "
    "programme covers variable costs but does not recover allocated "
    "night-store costs. City economics vary substantially, and the "
    "free-delivery treatment's contribution disadvantage persists."
)

# M1
section("2. M1 — Data Quality and Cleaning")
para(
    "The raw source contained 340,249 order records. Cleaning removed "
    "repeated order IDs after checking normalized transaction fields, "
    "then excluded records explicitly marked as test orders."
)
add_table(
    ["Cleaning stage", "Rows before", "Rows after", "Rows removed"],
    [
        ["Raw input", "340,249", "340,249", "0"],
        ["Duplicate order removal", "340,249", "336,547", "3,702"],
        ["Test order exclusion", "336,547", "335,647", "900"],
    ]
)
subsection("Issues identified and treatment")
add_table(
    ["Issue", "Finding", "Treatment"],
    [
        ["Duplicate order IDs", "3,702 duplicate groups; normalized records matched",
         "Retained one record per order ID"],
        ["City spelling variants", "Bangalore, BLR, Bombay, Gurgaon, Hyd and case variants",
         "Mapped to four canonical city names"],
        ["Mixed timestamps", "UTC Z timestamps and timezone-naive app timestamps",
         "Interpreted legacy timestamps as UTC and app timestamps as IST; normalized to IST"],
        ["Night window", "Midnight boundary requires local-time handling",
         "Used 00:00–03:59 IST; hour 4 excluded"],
        ["Refund rows", "10,005 non-test refund adjustments linked to delivered originals",
         "Attached refund GMV to original order; excluded refund rows as separate deliveries"],
        ["Test orders", "900 records after duplicate removal",
         "Excluded from business-performance analysis"],
        ["Missing delivery duration", "18,921 records in raw data",
         "Retained; excluded from on-time denominator when duration unavailable"],
        ["Unknown customer IDs", "917 raw records, all test orders",
         "Removed through test-order exclusion"],
    ]
)
para(
    "Refund records were linked using the original order reference. "
    "Refunds occurred six hours after the original delivered order. "
    "Refund GMV was assigned to the original order's city and hour. "
    "The original discount was retained because refund-specific discount "
    "reversal data was unavailable."
)
para(
    "The raw data contained 10,128 refund rows; 10,005 remained after "
    "test-order exclusion. Refunds are adjustments, not additional "
    "delivered orders. Cancelled orders were excluded from delivered-order "
    "contribution calculations."
)

# M2
section("3. M2 — Unit Economics")
para(
    "Net revenue = 22% × (refund-adjusted GMV − discount) + delivery fee. "
    "Variable contribution = net revenue − rider cost − packaging cost. "
    "Night fixed store costs were allocated across all 16 night-enabled "
    "stores for 56 nights."
)
add_table(
    ["P&L component", "Amount (INR)"],
    [
        ["Gross GMV", "13,940,154.26"],
        ["Refund adjustment", "-378,998.28"],
        ["Refund-adjusted GMV", "13,561,155.98"],
        ["Discounts", "318,078.94"],
        ["Delivery fees", "339,725.00"],
        ["Net revenue", "3,253,201.95"],
        ["Rider costs", "1,701,894.00"],
        ["Packaging costs", "205,401.00"],
        ["Variable contribution", "1,345,906.95"],
        ["Night store fixed costs", "2,060,800.00"],
        ["Fully loaded contribution", "-714,893.05"],
    ]
)
subsection("City-level night economics")
add_csv_table(
    "night_economics_by_city.csv",
    ["city", "delivered_orders", "variable_contribution",
     "allocated_fixed_cost", "fully_loaded_contribution",
     "fully_loaded_contribution_per_order"],
    ["City", "Orders", "Variable contribution",
     "Fixed cost", "Fully loaded contribution", "Per order"],
    [25*mm, 18*mm, 27*mm, 22*mm, 28*mm, 25*mm]
)
subsection("Hourly contribution by band")
add_csv_table(
    "economics_by_city_hour_band.csv",
    ["city", "hour_band", "delivered_orders", "net_revenue", "variable_contribution",
     "variable_contribution_per_order"],
    ["City", "Hour band", "Orders", "Net revenue", "Variable contribution",
     "Contribution/order"],
    [22*mm, 25*mm, 17*mm, 27*mm, 29*mm, 25*mm]
)
para(
    "Night orders generate INR 45.87 variable contribution per order, "
    "but the allocated fixed cost is approximately INR 70.23 per order. "
    "The resulting fully loaded contribution is INR -24.36 per order."
)
para(
    "The fixed-cost allocation covers 16 stores × 56 nights × INR 2,300 "
    "per store-night = INR 2,060,800. The allocation included all "
    "expected store-nights; zero-order store-nights were checked and "
    "none were found."
)

# M3
section("4. M3 — Answers to the 12 Business Questions")
questions = [
    ("1. What is total Night Owl GMV?",
     "Gross GMV: INR 13,940,154.26; refund-adjusted GMV: INR 13,561,155.98."),
    ("2. What percentage of orders are Night Owl?",
     "16.89% of delivered orders during the post-launch period."),
    ("3. What is AOV for Night Owl versus regular orders?",
     "Night Owl: INR 475.08; regular: INR 575.30."),
    ("4. What is the Night Owl customer conversion rate?",
     "21.35% (8,968 of 42,000 assigned customers). This is a purchaser-rate proxy, not true session conversion."),
    ("5. How many active Night Owl customers are there?",
     "8,968 distinct customers with at least one delivered Night Owl order."),
    ("6. What is the customer repeat rate?",
     "93.25% (37,611 of 40,334 ordering customers) had at least two delivered orders."),
    ("7. What is Night Owl on-time delivery?",
     "80.31% (23,566 of 29,343 delivered Night Owl orders)."),
    ("8. What is Night Owl margin contribution?",
     "Fully loaded contribution: INR -714,893.05, or INR -24.36 per order."),
    ("9. Which city has the highest Night Owl volume?",
     "Bengaluru, with 10,070 delivered Night Owl orders."),
    ("10. How many night-enabled stores are there?",
     "16 stores, four in each of the four cities."),
    ("11. What is average Night Owl rider cost?",
     "INR 58.00 per delivered Night Owl order."),
    ("12. What is the weekly growth trend?",
     "Eight measured weeks ranged from 3,538 to 3,946 orders. Weekly orders declined from the launch week and then stabilised; sustained growth is not demonstrated."),
]
for q, a in questions:
    P(q, "Question")
    para(a)
para(
    "Definitions: Night Owl is 00:00–03:59 IST from 28 September to "
    "22 November 2026. Regular AOV uses delivered orders in the same "
    "post-launch period. Repeat rate uses the full delivered-order "
    "dataset. The dataset has no session or visitor table, so true "
    "funnel conversion cannot be measured."
)

# M4
section("5. M4 — Free-Delivery Experiment")
para(
    "The experiment assigned 42,000 customers: 20,902 to control and "
    "21,098 to free delivery. Outcomes were calculated at customer level, "
    "including assigned customers with zero orders. City composition "
    "was balanced (chi-square p = 0.4925). Signup-date distributions "
    "showed a small imbalance, so adjusted regressions controlled for "
    "city and signup timing."
)
add_table(
    ["Metric", "Control", "Free delivery"],
    [
        ["Assigned customers", "20,902", "21,098"],
        ["Night buyers", "4,426", "4,542"],
        ["Night purchase rate", "21.18%", "21.53%"],
        ["Night orders/customer", "0.650", "0.747"],
        ["Night contribution/customer", "INR 38.44", "INR 25.71"],
        ["Night contribution/order", "INR 59.13", "INR 34.43"],
        ["Night delivery fees", "INR 339,725", "INR 0"],
    ]
)
subsection("Adjusted treatment effects")
add_table(
    ["Outcome", "Adjusted effect", "95% confidence interval", "p-value"],
    [
        ["Total orders/customer", "+0.1289",
         "+0.0632 to +0.1946", "0.00012"],
        ["Night orders/customer", "+0.0968",
         "+0.0672 to +0.1264", "<0.000001"],
        ["Total contribution/customer", "INR -7.82",
         "-14.00 to -1.64", "0.0132"],
        ["Night contribution/customer", "INR -12.74",
         "-14.35 to -11.12", "<0.000001"],
        ["Night buyer probability", "+0.36 pp",
         "-0.43 to +1.14 pp", "0.3745"],
    ]
)
para(
    "Free delivery increased night-order frequency, but the treatment "
    "reduced night contribution per assigned customer by approximately "
    "INR 12.74. Night purchase probability was not statistically "
    "different. The adjusted weekly order-frequency advantage declined "
    "from about 0.029 orders/customer in the first week to effectively "
    "zero in the final week."
)
para(
    "Interpretation: the pattern is consistent with a fading novelty "
    "effect, but weekly comparisons are exploratory and involve multiple "
    "tests. They should not be treated as definitive proof of novelty."
)

# M5
section("6. M5 — Dashboard")
para(
    "The interactive Streamlit dashboard contains Executive Overview, "
    "Night Profitability, City Performance, Hourly Analysis, Experiment "
    "Analysis, Weekly Trends, Data Explorer and Ask the Data."
)
para(
    "The dashboard provides city, hour, week and experiment context, "
    "operating metrics, profitability analysis, experiment comparisons, "
    "weekly confidence intervals, data exploration and downloadable "
    "data. Ask the Data uses a transparent rule-based mapping to "
    "validated report outputs; it does not call an external LLM."
)
para(
    "Public dashboard URL: https://zippto-night-owl-analytics-by-nagasai.streamlit.app/"
)

# M6
section("7. M6 — CFO Decision Memo")
add_markdown_file("cfo_decision_memo.md")

# M7
section("8. M7 — AI Judgment and Validation")
add_markdown_file("ai_judgment.md")

# BONUSES
section("9. Bonus 1 — Daytime Ordering by Night Owl Customers")
add_csv_table(
    "night_customer_daytime_summary.csv",
    ["metric", "value"],
    ["Metric", "Value"]
)
para(
    "Among 8,968 Night Owl customers, 7,740 (86.31%) also placed "
    "daytime orders. These customers placed 30,842 daytime orders. "
    "This is an observed association, not proof that Night Owl caused "
    "incremental daytime demand or GMV."
)
para(
    "The daytime GMV analysis is gross GMV and should not be interpreted "
    "as refund-adjusted revenue or contribution."
)

section("10. Bonus 2 — Four-Week Night Demand Forecast")
add_csv_table(
    "night_demand_forecast.csv",
    list(load_csv("night_demand_forecast.csv").columns),
    ["Week", "Full-period trend", "Recent-trend scenario"]
)
para(
    "The recent four-week trend is the recommended base case, indicating "
    "approximately 3,553 to 3,532 weekly orders. The full-period trend "
    "is a downside scenario, approximately 3,436 to 3,281 orders. "
    "The forecast is indicative and linear, based on only eight "
    "historical weeks; it does not model seasonality or external drivers."
)

# LIMITATIONS
section("11. Limitations and Assumptions")
for item in [
    "No session or visitor data: true funnel conversion cannot be calculated.",
    "The Night Owl launch date was inferred from the observed launch-volume change and the eight-week programme description.",
    "Refund GMV is linked to the original order; original discounts are retained because refund-specific discount reversals are unavailable.",
    "Cancelled orders are excluded from delivered-order contribution; cancellation costs are not modelled.",
    "Night fixed store cost is allocated at INR 2,300 per night-enabled store-night.",
    "The experiment shows a small signup-date imbalance; adjusted models control for city and signup timing.",
    "Weekly experiment effects are exploratory and subject to multiple-comparison risk.",
    "The demand forecast is a simple linear scenario, not a predictive model with seasonality.",
    "Daytime ordering among Night Owl customers is descriptive association, not causal attribution.",
]:
    para("• " + item)

section("12. Final Recommendation")
para(
    "Do not expand Night Owl uniformly in its current form. First test "
    "ways to close the INR 24.36 per-order fully loaded contribution gap. "
    "Prioritise operating improvements in Bengaluru and Mumbai, where "
    "fully loaded losses per order are smaller, while reviewing the "
    "cost structure and demand economics in Gurugram and Hyderabad. "
    "Avoid blanket free-delivery incentives: they increased order "
    "frequency but reduced contribution, and the frequency advantage "
    "faded by the final measured week. Continue with targeted, "
    "controlled experiments and evaluate incremental contribution, "
    "not order volume alone."
)

para(
    "Prepared from the project’s cleaned datasets, validated Python "
    "analysis, SQL outputs and dashboard reports. Monetary values are "
    "in Indian rupees (INR)."
)

doc = SimpleDocTemplate(
    str(OUTPUT), pagesize=A4,
    rightMargin=17*mm, leftMargin=17*mm,
    topMargin=17*mm, bottomMargin=21*mm,
    title="Zippto Night Owl Final Analytics Report",
    author="Zippto Night Owl Analytics Project"
)
doc.build(story, onFirstPage=footer, onLaterPages=footer)

print("PDF created:", OUTPUT)
print("File size:", OUTPUT.stat().st_size, "bytes")