from playwright.sync_api import sync_playwright

from screening_executor import execute_screening
from targeted_screening import process_targeted_field
from radio_group_handler import capture_logical_form_state
from session_identity import SessionIdentityGuard


PROFILE = {
    "first_name": "Test",
    "last_name": "Applicant",
    "email": "test@example.com",
    "country": "United States",
    "screening_answers": {
        "desired_salary": 65000,
        "willing_to_relocate": "Yes",
        "requires_sponsorship": False,
        "time_zone": "Eastern Time",
        "custom_answers": {
            "First Name": "Should Not Fill",
            "LinkedIn Profile": "Should Not Fill",
            "GitHub Profile": "Should Not Fill"
        }
    }
}


HTML = """
<html>
<body>

<form id="application">

    <label for="first_name">First Name</label>
    <input id="first_name">

    <label for="last_name">Last Name</label>
    <input id="last_name" value="Existing">

    <label for="email">Email Address</label>
    <input id="email" type="email">

    <label for="phone">Phone Number</label>
    <input id="phone" type="tel">

    <label for="country">Country</label>
    <select id="country">
        <option value="">Select...</option>
        <option value="us">United States</option>
    </select>

    <label for="city">Location (City)</label>
    <input id="city">

    <label for="linkedin">LinkedIn Profile</label>
    <input id="linkedin">

    <label for="github">GitHub Profile</label>
    <input id="github">

    <input id="postal"
           autocomplete="postal-code">

    <label for="salary">
        What is your desired annual salary?
    </label>
    <input id="salary" type="number">

    <label for="relocate">
        Are you willing to relocate?
    </label>
    <select id="relocate">
        <option value="">Select...</option>
        <option value="yes">Yes</option>
        <option value="no">No</option>
    </select>

    <label for="timezone">
        What is your time zone?
    </label>
    <input id="timezone">

    <div id="dynamic_fields"></div>

</form>

<script>

document.getElementById("relocate")
    .addEventListener("change", function () {

        if (this.value === "yes") {

            document.getElementById(
                "dynamic_fields"
            ).innerHTML = `
                <label for="dynamic_address">
                    Street Address
                </label>
                <input id="dynamic_address">
            `;
        }
    });

</script>

</body>
</html>
"""


passed = 0
failed = 0


def check(description, actual, expected):

    global passed, failed

    if actual == expected:

        passed += 1
        print(f"PASS: {description}")

    else:

        failed += 1
        print(f"FAIL: {description}")
        print(f"  Expected: {expected}")
        print(f"  Actual:   {actual}")


def run_executor(page, auto_fill=True, max_attempts=100):

    return execute_screening(
        page,
        PROFILE,
        auto_fill=auto_fill,
        max_attempts=max_attempts,
        scan_delay_ms=100,
        stable_scans=3
    )


def test_mixed_form(browser):

    print("\nSCENARIO 1: Mixed application form")

    page = browser.new_page()
    page.set_content(HTML)

    result = run_executor(page)

    check("Executor stabilized",
          result["status"], "STABILIZED")

    check("Primary exclusions",
          result["excluded_primary_count"], 10)

    check("Screening fields filled",
          result["filled_count"], 3)

    check("Processing attempts",
          result["history"]["total_attempts"], 3)

    check("Manual review count",
          result["manual_review_count"], 0)

    check("Remaining candidates",
          result["remaining_candidate_count"], 0)

    check("Deferred candidates",
          result["limit_deferred_count"], 0)

    for field_id in [
        "first_name",
        "email",
        "phone",
        "country",
        "city",
        "linkedin",
        "github",
        "postal",
        "dynamic_address"
    ]:

        check(
            f"Primary field untouched: {field_id}",
            page.locator(f"#{field_id}").input_value(),
            ""
        )

    check("Existing last name preserved",
          page.locator("#last_name").input_value(),
          "Existing")

    check("Salary filled",
          page.locator("#salary").input_value(),
          "65000")

    check("Relocation filled",
          page.locator("#relocate").input_value(),
          "yes")

    check("Time zone filled",
          page.locator("#timezone").input_value(),
          "Eastern Time")

    page.close()


def test_dry_run(browser):

    print("\nSCENARIO 2: Dry-run exclusion")

    page = browser.new_page()
    page.set_content(HTML)

    result = run_executor(page, auto_fill=False)

    check("Dry run stabilized",
          result["status"], "STABILIZED")

    check("Primary exclusions",
          result["excluded_primary_count"], 9)

    check("Screening answers found",
          result["answer_found_count"], 3)

    check("Processing attempts",
          result["history"]["total_attempts"], 3)

    check("Fields filled",
          result["filled_count"], 0)

    check("Manual review count",
          result["manual_review_count"], 0)

    check("Salary remains empty",
          page.locator("#salary").input_value(), "")

    check("First name remains empty",
          page.locator("#first_name").input_value(), "")

    page.close()


def test_processing_budget(browser):

    print("\nSCENARIO 3: Processing budget")

    page = browser.new_page()
    page.set_content(HTML)

    result = run_executor(
        page,
        auto_fill=True,
        max_attempts=3
    )

    check("Exact budget stabilized",
          result["status"], "STABILIZED")

    check("Processing attempts",
          result["history"]["total_attempts"], 3)

    check("Budget exhausted",
          result["attempt_budget_exhausted"], True)

    check("Primary exclusions",
          result["excluded_primary_count"], 10)

    check("Deferred candidates",
          result["limit_deferred_count"], 0)

    check("Screening fields filled",
          result["filled_count"], 3)

    page.close()


def test_direct_targeting(browser):

    print("\nSCENARIO 4: Direct targeted protection")

    page = browser.new_page()
    page.set_content(HTML)

    guard = SessionIdentityGuard(page)
    state = capture_logical_form_state(page)

    for field_id in [
        "first_name",
        "last_name",
        "email",
        "phone",
        "country",
        "city",
        "linkedin",
        "github",
        "postal"
    ]:

        field = next(
            field for field in state["fields"]
            if field.get("id") == field_id
        )

        before = page.locator(
            f"#{field_id}"
        ).input_value()

        result = process_targeted_field(
            page,
            PROFILE,
            field["key"],
            guard,
            auto_fill=True
        )

        check(
            f"Direct targeting blocked: {field_id}",
            result["status"],
            "SKIPPED"
        )

        check(
            f"Original value preserved: {field_id}",
            page.locator(
                f"#{field_id}"
            ).input_value(),
            before
        )

    page.close()


def test_primary_only(browser):

    print("\nSCENARIO 5: Primary-only application")

    page = browser.new_page()

    page.set_content("""
        <form id="application">

            <label for="first">First Name</label>
            <input id="first">

            <label for="last">Last Name</label>
            <input id="last">

            <label for="email">Email Address</label>
            <input id="email" type="email">

        </form>
    """)

    result = run_executor(page)

    check("Primary-only form stabilized",
          result["status"], "STABILIZED")

    check("Primary exclusions",
          result["excluded_primary_count"], 3)

    check("No processing attempts",
          result["history"]["total_attempts"], 0)

    check("No screening writes",
          result["filled_count"], 0)

    check("No manual review",
          result["manual_review_count"], 0)

    check("No remaining candidates",
          result["remaining_candidate_count"], 0)

    page.close()


def main():

    print("=" * 65)
    print("PRIMARY FIELD BROWSER EXCLUSION TESTS")
    print("=" * 65)

    with sync_playwright() as playwright:

        browser = playwright.chromium.launch(
            headless=True
        )

        try:

            test_mixed_form(browser)
            test_dry_run(browser)
            test_processing_budget(browser)
            test_direct_targeting(browser)
            test_primary_only(browser)

        finally:

            browser.close()

    print("\n" + "=" * 65)
    print("PRIMARY FIELD BROWSER TEST SUMMARY")
    print("=" * 65)
    print(f"Tests performed: {passed + failed}")
    print(f"Tests passed:    {passed}")
    print(f"Tests failed:    {failed}")
    print("=" * 65)

    raise SystemExit(1 if failed else 0)


if __name__ == "__main__":
    main()
