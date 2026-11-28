
import json
from pathlib import Path

from playwright.sync_api import sync_playwright
from screening_handler import detect_screening_questions


BASE_DIR = Path(__file__).resolve().parent


def load_profile():

    profile_path = (
        BASE_DIR
        / "config"
        / "applicant_profile.json"
    )

    with open(profile_path, "r", encoding="utf-8") as file:
        return json.load(file)


def verify_results(page, profile):

    answers = profile["screening_answers"]

    checks = [
        (
            "Work authorization",
            page.locator(
                'input[name="authorization"][value="yes"]'
            ).is_checked()
        ),
        (
            "Visa sponsorship",
            page.locator("#sponsorship").input_value() == "no"
        ),
        (
            "Relocation",
            page.locator(
                'input[name="relocation"][value="yes"]'
            ).is_checked()
        ),
        (
            "Travel",
            page.locator("#travel").input_value() == "yes"
        ),
        (
            "Work arrangement",
            page.locator("#arrangement").input_value() == "remote"
        ),
        (
            "Employment type",
            page.locator("#employment").input_value() == "fulltime"
        ),
        (
            "Desired salary",
            page.locator("#salary").input_value()
            == str(answers["desired_salary"])
        ),
        (
            "BI experience",
            page.locator("#experience").input_value()
            == str(answers["bi_years_of_experience"])
        ),
        (
            "Availability",
            page.locator("#availability").input_value() == "now"
        ),
        (
            "Time zone",
            page.locator("#timezone").input_value() == "eastern"
        ),
        (
            "Age checkbox",
            page.locator("#age").is_checked()
        ),
        (
            "Legal certification left unchecked",
            not page.locator("#legal").is_checked()
        )
    ]

    passed = 0
    failed = 0

    print("\n" + "=" * 60)
    print("AUTOMATED VERIFICATION RESULTS")
    print("=" * 60)

    for name, successful in checks:

        if successful:
            print(f"PASS: {name}")
            passed += 1

        else:
            print(f"FAIL: {name}")
            failed += 1

    print("\n" + "=" * 60)
    print("FINAL TEST SUMMARY")
    print("=" * 60)

    print(f"Tests performed: {len(checks)}")
    print(f"Tests passed:    {passed}")
    print(f"Tests failed:    {failed}")

    print("=" * 60)


def main():

    profile = load_profile()

    test_file = BASE_DIR / "test_screening.html"

    if not test_file.exists():
        print("ERROR: test_screening.html was not found.")
        return

    test_url = test_file.as_uri()

    with sync_playwright() as playwright:

        browser = playwright.chromium.launch(
            headless=False,
            slow_mo=200
        )

        try:

            page = browser.new_page()

            page.goto(test_url)

            page.wait_for_load_state("domcontentloaded")

            print("\nStarting automated screening test...")

            detect_screening_questions(
                page,
                profile,
                auto_fill=True
            )

            verify_results(page, profile)

            input("\nPress Enter to close the browser...")

        finally:

            browser.close()


if __name__ == "__main__":
    main()
