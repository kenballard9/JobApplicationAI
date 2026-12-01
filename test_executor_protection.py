from playwright.sync_api import sync_playwright
from screening_executor import execute_screening
from radio_group_handler import capture_logical_form_state


PROFILE = {
    "screening_answers": {
        "willing_to_relocate": "Yes",
        "desired_salary": 65000,
        "time_zone": "Eastern Time"
    }
}


HTML = """
<form id="application">

    <label for="relocate">
        Are you willing to relocate?
    </label>

    <select id="relocate" >
        <option value="">Select...</option>
        <option value="yes">Yes</option>
        <option value="no">No</option>
    </select>

    <div id="salary_container">
        <label for="salary">
            What is your desired annual salary?
        </label>
        <input id="salary" value="85000">
    </div>

    <div id="dynamic"></div>

</form>

<script>
    function handleChange() {}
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

    def execute(page):

        print("  INITIAL FORM STATE:", page.evaluate("""
            () => Array.from(document.querySelectorAll("input, select, textarea"))
                .map(el => ({id: el.id, value: el.value}))
        """))
        print("  INITIAL CAPTURE:", [
            (f["id"], f["answered"], f["visible"])
            for f in capture_logical_form_state(page)["fields"]
        ])

        return execute_screening(
            page,
            PROFILE,
            auto_fill=True,
            scan_delay_ms=100,
            stable_scans=5
        )

    def review_contains(result, phrase):

        return any(
            phrase.lower() in item["reason"].lower()
            for item in result["manual_review"]
        )

    with sync_playwright() as playwright:

        browser = playwright.chromium.launch(
            headless=True
        )

        print("=" * 65)
        print("EXECUTOR HISTORICAL PROTECTION TESTS")
        print("=" * 65)

        # Scenario 1: Existing answer cleared

        page = browser.new_page()
        page.set_content(HTML)

        page.evaluate("""() => {
            document.getElementById("relocate").onchange = function() {
                document.getElementById("salary").value = "";
            };
        }""")

        assert page.locator("#salary").count() == 1, "Fixture salary missing before execution"
        assert page.locator("#salary").input_value() == "85000", "Fixture salary cleared before execution"
        assert page.locator("#relocate").input_value() == "", "Fixture parent already answered"

        result = execute(page)

        print("  Status:", result["status"])
        print("  Scans:", result["scan_count"])
        print("  Results:", result["results"])
        print("  Manual review:", result["manual_review"])

        check(
            "Cleared answer: executor stabilizes",
            result["status"] == "STABILIZED"
        )

        check(
            "Cleared answer: parent filled",
            page.locator("#relocate").input_value() == "yes"
        )

        check(
            "Cleared answer: not overwritten",
            page.locator("#salary").input_value() == ""
        )

        check(
            "Cleared answer: reported for review",
            review_contains(result, "cleared")
        )

        page.close()

        # Scenario 2: Hidden existing answer cleared

        page = browser.new_page()
        page.set_content(HTML)

        page.evaluate("""() => {
            document.getElementById(
                "salary_container"
            ).hidden = true;

            document.getElementById("relocate").onchange = function() {

                document.getElementById(
                    "salary"
                ).value = "";

                document.getElementById(
                    "salary_container"
                ).hidden = false;
            };
        }""")

        assert page.locator("#salary").count() == 1, "Fixture salary missing before execution"
        assert page.locator("#salary").input_value() == "85000", "Fixture salary cleared before execution"
        assert page.locator("#relocate").input_value() == "", "Fixture parent already answered"

        result = execute(page)

        print("  Status:", result["status"])
        print("  Scans:", result["scan_count"])
        print("  Results:", result["results"])
        print("  Manual review:", result["manual_review"])

        check(
            "Hidden answer: executor stabilizes",
            result["status"] == "STABILIZED"
        )

        check(
            "Hidden answer: field becomes visible",
            page.locator("#salary").is_visible()
        )

        check(
            "Hidden answer: not overwritten",
            page.locator("#salary").input_value() == ""
        )

        check(
            "Hidden answer: reported for review",
            review_contains(result, "cleared")
        )

        page.close()

        # Scenario 3: Removed field reappears

        page = browser.new_page()
        page.set_content(HTML)

        page.evaluate("""() => {
            document.getElementById("relocate").onchange = function() {

                const container = document.getElementById(
                    "salary_container"
                );

                const original = container.innerHTML;

                container.innerHTML = "";

                setTimeout(() => {

                    container.innerHTML = original;

                    document.getElementById(
                        "salary"
                    ).value = "";

                }, 300);
            };
        }""")

        assert page.locator("#salary").count() == 1, "Fixture salary missing before execution"
        assert page.locator("#salary").input_value() == "85000", "Fixture salary cleared before execution"
        assert page.locator("#relocate").input_value() == "", "Fixture parent already answered"

        result = execute(page)

        print("  Status:", result["status"])
        print("  Scans:", result["scan_count"])
        print("  Results:", result["results"])
        print("  Manual review:", result["manual_review"])

        check(
            "Reappearing field: executor stabilizes",
            result["status"] == "STABILIZED"
        )

        check(
            "Reappearing field: restored",
            page.locator("#salary").count() == 1
        )

        check(
            "Reappearing field: not overwritten",
            page.locator("#salary").count() == 1
            and page.locator("#salary").input_value() == ""
        )

        check(
            "Reappearing field: reported for review",
            review_contains(result, "reappeared")
        )

        page.close()

        # Scenario 4: Delayed field creation

        page = browser.new_page()
        page.set_content(HTML)

        page.evaluate("""() => {
            document.getElementById("relocate").onchange = function() {

                setTimeout(() => {

                    document.getElementById(
                        "dynamic"
                    ).innerHTML = `
                        <label for="timezone">
                            What is your time zone?
                        </label>
                        <input id="timezone">
                    `;

                }, 250);
            };
        }""")

        assert page.locator("#salary").count() == 1, "Fixture salary missing before execution"
        assert page.locator("#salary").input_value() == "85000", "Fixture salary cleared before execution"
        assert page.locator("#relocate").input_value() == "", "Fixture parent already answered"

        result = execute(page)

        print("  Status:", result["status"])
        print("  Scans:", result["scan_count"])
        print("  Results:", result["results"])
        print("  Manual review:", result["manual_review"])

        check(
            "Delayed field: executor stabilizes",
            result["status"] == "STABILIZED"
        )

        check(
            "Delayed field: created",
            page.locator("#timezone").count() == 1
        )

        check(
            "Delayed field: answered correctly",
            page.locator("#timezone").count() == 1
            and page.locator("#timezone").input_value()
            == "Eastern Time"
        )

        check(
            "Delayed field: existing salary preserved",
            page.locator("#salary").input_value() == "85000"
        )

        page.close()

        # Scenario 5: Previously filled answer cleared

        page = browser.new_page()

        page.set_content("""
            <form id="application">

                <label for="relocate">
                    Are you willing to relocate?
                </label>

                <select id="relocate"
                        onchange="revealTimezone()">
                    <option value="">Select...</option>
                    <option value="yes">Yes</option>
                    <option value="no">No</option>
                </select>

                <div id="dynamic"></div>

            </form>

            <script>
                function revealTimezone() {

                    document.getElementById(
                        "dynamic"
                    ).innerHTML = `
                        <label for="timezone">
                            What is your time zone?
                        </label>

                        <input id="timezone"
                               onchange="clearParent()">
                    `;
                }

                function clearParent() {
                    document.getElementById(
                        "relocate"
                    ).value = "";
                }
            </script>
        """)

        result = execute(page)

        print("  Status:", result["status"])
        print("  Scans:", result["scan_count"])
        print("  Results:", result["results"])
        print("  Manual review:", result["manual_review"])

        check(
            "Previously filled: executor stabilizes",
            result["status"] == "STABILIZED"
        )

        check(
            "Previously filled: two successful writes",
            result["filled_count"] == 2
        )

        check(
            "Previously filled: cleared parent not refilled",
            page.locator("#relocate").input_value() == ""
        )

        check(
            "Previously filled: reported for review",
            review_contains(result, "cleared")
        )

        page.close()

        # Scenario 6: Custom dropdown integration

        from test_dropdown_state import HTML as DROPDOWN_HTML

        page = browser.new_page()
        page.set_content(DROPDOWN_HTML)

        result = execute(page)

        print("  Status:", result["status"])
        print("  Scans:", result["scan_count"])
        print("  Results:", result["results"])
        print("  Manual review:", result["manual_review"])

        check(
            "Custom dropdown: executor stabilizes",
            result["status"] == "STABILIZED"
        )

        check(
            "Custom dropdown: one field filled",
            result["filled_count"] == 1
        )

        check(
            "Custom dropdown: correct selection",
            page.locator("#display").inner_text() == "Yes"
        )

        check(
            "Custom dropdown: unrelated answer preserved",
            page.locator("#unrelated").input_value()
            == "Original"
        )

        page.close()
        browser.close()

    print("=" * 65)
    print(f"Tests performed: {passed + failed}")
    print(f"Tests passed:    {passed}")
    print(f"Tests failed:    {failed}")
    print("=" * 65)

    raise SystemExit(1 if failed else 0)


if __name__ == "__main__":
    main()
