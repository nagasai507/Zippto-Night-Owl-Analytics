"""Read-only validation of official M3 questions, answer values and SQL."""
import pandas as pd
from answer_business_questions import REPORTS, ORDERS, calculate, questions

EXPECTED = [
    "316,981",
    "1. Bengaluru: INR 32,123,771.74; 2. Mumbai: INR 29,164,027.49; 3. Gurugram: INR 17,017,372.66; 4. Hyderabad: INR 16,815,852.52",
    "16.89% (29,343 / 173,726)",
    "Night: INR 475.08; Day: INR 575.30",
    "Night: 80.31% (23,566 / 29,343); Day: 66.58% (96,136 / 144,383)",
    "Night: INR -24.36; Day: INR 94.88",
    "Hyderabad: INR -54.67 per night order",
    "85.72% (7,687 / 8,968)",
    "Night: 2.72%; Day: 1.81%",
    "3,702",
    "102,224",
    "Free delivery: 0.746706 (15,754 / 21,098); Control: 0.650129 (13,589 / 20,902); Lift: 14.85%",
]


def validate(orders_path=ORDERS):
    published = pd.read_csv(REPORTS / "business_questions_answers.csv", dtype={"calculated_answer": str})
    actual = calculate(orders_path)
    assert published.question_number.tolist() == list(range(1, 13))
    assert published.calculated_answer.tolist() == EXPECTED
    fields = ["question_number", "business_question", "calculated_answer", "sql_query", "calculation_definition"]
    pd.testing.assert_frame_equal(published[fields], actual[fields])
    assert published.sql_query.str.endswith(";").all()
    assert published.verification_source.notna().all()
    assert len(questions()) == 12
    print("PASS: all 12 official M3 answers and SQL match; Q1-Q9 SQL executed.")
    print("Q10-Q12: raw SQL executed when raw inputs exist; otherwise documented audit/aggregate evidence.")


if __name__ == "__main__":
    validate()
