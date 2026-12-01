from playwright.sync_api import sync_playwright

from screening_executor import (
    execute_screening,
    classify_review_reason
)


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

    <label for="unknown">
        Do you have Kubernetes experience?
    </label>
    <input id="unknown">

    <label for="conditional">
        If yes, provide details.
    </label>
    <textarea id="conditional"></textarea>

    <label for="existing">
        What is your desired annual salary?
    </label>
    <input id="existing" type="number" value="85000">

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
        <input id="timezone" onchange="clearAnswer()">
    `;
}

function clearAnswer() {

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

    def execute(page, auto_fill=True):

        return execute_screening(
            page,
            PROFILE,
            auto_fill=auto_fill,
            scan_delay_ms=100
        )

    def validate_report(result):

        entries = result["manual_review"]
        counts = result["manual_review_categories"]

        keys = [
            entry["field_key"]
            for entry in entries
        ]

        check(
            "Review count matches entries",
            result["manual_review_count"] == len(entries)
        )

        check(
            "No duplicate review fields",
            len(keys) == len(set(keys))
        )

        check(
            "Category totals match review count",
            sum(counts.values()) == len(entries)
        )

        check(
            "All entries contain required properties",
            all(
                {
                    "field_key",
                    "question",
                    "reason",
                    "category",
                    "reasons",
                    "categories"
                }.issubset(entry)
                for entry in entries
            )
        )

        check(
            "No duplicate reasons",
            all(
                len(entry["reasons"])
                == len(set(entry["reasons"]))
                for entry in entries
            )
        )

        check(
            "No duplicate categories",
            all(
                len(entry["categories"])
                == len(set(entry["categories"]))
                for entry in entries
            )
        )

        check(
            "Primary reasons preserved",
            all(
                entry["reason"] in entry["reasons"]
                for entry in entries
            )
        )

        check(
            "Primary categories preserved",
            all(
                entry["category"] in entry["categories"]
                for entry in entries
            )
        )

    print("=" * 65)
    print("MANUAL REVIEW REPORTING TESTS")
    print("=" * 65)

    print("\nTEST 1: REASON CLASSIFICATION")

    cases = [
        ("Previously removed field reappeared", "FIELD_REAPPEARED"),
        ("Previously filled answer was cleared", "ANSWER_CLEARED"),
        ("Previously processed field changed", "FIELD_CHANGED"),
        ("Conditional question", "CONDITIONAL"),
        ("Parent verification required", "CONDITIONAL"),
        ("Dependency requires review", "CONDITIONAL"),
        ("Protected field", "PROTECTED_FIELD"),
        ("Radio group protection", "PROTECTED_FIELD"),
        ("Field blocked", "PROTECTED_FIELD"),
        ("Unknown review reason", "OTHER"),
        ("ANSWER WAS CLEARED", "ANSWER_CLEARED"),
        ("", "OTHER")
    ]

    for reason, expected in cases:

        check(
            f"Classification: {reason!r}",
            classify_review_reason(reason) == expected
        )

    with sync_playwright() as playwright:

        browser = playwright.chromium.launch(
            headless=True
        )

        print("\nTEST 2: STANDARD REVIEW REPORT")

        page = browser.new_page()
        page.set_content(HTML)

        result = execute(page)

        check(
            "Executor stabilizes",
            result["status"] == "STABILIZED"
        )

        check(
            "Known salary filled",
            page.locator("#salary").input_value() == "65000"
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
            "Unknown question categorized correctly",
            any(
                entry["category"] == "NO_ANSWER"
                and "Kubernetes" in entry["question"]
                for entry in result["manual_review"]
            )
        )

        check(
            "Conditional question reported",
            any(
                "provide details" in entry["question"].lower()
                for entry in result["manual_review"]
            )
        )

        check(
            "Existing answer not incorrectly flagged",
            not any(
                entry["question"] ==
                "What is your desired annual salary?"
                for entry in result["manual_review"]
            )
        )

        validate_report(result)

        page.close()

        print("\nTEST 3: CLEARED ANSWER REPORT")

        page = browser.new_page()
        page.set_content(DYNAMIC_HTML)

        result = execute(page)

        check(
            "Executor stabilizes",
            result["status"] == "STABILIZED"
        )

        check(
            "Two successful writes recorded",
            result["filled_count"] == 2
        )

        check(
            "Cleared answer detected",
            result["cleared_answer_count"] == 1
        )

        check(
            "Cleared field categorized correctly",
            any(
                "ANSWER_CLEARED" in entry["categories"]
                for entry in result["manual_review"]
            )
        )

        check(
            "Cleared answer not automatically restored",
            page.locator("#relocate").input_value() == ""
        )

        validate_report(result)

        page.close()

        print("\nTEST 4: DRY-RUN REVIEW REPORT")

        page = browser.new_page()
        page.set_content(HTML)

        result = execute(page, auto_fill=False)

        check(
            "Dry run stabilizes",
            result["status"] == "STABILIZED"
        )

        check(
            "Dry run performs zero writes",
            result["filled_count"] == 0
        )

        check(
            "Dry run reports unknown answer",
            result["manual_review_categories"].get(
                "NO_ANSWER", 0
            ) == 1
        )

        validate_report(result)

        page.close()

        browser.close()

    print("\n" + "=" * 65)
    print("MANUAL REVIEW REPORTING TEST SUMMARY")
    print("=" * 65)
    print(f"Tests performed: {passed + failed}")
    print(f"Tests passed:    {passed}")
    print(f"Tests failed:    {failed}")
    print("=" * 65)

    raise SystemExit(1 if failed else 0)


if __name__ == "__main__":
    main()
