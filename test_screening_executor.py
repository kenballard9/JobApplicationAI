from playwright.sync_api import sync_playwright
from screening_executor import execute_screening


PROFILE = {
    "screening_answers": {
        "willing_to_relocate": "Yes",
        "requires_sponsorship": False,
        "desired_salary": 65000,
        "time_zone": "Eastern Time",
        "work_arrangement": "Remote"
    }
}


HTML = """
<form id="application">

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

    <fieldset>
        <legend>Do you require visa sponsorship?</legend>

        <input type="radio" id="sponsor_yes"
               name="sponsor" value="yes">
        <label for="sponsor_yes">Yes</label>

        <input type="radio" id="sponsor_no"
               name="sponsor" value="no">
        <label for="sponsor_no">No</label>
    </fieldset>

    <label for="timezone">
        What is your time zone?
    </label>
    <input id="timezone">

    <label for="existing">
        What is your desired annual salary?
    </label>
    <input id="existing" value="85000">

    <label for="unknown">
        Do you have Kubernetes experience?
    </label>
    <input id="unknown">

    <label for="conditional">
        If yes, provide details.
    </label>
    <textarea id="conditional"></textarea>

    <label for="disabled">
        What is your desired annual salary?
    </label>
    <input id="disabled" disabled>

    <label for="readonly">
        What is your time zone?
    </label>
    <input id="readonly" readonly>

    <div id="hidden_container" hidden>
        <label for="hidden">
            What is your time zone?
        </label>
        <input id="hidden">
    </div>

</form>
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

    with sync_playwright() as playwright:

        browser = playwright.chromium.launch(
            headless=True
        )

        print("=" * 65)
        print("UNIFIED SCREENING EXECUTOR TESTS")
        print("=" * 65)

        # Test 1: Dry run

        page = browser.new_page()
        page.set_content(HTML)

        result = execute_screening(
            page,
            PROFILE,
            auto_fill=False,
            scan_delay_ms=0
        )

        print("\nDRY RUN:", result["status"])

        check(
            "Dry run stabilizes",
            result["status"] == "STABILIZED"
        )

        check(
            "Dry run discovers four answers",
            result["answer_found_count"] == 4
        )

        check(
            "Dry run fills zero fields",
            result["filled_count"] == 0
        )

        check(
            "Dry run preserves empty salary",
            page.locator("#salary").input_value() == ""
        )

        check(
            "Dry run preserves empty dropdown",
            page.locator("#relocate").input_value() == ""
        )

        check(
            "Dry run preserves radio group",
            page.locator(
                "input[name='sponsor']:checked"
            ).count() == 0
        )

        check(
            "Dry run preserves existing answer",
            page.locator("#existing").input_value() == "85000"
        )

        page.close()

        check(
            "Dry run history records four answers",
            result["history"]["outcomes"]["ANSWER_FOUND"] == 4
        )

        check(
            "Dry run history records zero fills",
            result["history"]["outcomes"]["FILLED"] == 0
        )

        check(
            "Dry run history records one unknown answer",
            result["history"]["outcomes"]["NO_ANSWER"] == 1
        )

        check(
            "Dry run leaves no unfinished attempts",
            result["history"]["outcomes"]["IN_PROGRESS"] == 0
        )

        # Test 2: Automatic filling

        page = browser.new_page()
        page.set_content(HTML)

        result = execute_screening(
            page,
            PROFILE,
            auto_fill=True,
            scan_delay_ms=0
        )

        print("\nAUTOFILL:", result["status"])

        for item in result["results"]:
            print(
                f"  {item['status']}: "
                f"{item['question']}"
            )

        check(
            "Autofill stabilizes",
            result["status"] == "STABILIZED"
        )

        check(
            "Four fields successfully filled",
            result["filled_count"] == 4
        )

        check(
            "Salary correctly filled",
            page.locator("#salary").input_value() == "65000"
        )

        check(
            "Native dropdown correctly filled",
            page.locator("#relocate").input_value() == "yes"
        )

        check(
            "Radio group correctly filled",
            page.locator("#sponsor_no").is_checked()
        )

        check(
            "Time zone correctly filled",
            page.locator("#timezone").input_value()
            == "Eastern Time"
        )

        check(
            "Existing answer preserved",
            page.locator("#existing").input_value() == "85000"
        )

        check(
            "Unknown question remains empty",
            page.locator("#unknown").input_value() == ""
        )

        check(
            "Conditional question remains empty",
            page.locator("#conditional").input_value() == ""
        )

        check(
            "Disabled field remains empty",
            page.locator("#disabled").input_value() == ""
        )

        check(
            "Readonly field remains empty",
            page.locator("#readonly").input_value() == ""
        )

        check(
            "Hidden field remains empty",
            page.locator("#hidden").input_value() == ""
        )

        check(
            "Manual review questions reported",
            result["manual_review_count"] >= 2
        )

        keys = [
            item["field_key"]
            for item in result["results"]
        ]

        check(
            "No duplicate processing attempts",
            len(keys) == len(set(keys))
        )

        check(
            "Autofill history records four fills",
            result["history"]["outcomes"]["FILLED"] == 4
        )

        check(
            "Autofill history records one unknown answer",
            result["history"]["outcomes"]["NO_ANSWER"] == 1
        )

        check(
            "Autofill history records zero dry-run answers",
            result["history"]["outcomes"]["ANSWER_FOUND"] == 0
        )

        check(
            "Autofill leaves no unfinished attempts",
            result["history"]["outcomes"]["IN_PROGRESS"] == 0
        )

        # Test 3: Repeated execution

        repeated = execute_screening(
            page,
            PROFILE,
            auto_fill=True,
            scan_delay_ms=0
        )

        check(
            "Repeated execution stabilizes",
            repeated["status"] == "STABILIZED"
        )

        check(
            "Repeated execution fills zero fields",
            repeated["filled_count"] == 0
        )

        check(
            "Previously filled salary preserved",
            page.locator("#salary").input_value() == "65000"
        )

        check(
            "Previously selected radio preserved",
            page.locator("#sponsor_no").is_checked()
        )

        page.close()

        # Test 4: Processing limits

        page = browser.new_page()
        page.set_content(HTML)

        limited = execute_screening(
            page,
            PROFILE,
            auto_fill=True,
            scan_delay_ms=0,
            max_attempts=1
        )

        check(
            "Attempt limit enforced",
            limited["status"] == "MAX_ATTEMPTS_REACHED"
        )

        check(
            "Only one attempt recorded",
            limited["history"]["total_attempts"] == 1
        )

        check(
            "No more than one field filled",
            limited["filled_count"] <= 1
        )

        page.close()

        # Test 5: Scan limit

        page = browser.new_page()
        page.set_content(HTML)

        limited = execute_screening(
            page,
            PROFILE,
            auto_fill=True,
            scan_delay_ms=0,
            max_scans=1,
            stable_scans=1
        )

        check(
            "Scan limit enforced",
            limited["status"] == "MAX_SCANS_REACHED"
        )

        check(
            "Only one scan performed",
            limited["scan_count"] == 1
        )

        page.close()

        # Test 6: Closed page protection

        page = browser.new_page()
        page.close()

        closed = execute_screening(
            page,
            PROFILE
        )

        check(
            "Closed page detected",
            closed["status"] == "PAGE_CLOSED"
        )

        check(
            "Closed page fills zero fields",
            closed["filled_count"] == 0
        )

        browser.close()

    print("=" * 65)
    print(f"Tests performed: {passed + failed}")
    print(f"Tests passed:    {passed}")
    print(f"Tests failed:    {failed}")
    print("=" * 65)

    raise SystemExit(1 if failed else 0)


if __name__ == "__main__":
    main()
