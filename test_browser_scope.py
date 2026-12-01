from playwright.sync_api import sync_playwright

from screening_executor import execute_screening


TRUSTED_URL = (
    "https://job-boards.greenhouse.io/company/jobs/123"
)


PROFILE = {
    "screening_answers": {
        "desired_salary": 65000,
        "willing_to_relocate": "Yes",
        "time_zone": "Eastern Time"
    }
}


APPLICATION = """
<form id="application">

    <label for="first">First Name</label>
    <input id="first">

    <label for="last">Last Name</label>
    <input id="last">

    <label for="email">Email Address</label>
    <input id="email" type="email">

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

    <div id="dynamic"></div>

</form>
"""


UNRELATED = """
<form id="unrelated">

    <label for="other_salary">
        What is your desired annual salary?
    </label>
    <input id="other_salary" type="number">

    <label for="other_timezone">
        What is your time zone?
    </label>
    <input id="other_timezone">

</form>
"""


SECOND_APPLICATION = """
<form id="second_application">

    <label for="second_first">First Name</label>
    <input id="second_first">

    <label for="second_last">Last Name</label>
    <input id="second_last">

    <label for="second_email">Email Address</label>
    <input id="second_email" type="email">

    <label for="second_salary">
        What is your desired annual salary?
    </label>
    <input id="second_salary" type="number">

</form>
"""


DYNAMIC_SCRIPT = """
<script>

document.getElementById("relocate").addEventListener(
    "change",
    function () {

        if (this.value === "yes") {

            document.getElementById("dynamic").innerHTML = `
                <label for="timezone">
                    What is your time zone?
                </label>
                <input id="timezone">
            `;

            document.getElementById(
                "unrelated"
            ).insertAdjacentHTML(
                "beforeend",
                `
                <label for="outside_dynamic">
                    What is your time zone?
                </label>
                <input id="outside_dynamic">
                `
            );

        }

    }
);

</script>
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


def create_page(browser, content):

    page = browser.new_page(
        service_workers="block"
    )

    html = (
        "<html><body>"
        + content
        + "</body></html>"
    )

    page.route(
        "**/*",
        lambda route: route.fulfill(
            status=200,
            content_type="text/html",
            body=html
        )
    )

    page.goto(TRUSTED_URL)

    return page


def run_executor(page, auto_fill=True,
                 enforce_scope=True):

    return execute_screening(
        page,
        PROFILE,
        auto_fill=auto_fill,
        enforce_trusted_domain=True,
        enforce_application_scope=enforce_scope,
        scan_delay_ms=100,
        stable_scans=3
    )


def value(page, selector):

    return page.locator(selector).input_value()


def test_multiple_forms(browser):

    print("\nSCENARIO 1: Multiple forms")

    page = create_page(
        browser,
        APPLICATION + UNRELATED
    )

    result = run_executor(page)

    check("Executor stabilized",
          result["status"], "STABILIZED")

    check("Scope enforcement enabled",
          result["application_scope_enabled"], True)

    check("Application scope valid",
          result["application_scope"]["valid"], True)

    check("Correct form selected",
          result["application_scope"]["form_index"], 0)

    check("Two screening fields filled",
          result["filled_count"], 2)

    check("Two unrelated fields excluded",
          result["excluded_scope_count"], 2)

    check("Three primary fields excluded",
          result["excluded_primary_count"], 3)

    check("Application salary populated",
          value(page, "#salary"), "65000")

    check("Application relocation populated",
          value(page, "#relocate"), "yes")

    check("Unrelated salary untouched",
          value(page, "#other_salary"), "")

    check("Unrelated timezone untouched",
          value(page, "#other_timezone"), "")

    check("Primary first name untouched",
          value(page, "#first"), "")

    page.close()


def test_application_not_first(browser):

    print("\nSCENARIO 2: Application is second form")

    page = create_page(
        browser,
        UNRELATED + APPLICATION
    )

    result = run_executor(page)

    check("Executor stabilized",
          result["status"], "STABILIZED")

    check("Second form selected",
          result["application_scope"]["form_index"], 1)

    check("Application salary populated",
          value(page, "#salary"), "65000")

    check("Unrelated salary untouched",
          value(page, "#other_salary"), "")

    page.close()


def test_ambiguous_application(browser):

    print("\nSCENARIO 3: Ambiguous application forms")

    page = create_page(
        browser,
        APPLICATION + SECOND_APPLICATION
    )

    result = run_executor(page)

    check("Ambiguous scope blocked",
          result["status"], "SCOPE_BLOCKED")

    check("Application scope invalid",
          result["application_scope"]["valid"], False)

    check("No fields filled",
          result["filled_count"], 0)

    check("First application untouched",
          value(page, "#salary"), "")

    check("Second application untouched",
          value(page, "#second_salary"), "")

    page.close()


def test_missing_application(browser):

    print("\nSCENARIO 4: No application form")

    page = create_page(browser, UNRELATED)

    result = run_executor(page)

    check("Missing application blocked",
          result["status"], "SCOPE_BLOCKED")

    check("No fields filled",
          result["filled_count"], 0)

    check("Unrelated salary untouched",
          value(page, "#other_salary"), "")

    check("Unrelated timezone untouched",
          value(page, "#other_timezone"), "")

    page.close()


def test_dynamic_fields(browser):

    print("\nSCENARIO 5: Dynamic scoped fields")

    page = create_page(
        browser,
        APPLICATION + UNRELATED + DYNAMIC_SCRIPT
    )

    result = run_executor(page)

    check("Executor stabilized",
          result["status"], "STABILIZED")

    check("Application scope remains valid",
          result["application_scope"]["valid"], True)

    check("Three screening fields filled",
          result["filled_count"], 3)

    check("Six known application fields",
          result["application_scope"][
              "known_field_count"
          ], 6)

    check("Dynamic application field exists",
          page.locator("#timezone").count(), 1)

    check("Dynamic application field populated",
          value(page, "#timezone"), "Eastern Time")

    check("Dynamic unrelated field exists",
          page.locator("#outside_dynamic").count(), 1)

    check("Dynamic unrelated field untouched",
          value(page, "#outside_dynamic"), "")

    check("Three unrelated fields excluded",
          result["excluded_scope_count"], 3)

    page.close()


def test_dry_run(browser):

    print("\nSCENARIO 6: Scoped dry run")

    page = create_page(
        browser,
        APPLICATION + UNRELATED
    )

    result = run_executor(
        page,
        auto_fill=False
    )

    check("Dry run stabilized",
          result["status"], "STABILIZED")

    check("Application scope valid",
          result["application_scope"]["valid"], True)

    check("Two answers found",
          result["answer_found_count"], 2)

    check("No fields filled",
          result["filled_count"], 0)

    check("Application salary untouched",
          value(page, "#salary"), "")

    check("Unrelated salary untouched",
          value(page, "#other_salary"), "")

    page.close()


def test_scope_disabled(browser):

    print("\nSCENARIO 7: Compatibility mode")

    page = create_page(
        browser,
        APPLICATION + UNRELATED
    )

    result = run_executor(
        page,
        enforce_scope=False
    )

    check("Executor stabilized",
          result["status"], "STABILIZED")

    check("Scope enforcement disabled",
          result["application_scope_enabled"], False)

    check("No scope guard created",
          result["application_scope"], None)

    check("No scope exclusions",
          result["excluded_scope_count"], 0)

    page.close()


def main():

    print("=" * 65)
    print("BROWSER APPLICATION SCOPE TESTS")
    print("=" * 65)

    with sync_playwright() as playwright:

        browser = playwright.chromium.launch(
            headless=True
        )

        try:

            test_multiple_forms(browser)
            test_application_not_first(browser)
            test_ambiguous_application(browser)
            test_missing_application(browser)
            test_dynamic_fields(browser)
            test_dry_run(browser)
            test_scope_disabled(browser)

        finally:

            browser.close()

    print("\n" + "=" * 65)
    print("BROWSER SCOPE TEST SUMMARY")
    print("=" * 65)
    print(f"Tests performed: {passed + failed}")
    print(f"Tests passed:    {passed}")
    print(f"Tests failed:    {failed}")
    print("=" * 65)

    raise SystemExit(1 if failed else 0)


if __name__ == "__main__":
    main()
