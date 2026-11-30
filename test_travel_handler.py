import json
from copy import deepcopy
from pathlib import Path

from travel_handler import evaluate_travel


BASE_DIR = Path(__file__).resolve().parent

profile = json.loads(
    (BASE_DIR / "config" / "applicant_profile.json")
    .read_text(encoding="utf-8")
)


TEST_CASES = [

    # Accepted travel percentages.

    ("10% travel", "ACCEPT"),
    ("15% travel", "ACCEPT"),
    ("20% travel", "ACCEPT"),
    ("25% travel", "ACCEPT"),
    ("24.99% travel", "ACCEPT"),
    ("Up to 10% travel", "ACCEPT"),
    ("Up to 25% travel", "ACCEPT"),
    ("10-15% travel", "ACCEPT"),
    ("10%-15% travel", "ACCEPT"),
    ("10–15% travel", "ACCEPT"),
    ("10—15% travel", "ACCEPT"),
    ("10 to 15% travel", "ACCEPT"),
    ("20 to 25 percent travel", "ACCEPT"),
    ("0% travel", "ACCEPT"),

    # Excessive travel requirements.

    ("25.01% travel", "REJECT"),
    ("30% travel", "REJECT"),
    ("50% travel", "REJECT"),
    ("75% travel", "REJECT"),
    ("100% travel", "REJECT"),
    ("Up to 50% travel", "REJECT"),
    ("20-30% travel", "REJECT"),
    ("25%-50% travel", "REJECT"),

    # Domestic and overnight travel.

    ("10% domestic travel", "ACCEPT"),
    ("25% domestic travel", "ACCEPT"),
    ("30% domestic travel", "REJECT"),
    ("20% overnight domestic travel", "ACCEPT"),
    ("Overnight travel required", "ACCEPT"),
    ("Domestic travel required", "ACCEPT"),
    ("Travel within the United States", "ACCEPT"),

    # International travel.

    ("10% international travel", "REJECT"),
    ("International travel required", "REJECT"),
    ("Occasional international travel", "REJECT"),
    ("Domestic and international travel", "REJECT"),
    ("Overseas travel required", "REJECT"),
    ("Global travel required", "REJECT"),
    ("Worldwide travel required", "REJECT"),
    ("Travel outside the United States", "REJECT"),

    # Qualitative travel requirements.

    ("Occasional travel", "ACCEPT"),
    ("Occasional domestic travel", "ACCEPT"),
    ("Occasional overnight travel", "ACCEPT"),
    ("Travel required", "ACCEPT"),
    ("Are you willing to travel?", "ACCEPT"),
    ("Frequent travel", "MANUAL REVIEW"),
    ("Extensive travel", "MANUAL REVIEW"),
    ("Regular travel", "MANUAL REVIEW"),

    # Unsupported trip frequencies.

    ("Travel twice per month", "MANUAL REVIEW"),
    ("Two trips per month", "MANUAL REVIEW"),
    ("Weekly travel", "MANUAL REVIEW"),
    ("Monthly travel", "MANUAL REVIEW"),
    ("Travel 3 days per week", "MANUAL REVIEW"),
    ("Travel every month", "MANUAL REVIEW"),

    # Ambiguous percentages.

    ("At least 10% travel", "MANUAL REVIEW"),
    ("More than 20% travel", "MANUAL REVIEW"),
    ("Approximately 25% travel", "MANUAL REVIEW"),
    ("10% or more travel", "MANUAL REVIEW"),
    ("10% travel or 20% travel", "MANUAL REVIEW"),

    # Invalid percentages.

    ("110% travel", "MANUAL REVIEW"),
    ("-10% travel", "MANUAL REVIEW"),
    ("25-10% travel", "MANUAL REVIEW"),
    ("10-110% travel", "MANUAL REVIEW"),
    ("2,5% travel", "MANUAL REVIEW"),
    ("10.5.5% travel", "MANUAL REVIEW"),
    ("Travel 20", "MANUAL REVIEW"),
    ("Travel %", "MANUAL REVIEW"),

    # Restricted or compound requirements.

    ("Do you agree to a 10% travel contract?",
     "MANUAL REVIEW"),

    ("Travel 10% and relocate",
     "MANUAL REVIEW"),

    ("Travel 10% and work weekends",
     "MANUAL REVIEW"),

    ("Travel 10% and maintain a valid passport",
     "MANUAL REVIEW"),

    ("Travel 10% using your personal vehicle",
     "MANUAL REVIEW"),

    ("Travel 10% unless otherwise specified",
     "MANUAL REVIEW"),

    ("No travel is not guaranteed",
     "MANUAL REVIEW"),

    ("Travel 10% depending on business needs",
     "MANUAL REVIEW"),

    # Unrelated or missing requirements.

    ("Annual salary is $75,000", "MANUAL REVIEW"),
    ("Do you have Power BI experience?", "MANUAL REVIEW"),
    ("", "MANUAL REVIEW"),

    # Required-field markers.

    ("10% domestic travel? *", "ACCEPT"),
    ("50% travel?*", "REJECT")
]


PREFERENCE_TESTS = [
    (
        "10% domestic travel",
        {"accept_domestic": False},
        "REJECT"
    ),
    (
        "10% international travel",
        {"accept_international": True},
        "ACCEPT"
    ),
    (
        "10% overnight travel",
        {"accept_overnight": False},
        "REJECT"
    ),
    (
        "Occasional travel",
        {"accept_occasional": False},
        "REJECT"
    ),
    (
        "Travel required",
        {"accept_unspecified": False},
        "REJECT"
    ),
    (
        "30% travel",
        {"maximum_travel_percentage": 50},
        "ACCEPT"
    ),
    (
        "10% travel",
        {"maximum_travel_percentage": 5},
        "REJECT"
    ),
    (
        "Occasional travel",
        {"maximum_travel_percentage": 0},
        "REJECT"
    ),
    (
        "10% travel",
        {"maximum_travel_percentage": -1},
        "MANUAL REVIEW"
    ),
    (
        "10% travel",
        {"maximum_travel_percentage": 101},
        "MANUAL REVIEW"
    ),
    (
        "10% travel",
        {"accept_domestic": "yes"},
        "MANUAL REVIEW"
    )
]


def main():

    passed = 0
    failed = 0

    cases = [
        (question, profile, expected)
        for question, expected in TEST_CASES
    ]

    for question, changes, expected in PREFERENCE_TESTS:

        modified_profile = deepcopy(profile)

        modified_profile["travel_preferences"].update(
            changes
        )

        cases.append(
            (question, modified_profile, expected)
        )

    cases.append(
        ("10% travel", {}, "MANUAL REVIEW")
    )

    print("=" * 65)
    print("TRAVEL HANDLER TEST")
    print("=" * 65)

    for index, (question, test_profile, expected) in enumerate(
        cases, start=1
    ):

        try:

            result = evaluate_travel(
                question,
                test_profile
            )

            actual = result["decision"]

            expected_answer = {
                "ACCEPT": "Yes",
                "REJECT": "No",
                "MANUAL REVIEW": None
            }[expected]

            success = (
                actual == expected
                and result["answer"] == expected_answer
                and result["requires_manual_review"]
                == (expected == "MANUAL REVIEW")
            )

            if success:
                passed += 1
                status = "PASS"
            else:
                failed += 1
                status = "FAIL"

            print(f"\nTest {index}: {status}")
            print(f"Question: {question}")
            print(f"Expected: {expected}")
            print(f"Actual: {actual}")

            print(
                "Minimum travel:",
                result["minimum_travel_percentage"]
            )

            print(
                "Maximum travel:",
                result["maximum_travel_percentage"]
            )

            print(f"Travel types: {result['travel_types']}")
            print(f"Frequency: {result['frequency']}")
            print(f"Answer: {result['answer']}")
            print(f"Reason: {result['reason']}")

        except Exception as error:

            failed += 1

            print(f"\nTest {index}: ERROR")
            print(f"Question: {question}")
            print(f"Error: {error}")

    print("\n" + "=" * 65)
    print("TRAVEL HANDLER TEST SUMMARY")
    print("=" * 65)
    print(f"Tests performed: {len(cases)}")
    print(f"Tests passed:    {passed}")
    print(f"Tests failed:    {failed}")
    print("=" * 65)

    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
