from contextual_matcher import match_contextual_question


TEST_CASES = [

    # Supported contextual questions

    (
        "Please answer the following question: "
        "Do you have experience with Power BI?",
        True
    ),
    (
        "As part of our application process, "
        "have you worked with SQL?",
        True
    ),
    (
        "For recruitment purposes, "
        "what is your highest degree?",
        True
    ),
    (
        "Please provide the following information: "
        "How many years of Python experience do you have?",
        True
    ),
    (
        "To help us evaluate your qualifications, "
        "do you have at least 3 years of technical support experience?",
        True
    ),
    (
        "To help us understand your background, "
        "what is your field of study?",
        True
    ),
    (
        "To coordinate with our distributed team, "
        "please indicate your time zone.",
        True
    ),
    (
        "Our organization operates remotely. "
        "What is your preferred work arrangement?",
        True
    ),
    (
        "This position requires occasional travel. "
        "Are you willing to travel?",
        True
    ),
    (
        "For our application process, "
        "are you willing to relocate?",
        True
    ),
    (
        "For recruitment purposes, "
        "when are you available to start?",
        True
    ),
    (
        "Please answer the following question: "
        "What is your desired annual salary?",
        True
    ),
    (
        "Please answer the following question: "
        "Do you have a PL-300 certification?",
        True
    ),
    (
        "Please answer the following question: "
        "Do you have 3+ years of technical support experience?",
        True
    ),

    # Questions requiring manual review

    (
        "Please answer the following question: "
        "Do you have experience with Power BI and SQL?",
        False
    ),
    (
        "Please answer the following question: "
        "Do you have an active PL-300 certification?",
        False
    ),
    (
        "For recruitment purposes, "
        "do you consent to our privacy policy?",
        False
    ),
    (
        "Please answer the following question: "
        "What is your gender?",
        False
    ),
    (
        "Please answer the following question: "
        "What is your sexual orientation?",
        False
    ),
    (
        "Please answer the following question: "
        "Are you subject to a non-compete agreement?",
        False
    ),
    (
        "This role requires 50% travel. "
        "Are you willing to travel?",
        False
    ),
    (
        "This position requires overnight travel. "
        "Are you willing to travel?",
        False
    ),
    (
        "This position requires occasional travel. "
        "What is your highest degree?",
        False
    ),
    (
        "Please answer the following question: "
        "Do you have professional Python experience?",
        False
    ),
    (
        "Please answer the following question: "
        "Are you proficient in Power BI?",
        False
    ),
    (
        "Please answer the following question: "
        "If yes, how many years of experience do you have?",
        False
    ),
    (
        "This role requires Power BI experience. "
        "Have you worked with Power BI?",
        False
    ),
    (
        "Do you have experience with Power BI?",
        False
    ),
    (
        "Please answer the following question: "
        "Why do you want to work here?",
        False
    ),
    (
        "",
        False
    )
]


def main():

    passed = 0
    failed = 0

    print("=" * 60)
    print("CONTEXTUAL QUESTION MATCHER TEST")
    print("=" * 60)

    for index, (question, expected) in enumerate(
        TEST_CASES, start=1
    ):

        result = match_contextual_question(question)
        actual = result["contextual_match"]

        if actual == expected:
            passed += 1
            status = "PASS"
        else:
            failed += 1
            status = "FAIL"

        print(f"\nTest {index}: {status}")
        print(f"Question: {question}")
        print(f"Expected: {expected}")
        print(f"Actual: {actual}")
        print(f"Matched: {result['matched_question']}")
        print(f"Reason: {result['reason']}")

    print("\n" + "=" * 60)
    print("CONTEXTUAL MATCHER TEST SUMMARY")
    print("=" * 60)
    print(f"Tests performed: {len(TEST_CASES)}")
    print(f"Tests passed:    {passed}")
    print(f"Tests failed:    {failed}")
    print("=" * 60)

    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
