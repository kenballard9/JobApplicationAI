import json
from pathlib import Path

from compensation_intent import (
    resolve_compensation_question
)


BASE_DIR = Path(__file__).resolve().parent

profile = json.loads(
    (BASE_DIR / "config" / "applicant_profile.json")
    .read_text(encoding="utf-8")
)


TEST_CASES = [

    # Approved annual salary questions.

    (
        "Annual salary is $75k. "
        "Are you comfortable with this salary?",
        "Yes"
    ),
    (
        "Annual salary is $55k-$80k. "
        "Are you comfortable with this salary range?",
        "Yes"
    ),
    (
        "Annual salary is $40k-$60k. "
        "Are you comfortable with this salary range?",
        "No"
    ),
    (
        "Annual salary is $65k. "
        "Does this salary meet your expectations?",
        "Yes"
    ),
    (
        "Annual salary is $64,999. "
        "Does this salary meet your expectations?",
        "No"
    ),
    (
        "The anticipated annual base salary "
        "for this position is $75,000-$95,000. "
        "Are you comfortable moving forward "
        "with this compensation range?",
        "Yes"
    ),

    # Hourly compensation.

    (
        "Pay is $35 per hour. "
        "Are you comfortable with this pay rate?",
        "Yes"
    ),
    (
        "Pay is $25 per hour. "
        "Are you comfortable with this pay rate?",
        "No"
    ),
    (
        "Pay is $31.25 per hour. "
        "Does this pay rate meet your expectations?",
        "Yes"
    ),
    (
        "Pay is $28-$40 per hour. "
        "Is this pay rate acceptable to you?",
        "Yes"
    ),

    # Commission and bonuses.

    (
        "Annual base salary is $65k plus commission. "
        "Are you comfortable with this salary?",
        "Yes"
    ),
    (
        "Annual base salary is $50k plus commission. "
        "Are you comfortable with this salary?",
        "No"
    ),
    (
        "Annual compensation is $100k OTE. "
        "Are you comfortable with this compensation?",
        None
    ),
    (
        "Annual compensation is $80k plus commission. "
        "Are you comfortable with this compensation?",
        None
    ),

    # Required-field markers.

    (
        "Annual salary is $75k. "
        "Are you comfortable with this salary? *",
        "Yes"
    ),
    (
        "Annual salary is $50k. "
        "Are you comfortable with this salary?*",
        "No"
    ),

    # Unsupported question intents.

    (
        "Annual salary is $75k. "
        "What is your desired salary?",
        None
    ),
    (
        "Annual salary is $75k. "
        "What is your current salary?",
        None
    ),
    (
        "Annual salary is $75k. "
        "What is your salary history?",
        None
    ),
    (
        "Annual salary is $75k. "
        "Do you accept this employment offer?",
        None
    ),
    (
        "Annual salary is $75k. "
        "Do you agree to this contract?",
        None
    ),
    (
        "Annual salary is $75k. "
        "Are you willing to relocate?",
        None
    ),
    (
        "Annual salary is $75k. "
        "Do you have experience with Power BI?",
        None
    ),
    (
        "Annual salary is $75k. "
        "Are you not comfortable with this salary?",
        None
    ),

    # Ambiguous compensation.

    (
        "Salary is $75k. "
        "Are you comfortable with this salary?",
        None
    ),
    (
        "Annual salary is up to $100k. "
        "Are you comfortable with this salary?",
        None
    ),
    (
        "Annual salary is CAD $90k. "
        "Are you comfortable with this salary?",
        None
    ),
    (
        "Annual salary is $75k for overnight shifts. "
        "Are you comfortable with this salary?",
        None
    ),
    (
        "Annual salary is $75k. "
        "Are you comfortable with this salary "
        "and relocating?",
        None
    ),
    (
        "Annual salary is $75k. "
        "Are you comfortable with this salary? "
        "Can you travel 50% of the time?",
        None
    ),
    (
        "Annual salary is $75k,000. "
        "Are you comfortable with this salary?",
        None
    ),
    (
        "Annual salary is $75k",
        None
    ),
    (
        "Are you comfortable with this salary?",
        None
    ),
    (
        "",
        None
    )
]


def main():

    passed = 0
    failed = 0

    print("=" * 65)
    print("COMPENSATION INTENT DETECTION TEST")
    print("=" * 65)

    for index, (question, expected) in enumerate(
        TEST_CASES, start=1
    ):

        result = resolve_compensation_question(
            question,
            profile
        )

        actual = result["answer"]

        expected_source = (
            "compensation_preferences"
            if expected is not None
            else None
        )

        success = (
            actual == expected
            and result["source"] == expected_source
            and result["requires_manual_review"]
            == (expected is None)
        )

        if success:
            passed += 1
            status = "PASS"
        else:
            failed += 1
            status = "FAIL"

        print(f"\nTest {index}: {status}")
        print(f"Question: {question}")
        print(f"Expected answer: {expected}")
        print(f"Actual answer: {actual}")
        print(f"Source: {result['source']}")
        print(f"Reason: {result['reason']}")

    print("\n" + "=" * 65)
    print("COMPENSATION INTENT TEST SUMMARY")
    print("=" * 65)
    print(f"Tests performed: {len(TEST_CASES)}")
    print(f"Tests passed:    {passed}")
    print(f"Tests failed:    {failed}")
    print("=" * 65)

    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
