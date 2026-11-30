from copy import deepcopy

from screening_handler import (
    resolve_screening_answer,
    resolve_option_match,
    get_screening_answer
)

from test_source_intent import (
    TEST_CASES,
    linkedin,
    indeed,
    company,
    referral,
    google,
    unknown,
    redirected
)


PROFILE = {
    "screening_answers": {}
}

QUESTION = "How did you hear about this position?"
BOARD_QUESTION = "Which job board did you use?"


OPTION_CASES = [

    # Exact matches.

    (QUESTION, linkedin,
     ["LinkedIn", "Indeed", "Other"],
     "LinkedIn", "exact"),

    (QUESTION, indeed,
     ["Indeed", "LinkedIn"],
     "Indeed", "exact"),

    # Alias matches.

    (QUESTION, linkedin,
     ["LinkedIn Jobs", "Indeed"],
     "LinkedIn Jobs", "alias"),

    (QUESTION, indeed,
     ["Indeed.com"],
     "Indeed.com", "alias"),

    (QUESTION, company,
     ["Company Careers Page"],
     "Company Careers Page", "alias"),

    (QUESTION, referral,
     ["Referred by an Employee"],
     "Referred by an Employee", "alias"),

    (QUESTION, google,
     ["Google Search"],
     "Google Search", "alias"),

    # Category matches.

    (QUESTION, linkedin,
     ["Job Board", "Other"],
     "Job Board", "category"),

    (QUESTION, indeed,
     ["Online Job Board"],
     "Online Job Board", "category"),

    (QUESTION, google,
     ["Search Engine"],
     "Search Engine", "category"),

    # Specific job board questions.

    (BOARD_QUESTION, linkedin,
     ["LinkedIn", "Job Board"],
     "LinkedIn", "exact"),

    (BOARD_QUESTION, linkedin,
     ["LinkedIn Jobs", "Job Board"],
     "LinkedIn Jobs", "alias"),

    (BOARD_QUESTION, linkedin,
     ["Job Board"],
     None, None),

    (BOARD_QUESTION, indeed,
     ["Online Job Board"],
     None, None),

    # Matching priority.

    (QUESTION, linkedin,
     ["Job Board", "LinkedIn Jobs", "LinkedIn"],
     "LinkedIn", "exact"),

    (QUESTION, linkedin,
     ["Job Board", "LinkedIn Jobs"],
     "LinkedIn Jobs", "alias"),

    # Ambiguous options.

    (QUESTION, linkedin,
     ["LinkedIn", "LinkedIn"],
     None, None),

    (QUESTION, linkedin,
     ["LinkedIn Jobs", "LinkedIn.com"],
     None, None),

    (QUESTION, linkedin,
     ["Job Board", "Online Job Board"],
     None, None),

    # Incompatible options.

    (QUESTION, linkedin,
     ["Employee Referral"],
     None, None),

    (QUESTION, linkedin,
     ["LinkedIn Recruiter contacted me"],
     None, None),

    (QUESTION, company,
     ["Job Board"],
     None, None),

    (QUESTION, linkedin,
     ["Other"],
     None, None),

    # Missing context.

    (QUESTION, unknown,
     ["LinkedIn", "Other"],
     None, None),

    (QUESTION, None,
     ["LinkedIn"],
     None, None),

    (QUESTION, {},
     ["LinkedIn"],
     None, None),

    # Redirect preservation.

    (QUESTION, redirected,
     ["LinkedIn", "Greenhouse"],
     "LinkedIn", "exact"),

    # Unsupported source questions.

    ("How did you hear about our company?",
     linkedin, ["LinkedIn"], None, None),

    ("Who referred you to this position?",
     referral, ["Employee Referral"], None, None),

    ("How did you hear about this position and why are you interested?",
     linkedin, ["LinkedIn"], None, None)
]


def main():

    passed = 0
    failed = 0

    def check(name, actual, expected):

        nonlocal passed, failed

        success = actual == expected

        if success:
            passed += 1
            status = "PASS"
        else:
            failed += 1
            status = "FAIL"

        print(f"\n{status}: {name}")
        print(f"Expected: {expected}")
        print(f"Actual:   {actual}")

    print("=" * 65)
    print("SOURCE SCREENING INTEGRATION TEST")
    print("=" * 65)

    # Verify all approved source answers through
    # the main screening answer engine.

    for question, context, expected in TEST_CASES:

        answer, source, reason = resolve_screening_answer(
            question,
            PROFILE,
            job_context=context
        )

        if expected is not None:

            check(
                f"Source retrieval: {question}",
                (answer, source),
                (expected, "job_context")
            )

        else:

            # Unrelated questions may still be
            # answered by existing screening modules.
            check(
                f"No incorrect source answer: {question}",
                source == "job_context",
                False
            )

    # Verify option matching.

    for case in OPTION_CASES:

        (
            question,
            context,
            options,
            expected_option,
            expected_type
        ) = case

        answer, source, reason = resolve_screening_answer(
            question,
            PROFILE,
            job_context=context
        )

        option, match_type, match_reason = resolve_option_match(
            question,
            answer,
            source,
            options
        )

        check(
            f"Option matching: {options}",
            (option, match_type),
            (expected_option, expected_type)
        )

    # Ensure actual discovery information overrides
    # stale custom profile answers.

    conflicting_profile = {
        "screening_answers": {
            "custom_answers": {
                QUESTION: "Indeed",
                BOARD_QUESTION: "Glassdoor",
                "Who referred you to this position?": "Unknown"
            }
        }
    }

    check(
        "Actual source overrides profile answer",
        get_screening_answer(
            QUESTION,
            conflicting_profile,
            job_context=linkedin
        ),
        "LinkedIn"
    )

    check(
        "Missing context does not use stale profile answer",
        get_screening_answer(
            QUESTION,
            conflicting_profile
        ),
        None
    )

    check(
        "Specific job board overrides profile answer",
        get_screening_answer(
            BOARD_QUESTION,
            conflicting_profile,
            job_context=linkedin
        ),
        "LinkedIn"
    )

    check(
        "Unsupported referral question remains unanswered",
        get_screening_answer(
            "Who referred you to this position?",
            conflicting_profile,
            job_context=referral
        ),
        None
    )

    # Verify independent job contexts.

    check(
        "First job uses LinkedIn",
        get_screening_answer(
            QUESTION, PROFILE, job_context=linkedin
        ),
        "LinkedIn"
    )

    check(
        "Second job uses Indeed",
        get_screening_answer(
            QUESTION, PROFILE, job_context=indeed
        ),
        "Indeed"
    )

    check(
        "Third job has no discovery source",
        get_screening_answer(
            QUESTION, PROFILE
        ),
        None
    )

    # Verify that source retrieval does not mutate context.

    original = deepcopy(linkedin)

    get_screening_answer(
        QUESTION,
        PROFILE,
        job_context=linkedin
    )

    check(
        "Original job context preserved",
        linkedin,
        original
    )

    # Verify backward compatibility.

    standard_profile = {
        "screening_answers": {
            "desired_salary": 65000,
            "willing_to_relocate": "Yes",
            "time_zone": "Eastern Time"
        }
    }

    check(
        "Existing salary retrieval",
        get_screening_answer(
            "What is your desired annual salary?",
            standard_profile
        ),
        65000
    )

    check(
        "Existing relocation retrieval",
        get_screening_answer(
            "Are you willing to relocate?",
            standard_profile
        ),
        "Yes"
    )

    check(
        "Existing time zone retrieval",
        get_screening_answer(
            "What is your time zone?",
            standard_profile
        ),
        "Eastern Time"
    )

    check(
        "Existing option matching",
        resolve_option_match(
            "Are you willing to relocate?",
            "Yes",
            "applicant_profile",
            ["Yes", "No"]
        )[:2],
        ("Yes", "standard")
    )

    print("\n" + "=" * 65)
    print("SOURCE INTEGRATION TEST SUMMARY")
    print("=" * 65)
    print(f"Tests performed: {passed + failed}")
    print(f"Tests passed:    {passed}")
    print(f"Tests failed:    {failed}")
    print("=" * 65)

    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
