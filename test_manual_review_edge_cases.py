from unittest.mock import patch

from playwright.sync_api import sync_playwright

from screening_executor import execute_screening
from test_executor_protection import HTML, PROFILE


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
            scan_delay_ms=100,
            stable_scans=5
        )

    def validate_report(result):

        entries = result["manual_review"]

        keys = [
            entry["field_key"]
            for entry in entries
        ]

        check(
            "Executor stabilized",
            result["status"] == "STABILIZED"
        )

        check(
            "Review count is accurate",
            result["manual_review_count"] == len(entries)
        )

        check(
            "No duplicate review entries",
            len(keys) == len(set(keys))
        )

        check(
            "Category totals are accurate",
            sum(
                result["manual_review_categories"].values()
            ) == len(entries)
        )

    def find_review(result, phrase):

        return next(
            (
                entry
                for entry in result["manual_review"]
                if phrase.lower()
                in entry["question"].lower()
            ),
            {}
        )

    print("=" * 65)
    print("MANUAL REVIEW EDGE-CASE TESTS")
    print("=" * 65)

    with sync_playwright() as playwright:

        browser = playwright.chromium.launch(
            headless=True
        )

        # Scenario 1: Simulated failed autofill

        print("\nTEST 1: FAILED AUTOFILL")

        page = browser.new_page()
        page.set_content(HTML)

        with patch(
            "screening_executor.process_targeted_field",
            return_value={
                "status": "FAILED",
                "reason": "Simulated autofill failure",
                "answer_source": "applicant_profile"
            }
        ):

            result = execute(page)

        entry = find_review(result, "relocate")

        check(
            "Failed fill categorized correctly",
            entry.get("category") == "FILL_FAILED"
        )

        check(
            "Failure reason preserved",
            entry.get("reason")
            == "Simulated autofill failure"
        )

        check(
            "Failed attempt not counted as filled",
            result["filled_count"] == 0
        )

        check(
            "Failed field remains empty",
            page.locator("#relocate").input_value() == ""
        )

        validate_report(result)
        page.close()

        # Scenario 2: Removed field reappears

        print("\nTEST 2: REAPPEARING FIELD")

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

        result = execute(page)

        entry = find_review(result, "salary")

        check(
            "Reappearing field categorized correctly",
            entry.get("category") == "FIELD_REAPPEARED"
        )

        check(
            "Reappearing field restored",
            page.locator("#salary").count() == 1
        )

        check(
            "Reappearing field not overwritten",
            page.locator("#salary").count() == 1
            and page.locator("#salary").input_value() == ""
        )

        validate_report(result)
        page.close()

        # Scenario 3: Answered field definition changes

        print("\nTEST 3: CHANGED FIELD DEFINITION")

        page = browser.new_page()
        page.set_content(HTML)

        page.evaluate("""() => {

            document.getElementById("relocate").onchange = function() {

                document.querySelector(
                    'label[for="salary"]'
                ).textContent = "What is your minimum annual salary?";
            };
        }""")

        result = execute(page)

        entry = find_review(result, "salary")

        print("  Review entry:", entry)

        check(
            "Changed field reported",
            bool(entry)
        )

        check(
            "Changed field categorized correctly",
            entry.get("category") == "FIELD_CHANGED"
        )

        check(
            "Existing answer remains unchanged",
            page.locator("#salary").input_value() == "85000"
        )

        validate_report(result)
        page.close()

        # Scenario 4: Multiple review reasons

        print("\nTEST 4: MULTIPLE REVIEW REASONS")

        page = browser.new_page()
        page.set_content(HTML)

        page.evaluate("""() => {

            document.getElementById("relocate").onchange = function() {

                document.getElementById(
                    "salary"
                ).value = "";
            };
        }""")

        result = execute(page)

        entry = find_review(result, "salary")

        reasons = entry.get("reasons", [])
        categories = entry.get("categories", [])

        check(
            "Multiple distinct reasons preserved",
            len(reasons) >= 2
        )

        check(
            "Duplicate reasons prevented",
            len(reasons) == len(set(reasons))
        )

        check(
            "Duplicate categories prevented",
            len(categories) == len(set(categories))
        )

        check(
            "Primary reason preserved",
            bool(reasons)
            and entry.get("reason") == reasons[0]
        )

        check(
            "Cleared answer category preserved",
            "ANSWER_CLEARED" in categories
        )

        validate_report(result)
        page.close()

        # Scenario 5: History-based review decision

        print("\nTEST 5: PROCESSING HISTORY REVIEW")

        page = browser.new_page()
        page.set_content(HTML)

        from processing_history import ProcessingHistory

        original_can_process = ProcessingHistory.can_process

        def simulated_history_review(self, field):

            if field.get("id") == "relocate":

                return self.decision(
                    "REVIEW",
                    "Previously processed field changed"
                )

            return original_can_process(self, field)

        with patch.object(
            ProcessingHistory,
            "can_process",
            simulated_history_review
        ):

            result = execute(page)

        entry = find_review(result, "relocate")

        check(
            "History-based review captured",
            bool(entry)
        )

        check(
            "History-based category is correct",
            entry.get("category") == "FIELD_CHANGED"
        )

        check(
            "History-based reason preserved",
            entry.get("reason")
            == "Previously processed field changed"
        )

        check(
            "Blocked field not filled",
            page.locator("#relocate").input_value() == ""
        )

        validate_report(result)
        page.close()

        # Scenario 6: No manual review required

        print("\nTEST 6: EMPTY REVIEW REPORT")

        page = browser.new_page()
        page.set_content(HTML)

        result = execute(page)

        check(
            "Known field successfully filled",
            page.locator("#relocate").input_value() == "yes"
        )

        check(
            "Existing salary preserved",
            page.locator("#salary").input_value() == "85000"
        )

        check(
            "No manual review entries",
            result["manual_review"] == []
        )

        check(
            "Manual review count is zero",
            result["manual_review_count"] == 0
        )

        check(
            "Category dictionary is empty",
            result["manual_review_categories"] == {}
        )

        validate_report(result)
        page.close()

        browser.close()

    print("\n" + "=" * 65)
    print("MANUAL REVIEW EDGE-CASE TEST SUMMARY")
    print("=" * 65)
    print(f"Tests performed: {passed + failed}")
    print(f"Tests passed:    {passed}")
    print(f"Tests failed:    {failed}")
    print("=" * 65)

    raise SystemExit(1 if failed else 0)


if __name__ == "__main__":
    main()
