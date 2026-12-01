from conditional_intent import detect_conditional_intent


TEST_CASES = [
    # Standalone questions
    ("Are you willing to relocate?", "STANDALONE", None),
    ("Are you authorized to work in the US?", "STANDALONE", None),
    ("Do you have Power BI experience?", "STANDALONE", None),
    ("What is your desired annual salary?", "STANDALONE", None),
    ("How many years of SQL experience do you have?", "STANDALONE", None),
    ("What is your highest level of education?", "STANDALONE", None),
    ("What is your time zone?", "STANDALONE", None),
    ("Which job board did you use?", "STANDALONE", None),
    ("Are you willing to travel?", "STANDALONE", None),
    ("Please provide your preferred work arrangement.", "STANDALONE", None),

    # Yes conditions
    ("If yes, please explain.", "CONDITIONAL", "Yes"),
    ("If Yes: provide details.", "CONDITIONAL", "Yes"),
    ("IF YES, PLEASE SPECIFY.", "CONDITIONAL", "Yes"),
    ("If you answered yes, provide details.", "CONDITIONAL", "Yes"),
    ("If you selected Yes, please explain.", "CONDITIONAL", "Yes"),
    ("If you chose yes, provide additional information.", "CONDITIONAL", "Yes"),
    ("If you responded with yes, explain.", "CONDITIONAL", "Yes"),
    ("If your answer is yes, provide details.", "CONDITIONAL", "Yes"),
    ("If your response was yes, explain.", "CONDITIONAL", "Yes"),
    ("If your selection is yes, specify.", "CONDITIONAL", "Yes"),
    ("If so, provide details.", "CONDITIONAL", "Yes"),
    ("If yes - please explain.", "CONDITIONAL", "Yes"),
    ("If yes — provide details.", "CONDITIONAL", "Yes"),
    ('If you answered "Yes", please explain.', "CONDITIONAL", "Yes"),
    ("If you answered “Yes”, provide details.", "CONDITIONAL", "Yes"),
    ("If yes, how many years of Power BI experience do you have?", "CONDITIONAL", "Yes"),

    # No conditions
    ("If no, please explain.", "CONDITIONAL", "No"),
    ("If you answered no, provide details.", "CONDITIONAL", "No"),
    ("If you selected No: explain.", "CONDITIONAL", "No"),
    ("If your answer was no, specify.", "CONDITIONAL", "No"),
    ("If not, please explain.", "CONDITIONAL", "No"),

    # Other conditions
    ("If other, please specify.", "CONDITIONAL", "Other"),
    ("If you selected Other, please explain.", "CONDITIONAL", "Other"),
    ("If your answer is Other, provide details.", "CONDITIONAL", "Other"),

    # Ambiguous questions
    ("If applicable, please specify.", "AMBIGUOUS", None),
    ("If necessary, provide details.", "AMBIGUOUS", None),
    ("Please explain your previous answer.", "AMBIGUOUS", None),
    ("Please elaborate on your previous response.", "AMBIGUOUS", None),
    ("Provide details about your selection above.", "AMBIGUOUS", None),
    ("Explain your answer above.", "AMBIGUOUS", None),
    ("Depending on your response, provide details.", "AMBIGUOUS", None),
    ("Unless otherwise specified, provide details.", "AMBIGUOUS", None),
    ("When applicable, provide additional information.", "AMBIGUOUS", None),
    ("Where applicable, list your experience.", "AMBIGUOUS", None),
    ("Provided that you qualify, explain.", "AMBIGUOUS", None),
    ("Assuming that you qualify, explain.", "AMBIGUOUS", None),
    ("If you have experience, describe it.", "AMBIGUOUS", None),
    ("If yes or no, explain.", "AMBIGUOUS", None),
    ("If yes and you are available, explain.", "AMBIGUOUS", None),
    ("If yes, explain if applicable.", "AMBIGUOUS", None),
    ("If no, explain unless otherwise stated.", "AMBIGUOUS", None),
    ("If yes", "AMBIGUOUS", None),
    ("If yes,", "AMBIGUOUS", None),
    ("If yes, *", "AMBIGUOUS", None),
    ("If yes please explain.", "AMBIGUOUS", None),
    ("Please specify if you selected Other.", "AMBIGUOUS", None),

    # Restricted questions
    ("If yes, provide your consent.", "RESTRICTED", None),
    ("If no, acknowledge the privacy policy.", "RESTRICTED", None),
    ("If applicable, disclose your disability.", "RESTRICTED", None),
    ("If yes, describe your criminal history.", "RESTRICTED", None),
    ("If yes, provide your signature.", "RESTRICTED", None),
    ("If yes, certify that the information is accurate.", "RESTRICTED", None),
    ("Do you agree to the terms and conditions?", "RESTRICTED", None),
    ("If applicable, indicate your veteran status.", "RESTRICTED", None),

    # Invalid inputs
    ("", "INVALID", None),
    ("   ", "INVALID", None),
    (None, "INVALID", None),
    (123, "INVALID", None)
]


def main():

    passed = 0
    failed = 0

    print("=" * 60)
    print("CONDITIONAL INTENT TESTS")
    print("=" * 60)

    for number, case in enumerate(TEST_CASES, 1):

        question, expected_class, expected_answer = case

        result = detect_conditional_intent(question)

        expected_review = expected_class in (
            "AMBIGUOUS",
            "RESTRICTED",
            "INVALID"
        )

        expected_verification = (
            expected_class == "CONDITIONAL"
        )

        expected_conditional = expected_class in (
            "CONDITIONAL",
            "AMBIGUOUS"
        )

        successful = all([
            result["classification"] == expected_class,
            result["expected_parent_answer"] == expected_answer,
            result["requires_manual_review"] == expected_review,
            result["requires_parent_verification"] == expected_verification,
            result["is_conditional"] == expected_conditional,
            result["automatic_fill_allowed"] is False,
            result["question"] == question,
            bool(result["reason"]),
            bool(result["followup_question"]) == expected_verification
        ])

        if successful:
            passed += 1
            print(f"[PASS] {number}: {question}")

        else:
            failed += 1
            print(f"[FAIL] {number}: {question}")
            print(f"  Expected: {expected_class}, {expected_answer}")
            print(f"  Actual: {result}")

    print("\n" + "=" * 60)
    print(f"Tests performed: {passed + failed}")
    print(f"Tests passed:    {passed}")
    print(f"Tests failed:    {failed}")
    print("=" * 60)

    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
