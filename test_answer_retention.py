from playwright.sync_api import sync_playwright
from screening_executor import execute_screening


PROFILE = {
    "screening_answers": {
        "desired_salary": 65000,
        "time_zone": "Eastern Time",
        "willing_to_relocate": "Yes"
    }
}

HTML = """
<form id="application">
    <label for="salary">
        What is your desired annual salary?
    </label>
    <input id="salary" type="number">
</form>
"""

DYNAMIC_HTML = """
<form id="application">
    <label for="relocate">
        Are you willing to relocate?
    </label>

    <select id="relocate" onchange="revealTimezone()">
        <option value="">Select...</option>
        <option value="yes">Yes</option>
        <option value="no">No</option>
    </select>

    <div id="dynamic"></div>
</form>

<script>
function revealTimezone() {
    document.getElementById("dynamic").innerHTML = `
        <label for="timezone">
            What is your time zone?
        </label>
        <input id="timezone" onchange="changeParent()">
    `;
}

function changeParent() {
    document.getElementById("relocate").value = "";
}
</script>
"""


def main():

    passed = 0
    failed = 0

    def check(name, condition):
        nonlocal passed, failed

        if condition:
            passed += 1
            print(f"PASS: {name}")
        else:
            failed += 1
            print(f"FAIL: {name}")

    def execute(page, **settings):

        settings.setdefault("auto_fill", True)
        settings.setdefault("scan_delay_ms", 100)

        return execute_screening(
            page,
            PROFILE,
            **settings
        )

    def check_metrics(
        result,
        verified,
        retained,
        cleared,
        missing
    ):

        check(
            "Retention verification status",
            result["retention_verified"] == verified
        )

        check(
            "Retained answer count",
            result["retained_answer_count"] == retained
        )

        check(
            "Cleared answer count",
            result["cleared_answer_count"] == cleared
        )

        check(
            "Missing answer count",
            result["missing_answer_count"] == missing
        )

    print("=" * 65)
    print("ANSWER RETENTION TESTS")
    print("=" * 65)

    with sync_playwright() as playwright:

        browser = playwright.chromium.launch(
            headless=True
        )

        # Test 1: Successful answer retention

        print("\nTEST 1: RETAINED ANSWER")

        page = browser.new_page()
        page.set_content(HTML)

        result = execute(page)

        check(
            "Executor stabilizes",
            result["status"] == "STABILIZED"
        )

        check(
            "One successful write",
            result["filled_count"] == 1
        )

        check_metrics(result, True, 1, 0, 0)

        page.close()

        # Test 2: Dry run

        print("\nTEST 2: DRY RUN")

        page = browser.new_page()
        page.set_content(HTML)

        result = execute(page, auto_fill=False)

        check(
            "One answer discovered",
            result["answer_found_count"] == 1
        )

        check(
            "No successful writes",
            result["filled_count"] == 0
        )

        check_metrics(result, True, 0, 0, 0)

        page.close()

        # Test 3: Previously filled answer cleared

        print("\nTEST 3: CLEARED ANSWER")

        page = browser.new_page()
        page.set_content(DYNAMIC_HTML)

        result = execute(page)

        check(
            "Executor stabilizes",
            result["status"] == "STABILIZED"
        )

        check(
            "Two successful writes",
            result["filled_count"] == 2
        )

        check_metrics(result, True, 1, 1, 0)

        page.close()

        # Test 4: Previously filled field removed

        print("\nTEST 4: MISSING ANSWER")

        page = browser.new_page()
        page.set_content(DYNAMIC_HTML)

        page.evaluate("""
            () => {
                window.changeParent = function() {
                    document.getElementById("relocate").remove();
                };
            }
        """)

        result = execute(page)

        check(
            "Executor stabilizes",
            result["status"] == "STABILIZED"
        )

        check(
            "Two successful writes",
            result["filled_count"] == 2
        )

        check_metrics(result, True, 1, 0, 1)

        page.close()

        # Test 5: Scan limit reached

        print("\nTEST 5: SCAN LIMIT")

        page = browser.new_page()
        page.set_content(HTML)

        result = execute(
            page,
            max_scans=1,
            stable_scans=1
        )

        check(
            "Scan limit detected",
            result["status"] == "MAX_SCANS_REACHED"
        )

        check(
            "One successful write",
            result["filled_count"] == 1
        )

        check_metrics(result, False, None, None, None)

        page.close()

        # Test 6: Closed browser page

        print("\nTEST 6: CLOSED PAGE")

        page = browser.new_page()
        page.close()

        result = execute(page)

        check(
            "Closed page detected",
            result["status"] == "PAGE_CLOSED"
        )

        check(
            "No successful writes",
            result["filled_count"] == 0
        )

        check_metrics(result, False, None, None, None)

        browser.close()

    print("\n" + "=" * 65)
    print("ANSWER RETENTION TEST SUMMARY")
    print("=" * 65)
    print(f"Tests performed: {passed + failed}")
    print(f"Tests passed:    {passed}")
    print(f"Tests failed:    {failed}")
    print("=" * 65)

    raise SystemExit(1 if failed else 0)


if __name__ == "__main__":
    main()
