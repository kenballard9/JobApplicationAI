from job_context import (
    create_job_context,
    update_application_url
)

from source_intent import resolve_source_question


linkedin = create_job_context(
    discovery_url="https://linkedin.com/jobs/123",
    application_url="https://jobs.lever.co/company/123"
)

indeed = create_job_context(
    discovery_url="https://indeed.com/viewjob?jk=123"
)

dice = create_job_context(
    discovery_url="https://dice.com/job-detail/123"
)

referral = create_job_context(
    discovery_source="Employee Referral"
)

company = create_job_context(
    discovery_source="Company Website"
)

google = create_job_context(
    discovery_url="https://google.com/search?q=jobs"
)

unknown = create_job_context(
    application_url="https://jobs.lever.co/company/123"
)

redirected = update_application_url(
    linkedin,
    "https://job-boards.greenhouse.io/company/jobs/123"
)


TEST_CASES = [

    # Approved discovery questions.

    ("How did you hear about this position?",
     linkedin, "LinkedIn"),

    ("How did you hear about this job?",
     linkedin, "LinkedIn"),

    ("How did you hear about this opportunity?",
     linkedin, "LinkedIn"),

    ("How did you hear about this role?",
     linkedin, "LinkedIn"),

    ("How did you hear about this opening?",
     linkedin, "LinkedIn"),

    ("Where did you find this job?",
     linkedin, "LinkedIn"),

    ("Where did you find this position?",
     linkedin, "LinkedIn"),

    ("Where did you find this job posting?",
     linkedin, "LinkedIn"),

    ("Where did you find this opportunity?",
     linkedin, "LinkedIn"),

    ("Where did you see this job posting?",
     linkedin, "LinkedIn"),

    ("Where did you discover this job?",
     linkedin, "LinkedIn"),

    ("How did you learn about this position?",
     linkedin, "LinkedIn"),

    ("How did you learn about this opportunity?",
     linkedin, "LinkedIn"),

    ("How did you learn about this job?",
     linkedin, "LinkedIn"),

    ("How did you learn about this role?",
     linkedin, "LinkedIn"),

    ("How did you find this position?",
     linkedin, "LinkedIn"),

    ("How did you find this job?",
     linkedin, "LinkedIn"),

    ("How did you find this opportunity?",
     linkedin, "LinkedIn"),

    ("What is your application source?",
     linkedin, "LinkedIn"),

    ("Please specify your application source.",
     linkedin, "LinkedIn"),

    ("Please select your application source.",
     linkedin, "LinkedIn"),

    ("Application Source",
     linkedin, "LinkedIn"),

    ("Job Discovery Source",
     linkedin, "LinkedIn"),

    ("Job Posting Source",
     linkedin, "LinkedIn"),

    ("Source of Application",
     linkedin, "LinkedIn"),

    ("How did you find this job posting?",
     linkedin, "LinkedIn"),

    # Job board questions.

    ("Which job board did you use?",
     linkedin, "LinkedIn"),

    ("Which job board did you find this job on?",
     indeed, "Indeed"),

    ("Which job board did you find this position on?",
     dice, "Dice"),

    ("Which job board referred you to this opportunity?",
     linkedin, "LinkedIn"),

    ("Which job board did you use to find this position?",
     indeed, "Indeed"),

    ("What job board did you use?",
     dice, "Dice"),

    ("Which job board?",
     linkedin, "LinkedIn"),

    # Different discovery sources.

    ("How did you hear about this position?",
     indeed, "Indeed"),

    ("How did you hear about this position?",
     dice, "Dice"),

    ("How did you hear about this position?",
     referral, "Employee Referral"),

    ("How did you hear about this position?",
     company, "Company Website"),

    ("How did you hear about this position?",
     google, "Google"),

    # Redirect preservation.

    ("How did you hear about this position?",
     redirected, "LinkedIn"),

    # Normalization.

    ("HOW DID YOU HEAR ABOUT THIS POSITION?",
     linkedin, "LinkedIn"),

    ("How did you hear about this position? *",
     linkedin, "LinkedIn"),

    ("How did you hear about this position?*",
     linkedin, "LinkedIn"),

    ("  How did you hear about this position?  ",
     linkedin, "LinkedIn"),

    ("How did you hear about this position?\n*",
     linkedin, "LinkedIn"),

    ("Please tell us how did you hear about this position?",
     linkedin, "LinkedIn"),

    ("Please indicate your application source",
     linkedin, None),

    ("Application Source:",
     linkedin, "LinkedIn"),

    # Missing discovery context.

    ("How did you hear about this position?",
     unknown, None),

    ("How did you hear about this position?",
     None, None),

    ("How did you hear about this position?",
     {}, None),

    ("How did you hear about this position?",
     {"discovery_source": "LinkedIn"}, None),

    ("How did you hear about this position?",
     {"discovery_source": " ",
      "discovery_source_method": "explicit"}, None),

    # Non-specific source values.

    ("How did you hear about this position?",
     create_job_context(discovery_source="Unknown"), None),

    ("How did you hear about this position?",
     create_job_context(discovery_source="Other"), None),

    ("How did you hear about this position?",
     create_job_context(discovery_source="N/A"), None),

    # Sources that are not job boards.

    ("Which job board did you use?",
     referral, None),

    ("Which job board did you use?",
     company, None),

    ("Which job board did you use?",
     google, None),

    # Unsupported company discovery questions.

    ("How did you hear about our company?",
     linkedin, None),

    ("How did you hear about us?",
     linkedin, None),

    ("Where did you first learn about our organization?",
     linkedin, None),

    # Referral details.

    ("Who referred you to this position?",
     referral, None),

    ("What is the name of your referrer?",
     referral, None),

    ("Were you referred by an employee?",
     referral, None),

    # Conditional or compound questions.

    ("If referred, please provide the employee name.",
     referral, None),

    ("If other, please specify.",
     linkedin, None),

    ("How did you hear about this position and why are you interested?",
     linkedin, None),

    ("How did you hear about this position? Who referred you?",
     linkedin, None),

    # Unrelated questions.

    ("What is your LinkedIn profile URL?",
     linkedin, None),

    ("Do you have experience with LinkedIn?",
     linkedin, None),

    ("What is your source of income?",
     linkedin, None),

    ("What is your preferred source of communication?",
     linkedin, None),

    ("Are you willing to travel?",
     linkedin, None),

    ("Do you have experience with Power BI?",
     linkedin, None),

    ("What is your desired annual salary?",
     linkedin, None),

    ("Source",
     linkedin, None),

    ("",
     linkedin, None),

    (None,
     linkedin, None)
]


def main():

    passed = 0
    failed = 0

    print("=" * 65)
    print("SOURCE INTENT DETECTION TEST")
    print("=" * 65)

    for index, case in enumerate(
        TEST_CASES, start=1
    ):

        question, context, expected = case

        try:

            result = resolve_source_question(
                question,
                context
            )

            actual = result["answer"]

            expected_source = (
                "job_context"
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
            print(f"Expected: {expected}")
            print(f"Actual: {actual}")
            print(f"Source: {result['source']}")
            print(f"Intent: {result['intent']}")
            print(f"Reason: {result['reason']}")

        except Exception as error:

            failed += 1

            print(f"\nTest {index}: ERROR")
            print(f"Question: {question}")
            print(f"Error: {error}")

    print("\n" + "=" * 65)
    print("SOURCE INTENT TEST SUMMARY")
    print("=" * 65)
    print(f"Tests performed: {len(TEST_CASES)}")
    print(f"Tests passed:    {passed}")
    print(f"Tests failed:    {failed}")
    print("=" * 65)

    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
