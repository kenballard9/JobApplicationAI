from screening_handler import resolve_screening_answer

from test_compensation_intent import (
    TEST_CASES,
    profile
)


def main():

    passed = 0
    failed = 0

    print("=" * 65)
    print("COMPENSATION SCREENING INTEGRATION TEST")
    print("=" * 65)

    for index, (question, expected) in enumerate(
        TEST_CASES, start=1
    ):

        try:

            answer, source, reason = resolve_screening_answer(
                question,
                profile
            )

            expected_source = (
                "compensation_preferences"
                if expected is not None
                else None
            )

            success = (
                answer == expected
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
    print("COMPENSATION INTEGRATION TEST SUMMARY")
    print("=" * 65)
    print(f"Tests performed: {len(TEST_CASES)}")
    print(f"Tests passed:    {passed}")
    print(f"Tests failed:    {failed}")
    print("=" * 65)

    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
