import json
from pathlib import Path

from travel_intent import resolve_travel_question


BASE_DIR = Path(__file__).resolve().parent

profile = json.loads(
    (BASE_DIR / "config" / "applicant_profile.json")
    .read_text(encoding="utf-8")
)


TEST_CASES = [

    # General willingness.

    ("Are you willing to travel?", "Yes"),
    ("Would you be willing to travel?", "Yes"),
    ("Are you comfortable with travel?", "Yes"),

    # Direct percentage questions.

    ("Are you willing to travel up to 10%?", "Yes"),
    ("Are you willing to travel up to 25%?", "Yes"),
    ("Are you willing to travel up to 50%?", "No"),
    ("Are you willing to travel 25.01%?", "No"),

    (
        "Are you willing to travel 50% of the time?",
        "No"
    ),
    (
        "Are you willing to travel 10-15%?",
        "Yes"
    ),
    (
        "Are you willing to travel 20-30%?",
        "No"
    ),
    (
        "Are you comfortable with 25% travel?",
        "Yes"
    ),
    (
        "Are you comfortable with 30% travel?",
        "No"
    ),

    # Domestic and overnight travel.

    ("Are you willing to travel domestically?", "Yes"),
    ("Are you willing to travel overnight?", "Yes"),

    (
        "Are you comfortable with overnight domestic travel?",
        "Yes"
    ),
    (
        "Are you willing to travel domestically up to 25%?",
        "Yes"
    ),
    (
        "Are you willing to travel domestically up to 50%?",
        "No"
    ),
    (
        "Are you willing to travel within the United States?",
        "Yes"
    ),

    # International travel.

    ("Are you willing to travel internationally?", "No"),
    ("Are you willing to travel overseas?", "No"),
    ("Are you willing to travel abroad?", "No"),

    (
        "Are you comfortable with international travel?",
        "No"
    ),
    (
        "Are you comfortable with domestic and international travel?",
        "No"
    ),
    (
        "Are you willing to travel outside the United States?",
        "No"
    ),
    (
        "Are you willing to travel internationally up to 10%?",
        "No"
    ),

    # Occasional travel.

    ("Are you willing to travel occasionally?", "Yes"),
    ("Are you comfortable with occasional travel?", "Yes"),

    (
        "Are you comfortable with occasional international travel?",
        "No"
    ),

    # Contextual questions.

    (
        "This position requires 10-15% travel. "
        "Are you comfortable with this requirement?",
        "Yes"
    ),
    (
        "This position requires 50% travel. "
        "Are you willing to travel?",
        "No"
    ),
    (
        "This role requires 20% overnight domestic travel. "
        "Are you comfortable with this travel requirement?",
        "Yes"
    ),
    (
        "This role requires international travel. "
        "Are you willing to meet this requirement?",
        "No"
    ),
    (
        "This position requires occasional travel. "
        "Are you willing to travel?",
        "Yes"
    ),
    (
        "This job requires up to 25% travel. "
        "Are you comfortable with this level of travel?",
        "Yes"
    ),
    (
        "The role requires up to 75% travel. "
        "Are you willing to meet this travel requirement?",
        "No"
    ),

    # Required-field markers.

    ("Are you willing to travel up to 25%? *", "Yes"),
    ("Are you willing to travel internationally?*", "No"),

    # Unsupported question intents.

    ("How much are you willing to travel?", None),
    ("What percentage of travel would you accept?", None),
    ("How often have you traveled for work?", None),

    (
        "Do you have experience coordinating international travel?",
        None
    ),
    (
        "Do you have experience booking domestic travel?",
        None
    ),
    ("Do you agree to the travel policy?", None),
    ("Do you accept this travel contract?", None),
    ("Are you not willing to travel?", None),

    # Compound and conditional requirements.

    ("Are you willing to travel and relocate?", None),

    (
        "Are you willing to travel 10% and work weekends?",
        None
    ),
    (
        "Are you willing to travel if necessary?",
        None
    ),
    (
        "Are you willing to travel depending on business needs?",
        None
    ),
    (
        "Are you willing to travel using your personal vehicle?",
        None
    ),
    (
        "Are you willing to travel internationally or domestically?",
        None
    ),

    # Ambiguous frequency.

    ("Are you willing to travel twice per month?", None),
    ("Are you willing to travel every week?", None),
    ("Are you comfortable with frequent travel?", None),
    ("Are you comfortable with extensive travel?", None),

    (
        "Are you willing to travel at least 10%?",
        None
    ),
    (
        "Are you willing to travel approximately 25%?",
        None
    ),

    # Invalid percentages.

    ("Are you willing to travel 110%?", None),
    ("Are you willing to travel -10%?", None),
    ("Are you willing to travel 25-10%?", None),
    ("Are you willing to travel 2,5%?", None),
    ("Are you willing to travel 10.5.5%?", None),
    ("Are you willing to travel .5%?", None),
    ("Are you willing to travel 10%%?", None),

    # Contextual protections.

    (
        "This position requires 10% travel. "
        "Do you agree to the travel policy?",
        None
    ),
    (
        "This position requires 10% travel. "
        "Are you willing to relocate?",
        None
    ),
    (
        "This position requires 10% travel and relocation. "
        "Are you comfortable with this requirement?",
        None
    ),
    (
        "This position requires 10% travel. "
        "Are you willing to travel? "
        "Can you work weekends?",
        None
    ),
    (
        "This position requires 10% travel "
        "and additional unpaid duties. "
        "Are you comfortable with this requirement?",
        None
    ),

    # Missing or unrelated questions.

    ("This position requires 25% travel.", None),
    ("Are you comfortable with this requirement?", None),
    ("Do you have Power BI experience?", None),
    ("Annual salary is $75,000.", None),
    ("", None)
]


def main():

    passed = 0
    failed = 0

    print("=" * 65)
    print("TRAVEL INTENT DETECTION TEST")
    print("=" * 65)

    for index, (question, expected) in enumerate(
        TEST_CASES, start=1
    ):

        try:

            result = resolve_travel_question(
                question,
                profile
            )

            actual = result["answer"]

            expected_source = (
                "travel_preferences"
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

        except Exception as error:

            failed += 1

            print(f"\nTest {index}: ERROR")
            print(f"Question: {question}")
            print(f"Error: {error}")

    print("\n" + "=" * 65)
    print("TRAVEL INTENT TEST SUMMARY")
    print("=" * 65)
    print(f"Tests performed: {len(TEST_CASES)}")
    print(f"Tests passed:    {passed}")
    print(f"Tests failed:    {failed}")
    print("=" * 65)

    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
