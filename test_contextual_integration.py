import json
from pathlib import Path

from screening_handler import resolve_screening_answer


BASE_DIR = Path(__file__).resolve().parent

with open(
    BASE_DIR / "config" / "applicant_profile.json",
    encoding="utf-8"
) as file:
    profile = json.load(file)


TEST_CASES = [

    # Knowledge-based answers

    (
        "Please answer the following question: "
        "Do you have experience with Power BI?",
        "Yes",
        "applicant_knowledge"
    ),
    (
        "As part of our application process, "
        "have you worked with SQL?",
        "Yes",
        "applicant_knowledge"
    ),
    (
        "For recruitment purposes, "
        "what is your highest degree?",
        "Bachelor's Degree",
        "applicant_knowledge"
    ),
    (
        "To help us understand your background, "
        "what is your field of study?",
        "Computer Information Systems",
        "applicant_knowledge"
    ),
    (
        "Please answer the following question: "
        "How many years of technical support experience do you have?",
        4,
        "applicant_knowledge"
    ),
    (
        "Please answer the following question: "
        "Do you have at least 3 years of technical support experience?",
        "Yes",
        "applicant_knowledge"
    ),
    (
        "Please answer the following question: "
        "Do you have at least 10 years of technical support experience?",
        "No",
        "applicant_knowledge"
    ),
    (
        "Please answer the following question: "
        "Do you have a PL-300 certification?",
        "Yes",
        "applicant_knowledge"
    ),

    # Profile-based answers

    (
        "To coordinate with our distributed team, "
        "please indicate your time zone.",
        "Eastern Time",
        "applicant_profile"
    ),
    (
        "Our organization operates remotely. "
        "What is your preferred work arrangement?",
        "Remote",
        "applicant_profile"
    ),
    (
        "This position requires occasional travel. "
        "Are you willing to travel?",
        "Yes",
        "travel_preferences"
    ),
    (
        "For our application process, "
        "are you willing to relocate?",
        "Yes",
        "applicant_profile"
    ),
    (
        "For recruitment purposes, "
        "when are you available to start?",
        "Immediately",
        "applicant_profile"
    ),
    (
        "Please answer the following question: "
        "What is your desired annual salary?",
        65000,
        "applicant_profile"
    ),

    # Manual review questions

    (
        "Please answer the following question: "
        "How many years of Python experience do you have?",
        None,
        None
    ),
    (
        "Please answer the following question: "
        "Do you have experience with Power BI and SQL?",
        None,
        None
    ),
    (
        "Please answer the following question: "
        "Do you have an active PL-300 certification?",
        None,
        None
    ),
    (
        "This position requires 50% travel. "
        "Are you willing to travel?",
        "No",
        "travel_preferences"
    ),
    (
        "This position requires overnight travel. "
        "Are you willing to travel?",
        "Yes",
        "travel_preferences"
    ),
    (
        "For recruitment purposes, "
        "do you consent to our privacy policy?",
        None,
        None
    ),
    (
        "Please answer the following question: "
        "What is your sexual orientation?",
        None,
        None
    ),
    (
        "Please answer the following question: "
        "Do you have Kubernetes experience?",
        None,
        None
    ),
    (
        "Please answer the following question: "
        "Do you have professional Python experience?",
        None,
        None
    ),
    (
        "Please answer the following question: "
        "Why do you want to work here?",
        None,
        None
    ),

    # Existing functionality

    (
        "Do you have experience with Power BI?",
        "Yes",
        "applicant_knowledge"
    ),
    (
        "Are you willing to relocate?",
        "Yes",
        "applicant_profile"
    ),
    (
        "What is your desired annual salary?",
        65000,
        "applicant_profile"
    ),
    (
        "How many years of technical support experience do you have?",
        4,
        "applicant_knowledge"
    )
]


def normalize_answer(value):
    if value is None:
        return None

    return str(value).strip().casefold()


def main():

    passed = 0
    failed = 0

    print("=" * 65)
    print("CONTEXTUAL ANSWER INTEGRATION TEST")
    print("=" * 65)

    for index, test in enumerate(TEST_CASES, start=1):

        question, expected_answer, expected_source = test

        try:

            answer, source, reason = resolve_screening_answer(
                question,
                profile
            )

            answer_matches = (
                normalize_answer(answer)
                == normalize_answer(expected_answer)
            )

            source_matches = source == expected_source

            success = answer_matches and source_matches

            if success:
                passed += 1
                status = "PASS"
            else:
                failed += 1
                status = "FAIL"

            print(f"\nTest {index}: {status}")
            print(f"Question: {question}")
            print(f"Expected answer: {expected_answer}")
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
    print("CONTEXTUAL INTEGRATION TEST SUMMARY")
    print("=" * 65)
    print(f"Tests performed: {len(TEST_CASES)}")
    print(f"Tests passed:    {passed}")
    print(f"Tests failed:    {failed}")
    print("=" * 65)

    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
