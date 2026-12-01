from playwright.sync_api import sync_playwright

from navigation_guard import NavigationGuard
from screening_executor import execute_screening


TRUSTED = (
    "https://job-boards.greenhouse.io/company/jobs/123"
)

OTHER_TRUSTED = (
    "https://jobs.lever.co/company/123"
)

UNTRUSTED = (
    "https://example.com/application"
)


PROFILE = {
    "screening_answers": {
        "desired_salary": 65000,
        "willing_to_relocate": "Yes",
        "time_zone": "Eastern Time"
    }
}


HTML = """
<html>
<body>

<form id="application">

    <label for="first_name">First Name</label>
    <input id="first_name">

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

</form>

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


def create_page(browser, url=TRUSTED):

    page = browser.new_page(
        service_workers="block"
    )

    page.route(
        "**/*",
        lambda route: route.fulfill(
            status=200,
            content_type="text/html",
            body=HTML
        )
    )

    page.goto(url)

    return page


def run_executor(page, enforce=True, auto_fill=True):

    return execute_screening(
        page,
        PROFILE,
        auto_fill=auto_fill,
        enforce_trusted_domain=enforce,
        scan_delay_ms=100,
        stable_scans=3
    )


def test_trusted_application(browser):

    print("\nSCENARIO 1: Trusted application")

    page = create_page(browser)

    result = run_executor(page)

    check("Trusted application stabilized",
          result["status"], "STABILIZED")

    check("Domain enforcement enabled",
          result["domain_enforcement_enabled"], True)

    check("Domain security verified",
          result["domain_security"]["valid"], True)

    check("Screening fields filled",
          result["filled_count"], 3)

    check("Primary field excluded",
          result["excluded_primary_count"], 1)

    check("Salary populated",
          page.locator("#salary").input_value(),
          "65000")

    check("Relocation populated",
          page.locator("#relocate").input_value(),
          "yes")

    check("Time zone populated",
          page.locator("#timezone").input_value(),
          "Eastern Time")

    check("Primary field untouched",
          page.locator("#first_name").input_value(),
          "")

    page.close()


def test_untrusted_application(browser):

    print("\nSCENARIO 2: Untrusted application")

    page = create_page(browser, UNTRUSTED)

    result = run_executor(page)

    check("Untrusted application blocked",
          result["status"], "SECURITY_BLOCKED")

    check("Domain security invalid",
          result["domain_security"]["valid"], False)

    check("No fields filled",
          result["filled_count"], 0)

    check("No processing attempts",
          result["history"]["total_attempts"], 0)

    check("Salary untouched",
          page.locator("#salary").input_value(), "")

    check("Relocation untouched",
          page.locator("#relocate").input_value(), "")

    check("Time zone untouched",
          page.locator("#timezone").input_value(), "")

    page.close()


def test_http_application(browser):

    print("\nSCENARIO 3: Insecure HTTP application")

    page = create_page(
        browser,
        TRUSTED.replace("https://", "http://")
    )

    result = run_executor(page)

    check("HTTP application blocked",
          result["status"], "SECURITY_BLOCKED")

    check("No fields filled",
          result["filled_count"], 0)

    check("Salary untouched",
          page.locator("#salary").input_value(), "")

    page.close()


def test_untrusted_navigation(browser):

    print("\nSCENARIO 4: Untrusted navigation")

    page = create_page(browser)

    guard = NavigationGuard(page)

    check("Initial session trusted",
          guard.verify()["valid"], True)

    page.goto(UNTRUSTED)

    check("Navigation invalidates session",
          guard.verify()["valid"], False)

    check("Navigation recorded",
          guard.get_status()["navigation_count"], 1)

    check("Blocked navigation recorded",
          guard.get_status()["blocked_navigation_count"], 1)

    page.goto(TRUSTED)

    check("Returning cannot restore session",
          guard.verify()["valid"], False)

    guard.stop_monitoring()
    page.close()


def test_cross_platform_navigation(browser):

    print("\nSCENARIO 5: Cross-platform navigation")

    page = create_page(browser)

    guard = NavigationGuard(page)

    page.goto(OTHER_TRUSTED)

    check("Different trusted platform blocked",
          guard.verify()["valid"], False)

    check("Processing prohibited",
          guard.get_status()["processing_allowed"], False)

    check("Navigation recorded",
          guard.get_status()["navigation_count"], 1)

    guard.stop_monitoring()
    page.close()


def test_same_domain_reload(browser):

    print("\nSCENARIO 6: Same-domain reload")

    page = create_page(browser)

    guard = NavigationGuard(page)

    page.reload()

    check("Reload invalidates session",
          guard.verify()["valid"], False)

    check("Reload recorded",
          guard.get_status()["navigation_count"], 1)

    check("Processing prohibited",
          guard.get_status()["processing_allowed"], False)

    guard.stop_monitoring()
    page.close()


def test_control_verification(browser):

    print("\nSCENARIO 7: Live control verification")

    page = create_page(browser)

    guard = NavigationGuard(page)

    control = page.locator("#salary").element_handle()

    check("Trusted live control accepted",
          guard.verify_control(control)["valid"], True)

    page.locator("#salary").evaluate(
        "element => element.remove()"
    )

    check("Disconnected control rejected",
          guard.verify_control(control)["valid"], False)

    check("Processing prohibited",
          guard.get_status()["processing_allowed"], False)

    guard.stop_monitoring()
    page.close()


def test_local_compatibility(browser):

    print("\nSCENARIO 8: Local testing compatibility")

    page = browser.new_page()
    page.set_content(HTML)

    result = run_executor(page, enforce=False)

    check("Local test stabilized",
          result["status"], "STABILIZED")

    check("Enforcement disabled",
          result["domain_enforcement_enabled"], False)

    check("No domain guard created",
          result["domain_security"], None)

    check("Screening fields filled",
          result["filled_count"], 3)

    page.close()


def test_trusted_dry_run(browser):

    print("\nSCENARIO 9: Trusted dry run")

    page = create_page(browser)

    result = run_executor(page, auto_fill=False)

    check("Dry run stabilized",
          result["status"], "STABILIZED")

    check("Domain security verified",
          result["domain_security"]["valid"], True)

    check("Answers found",
          result["answer_found_count"], 3)

    check("No fields filled",
          result["filled_count"], 0)

    check("Salary untouched",
          page.locator("#salary").input_value(), "")

    page.close()


def test_browser_closure(browser):

    print("\nSCENARIO 10: Browser closure")

    page = create_page(browser)

    guard = NavigationGuard(page)

    page.close()

    check("Closed session invalidated",
          guard.verify()["valid"], False)

    check("Monitoring stopped",
          guard.get_status()["monitoring"], False)

    check("Processing prohibited",
          guard.get_status()["processing_allowed"], False)


def main():

    print("=" * 65)
    print("LIVE CHROMIUM SECURITY TESTS")
    print("=" * 65)

    with sync_playwright() as playwright:

        browser = playwright.chromium.launch(
            headless=True
        )

        try:

            test_trusted_application(browser)
            test_untrusted_application(browser)
            test_http_application(browser)
            test_untrusted_navigation(browser)
            test_cross_platform_navigation(browser)
            test_same_domain_reload(browser)
            test_control_verification(browser)
            test_local_compatibility(browser)
            test_trusted_dry_run(browser)
            test_browser_closure(browser)

        finally:

            browser.close()

    print("\n" + "=" * 65)
    print("BROWSER SECURITY TEST SUMMARY")
    print("=" * 65)
    print(f"Tests performed: {passed + failed}")
    print(f"Tests passed:    {passed}")
    print(f"Tests failed:    {failed}")
    print("=" * 65)

    raise SystemExit(1 if failed else 0)


if __name__ == "__main__":
    main()
