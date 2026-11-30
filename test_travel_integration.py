from copy import deepcopy

from screening_handler import resolve_screening_answer
from test_travel_intent import TEST_CASES, profile


def build_test_cases():

    cases = []

    # Reuse all travel intent test cases.
    # Unrelated questions retain their existing answers.
    for question, expected in TEST_CASES:

        if question == "Do you have Power BI experience?":

            expected = "Yes"
            source = "applicant_knowledge"

        else:

            source = (
                "travel_preferences"
                if expected is not None
                else None
            )

        cases.append(
            (question, profile, expected, source)
        )

    # Test legacy profile answer conflicts.
    legacy_profile = deepcopy(profile)

    legacy_profile.setdefault(
        "screening_answers", {}
    )["willing_to_travel"] = "Yes"

    legacy_cases = [

        (
            "Are you willing to travel 50%?",
            "No",
            "travel_preferences"
        ),
        (
            "Are you willing to travel internationally?",
            "No",
            "travel_preferences"
        ),
        (
            "Are you willing to travel and relocate?",
            None,
            None
        ),
        (
            "Are you willing to travel every week?",
            None,
            None
        ),
        (
            "This position requires 75% travel. "
            "Are you willing to travel?",
            "No",
            "travel_preferences"
        )
    ]

    for question, expected, source in legacy_cases:

        cases.append(
            (
                question,
                legacy_profile,
                expected,
                source
            )
        )

    # Test custom answers attempting to bypass
    # the configured travel restrictions.
    custom_profile = deepcopy(profile)

    custom_answers = custom_profile.setdefault(
        "screening_answers", {}
    ).setdefault(
        "custom_answers", {}
    )

    custom_answers[
        "Are you willing to travel internationally?"
    ] = "Yes"

    custom_answers[
        "Are you willing to travel 100%?"
    ] = "Yes"

    custom_answers[
        "Are you willing to travel and relocate?"
    ] = "Yes"

    cases.extend([

        (
            "Are you willing to travel internationally?",
            custom_profile,
            "No",
            "travel_preferences"
        ),
        (
            "Are you willing to travel 100%?",
            custom_profile,
            "No",
            "travel_preferences"
        ),
        (
            "Are you willing to travel and relocate?",
            custom_profile,
            None,
            None
        )
    ])

    # Missing travel preferences must not
    # cause fallback to the original profile.
    missing_profile = deepcopy(profile)

    missing_profile.pop(
        "travel_preferences",
        None
    )

    cases.append(
        (
            "Are you willing to travel?",
            missing_profile,
            None,
            None
        )
    )

    # Changed travel preferences.
    modified_profile = deepcopy(profile)

    modified_profile["travel_preferences"][
        "maximum_travel_percentage"
    ] = 10

    cases.extend([

        (
            "Are you willing to travel 10%?",
            modified_profile,
            "Yes",
            "travel_preferences"
        ),
        (
            "Are you willing to travel 15%?",
            modified_profile,
            "No",
            "travel_preferences"
        )
    ])

    # Verify unrelated functionality is preserved.
    cases.extend([

        (
            "Are you willing to relocate?",
            profile,
            "Yes",
            "applicant_profile"
        ),
        (
            "What is your desired annual salary?",
            profile,
            65000,
            "applicant_profile"
        ),
        (
            "Do you have experience with Power BI?",
            profile,
            "Yes",
            "applicant_knowledge"
        ),
        (
            "What is your highest degree?",
            profile,
            "Bachelor's Degree",
            "applicant_knowledge"
        ),
        (
            "What is your time zone?",
            profile,
            "Eastern Time",
            "applicant_profile"
        ),
        (
            "The annual salary is $75,000. "
            "Are you comfortable with this salary?",
            profile,
            "Yes",
            "compensation_preferences"
        )
    ])

    return cases


def normalize_answer(value):

    if value is None:
        return None

    return str(value).strip().casefold()


def main():

    cases = build_test_cases()

    passed = 0
    failed = 0

    print("=" * 65)
    print("TRAVEL SCREENING INTEGRATION TEST")
    print("=" * 65)

    for index, case in enumerate(cases, start=1):

        question, test_profile, expected, expected_source = case

        try:

            answer, source, reason = resolve_screening_answer(
                question,
                test_profile
            )

            success = (
                normalize_answer(answer)
                == normalize_answer(expected)
                and source == expected_source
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
            print(f"Actual answer: {answer}")
            print(f"Expected source: {expected_source}")
            print(f"Actual source: {source}")
            print(f"Reason: {reason}")

        except Exception as error:

            failed += 1

            print(f"\nTest {index}: ERROR")
            print(f"Question: {question}")
            print(f"Error: {error}")

    print("\n" + "=" * 65)
    print("TRAVEL INTEGRATION TEST SUMMARY")
    print("=" * 65)
    print(f"Tests performed: {len(cases)}")
    print(f"Tests passed:    {passed}")
    print(f"Tests failed:    {failed}")
    print("=" * 65)

    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
