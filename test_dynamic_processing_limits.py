from playwright.sync_api import sync_playwright
from screening_executor import execute_screening
from test_screening_executor import PROFILE


HTML = """
<form id="application">

    <label for="relocate">
        Are you willing to relocate?
    </label>

    <select id="relocate">
        <option value="">Select...</option>
        <option value="yes">Yes</option>
        <option value="no">No</option>
    </select>

    <div id="salary_container" hidden>
        <label for="salary">
            What is your desired annual salary?
        </label>
        <input id="salary" type="number">
    </div>

    <div id="timezone_container" hidden>
        <label for="timezone">
            What is your time zone?
        </label>
        <input id="timezone">
    </div>

    <label for="existing">
        What is your desired annual salary?
    </label>
    <input id="existing" value="85000">

</form>

<script>

document.getElementById("relocate")
    .addEventListener("change", function () {

        if (this.value === "yes") {
            document.getElementById(
                "salary_container"
            ).hidden = false;
        }

    });

document.getElementById("salary")
    .addEventListener("change", function () {

        if (this.value !== "") {
            document.getElementById(
                "timezone_container"
            ).hidden = false;
        }

    });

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

    print("=" * 65)
    print("DYNAMIC PROCESSING LIMIT TESTS")
    print("=" * 65)

    with sync_playwright() as playwright:

        browser = playwright.chromium.launch(
            headless=True
        )

        scenarios = [
            (
                "LIMIT BEFORE FIRST REVEALED FIELD",
                1,
                "MAX_ATTEMPTS_REACHED",
                1,
                1,
                "",
                ""
            ),
            (
                "LIMIT BEFORE SECOND REVEALED FIELD",
                2,
                "MAX_ATTEMPTS_REACHED",
                2,
                1,
                "65000",
                ""
            ),
            (
                "EXACT DYNAMIC LIMIT",
                3,
                "STABILIZED",
                3,
                0,
                "65000",
                "Eastern Time"
            ),
            (
                "SUFFICIENT DYNAMIC BUDGET",
                4,
                "STABILIZED",
                3,
                0,
                "65000",
                "Eastern Time"
            )
        ]

        for (
            name,
            limit,
            expected_status,
            expected_attempts,
            expected_deferred,
            expected_salary,
            expected_timezone
        ) in scenarios:

            print(f"\nTEST: {name}")

            page = browser.new_page()
            page.set_content(HTML)

            result = execute_screening(
                page,
                PROFILE,
                auto_fill=True,
                max_attempts=limit,
                scan_delay_ms=100,
                stable_scans=3
            )

            check(
                "Correct execution status",
                result["status"] == expected_status
            )

            check(
                "Correct attempt count",
                result["history"]["total_attempts"]
                == expected_attempts
            )

            check(
                "Correct successful fill count",
                result["filled_count"]
                == expected_attempts
            )

            check(
                "Correct deferred count",
                result["limit_deferred_count"]
                == expected_deferred
            )

            check(
                "Correct remaining candidate count",
                result["remaining_candidate_count"]
                == expected_deferred
            )

            check(
                "Relocation answer preserved",
                page.locator("#relocate").input_value()
                == "yes"
            )

            check(
                "Correct salary value",
                page.locator("#salary").input_value()
                == expected_salary
            )

            check(
                "Correct time zone value",
                page.locator("#timezone").input_value()
                == expected_timezone
            )

            check(
                "Existing answer preserved",
                page.locator("#existing").input_value()
                == "85000"
            )

            check(
                "Candidate reporting verified",
                result["candidate_reporting_verified"]
                is True
            )

            check(
                "Correct budget exhaustion status",
                result["attempt_budget_exhausted"]
                == (expected_attempts == limit)
            )

            keys = [
                item["field_key"]
                for item in result["results"]
            ]

            check(
                "No duplicate processing attempts",
                len(keys) == len(set(keys))
            )

            expected_questions = {
                1: [
                    "What is your desired annual salary?"
                ],
                2: [
                    "What is your time zone?"
                ]
            }.get(limit, [])

            deferred_questions = [
                item["question"]
                for item in result["limit_deferred_fields"]
            ]

            check(
                "Correct deferred question identified",
                deferred_questions == expected_questions
            )

            page.close()

        browser.close()

    print("\n" + "=" * 65)
    print("DYNAMIC PROCESSING LIMIT TEST SUMMARY")
    print("=" * 65)
    print(f"Tests performed: {passed + failed}")
    print(f"Tests passed:    {passed}")
    print(f"Tests failed:    {failed}")
    print("=" * 65)

    raise SystemExit(1 if failed else 0)


if __name__ == "__main__":
    main()
