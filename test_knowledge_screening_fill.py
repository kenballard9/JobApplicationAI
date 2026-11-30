import json

from pathlib import Path

from playwright.sync_api import sync_playwright

from screening_handler import detect_screening_questions


BASE_DIR = Path(__file__).resolve().parent

PROFILE_PATH = (
    BASE_DIR / "config" / "applicant_profile.json"
)

HTML_PATH = (
    BASE_DIR / "test_knowledge_application.html"
)


with open(PROFILE_PATH, "r", encoding="utf-8") as file:

    profile = json.load(file)


tests = [

    ("Profile - Relocation", "#q1", "Yes"),

    ("Profile - Salary", "#q2", "65000"),

    ("Knowledge - Power BI", "#q3", "Yes"),

    ("Knowledge - SQL radio", "#q4_yes", True),

    ("Knowledge - Help desk years", "#q5", "4"),

    ("Knowledge - Minimum experience met", "#q6", "Yes"),

    ("Knowledge - Minimum experience not met", "#q7", "No"),

    ("Knowledge - Degree", "#q8", "Bachelor's Degree"),

    ("Knowledge - Field of study", "#q9", "Computer Information Systems"),

    ("Unknown experience duration", "#q10", ""),

    ("Multiple technologies", "#q11", ""),

    ("Unconfirmed certification validity", "#q12", ""),

    ("Restricted legal consent", "#q13", False),

    ("Unknown technology", "#q14", ""),

    ("Incompatible dropdown options", "#q15", ""),

    ("Knowledge - Python", "#q16", "Yes")

]


passed = 0
failed = 0


with sync_playwright() as playwright:

    browser = playwright.chromium.launch(
        headless=True
    )

    try:

        page = browser.new_page()

        page.goto(HTML_PATH.as_uri())

        results = detect_screening_questions(
            page,
            profile,
            auto_fill=True
        )

        print("\n" + "=" * 60)
        print("KNOWLEDGE-BASED FORM FILL VERIFICATION")
        print("=" * 60)

        for name, selector, expected in tests:

            try:

                control = page.locator(selector)

                if isinstance(expected, bool):

                    actual = control.is_checked()

                else:

                    actual = control.input_value()

                success = actual == expected

                if success:

                    passed += 1

                    print(f"\nPASS: {name}")

                else:

                    failed += 1

                    print(f"\nFAIL: {name}")

                print(f"Expected: {expected!r}")
                print(f"Actual:   {actual!r}")

            except Exception as error:

                failed += 1

                print(f"\nFAIL: {name}")
                print(f"Error: {error}")


        # Verify answer source tracking.

        source_tests = [

            (
                "Profile source tracking",
                "Are you willing to relocate?",
                "applicant_profile"
            ),

            (
                "Knowledge source tracking",
                "Do you have experience with Power BI?",
                "applicant_knowledge"
            ),

            (
                "Manual review source tracking",
                "Do you have Kubernetes experience?",
                None
            )

        ]


        for name, question, expected in source_tests:

            matching_results = [

                result for result in results

                if result["question"] == question

            ]

            actual = (
                matching_results[0].get("answer_source")
                if len(matching_results) == 1
                else "RESULT NOT FOUND"
            )

            if actual == expected:

                passed += 1

                print(f"\nPASS: {name}")

            else:

                failed += 1

                print(f"\nFAIL: {name}")

            print(f"Expected: {expected!r}")
            print(f"Actual:   {actual!r}")


    finally:

        browser.close()


print("\n" + "=" * 60)
print("FINAL TEST SUMMARY")
print("=" * 60)

print(f"Tests performed: {len(tests) + len(source_tests)}")
print(f"Tests passed:    {passed}")
print(f"Tests failed:    {failed}")

print("=" * 60)


if failed:

    raise SystemExit(1)
