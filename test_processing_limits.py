from playwright.sync_api import sync_playwright
from screening_executor import execute_screening
from test_screening_executor import PROFILE


def create_html(count):

    fields = []

    for index in range(count):

        fields.append(f"""
            <label for="salary_{index}">
                What is your desired annual salary?
            </label>
            <input id="salary_{index}" type="number">
        """)

    return (
        '<form id="application">'
        + "".join(fields)
        + "</form>"
    )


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

    def validate_reporting(result):

        check(
            "Candidate reporting verified",
            result["candidate_reporting_verified"] is True
        )

        check(
            "Remaining count matches entries",
            result["remaining_candidate_count"]
            == len(result["remaining_candidates"])
        )

        check(
            "Deferred count matches entries",
            result["limit_deferred_count"]
            == len(result["limit_deferred_fields"])
        )

        keys = [
            item["field_key"]
            for item in result["remaining_candidates"]
        ]

        check(
            "No duplicate candidate fields",
            len(keys) == len(set(keys))
        )

        check(
            "Deferred fields are remaining candidates",
            all(
                item["field_key"] in keys
                for item in result["limit_deferred_fields"]
            )
        )

    print("=" * 65)
    print("PROCESSING LIMIT BOUNDARY TESTS")
    print("=" * 65)

    with sync_playwright() as playwright:

        browser = playwright.chromium.launch(
            headless=True
        )

        scenarios = [
            (
                "BELOW LIMIT",
                2, 3, True,
                "STABILIZED", 2, 0, False
            ),
            (
                "EXACT LIMIT",
                3, 3, True,
                "STABILIZED", 3, 0, True
            ),
            (
                "ABOVE LIMIT",
                4, 3, True,
                "MAX_ATTEMPTS_REACHED", 3, 1, True
            ),
            (
                "NO FIELDS",
                0, 3, True,
                "STABILIZED", 0, 0, False
            ),
            (
                "DRY RUN EXACT LIMIT",
                3, 3, False,
                "STABILIZED", 3, 0, True
            ),
            (
                "DRY RUN ABOVE LIMIT",
                4, 3, False,
                "MAX_ATTEMPTS_REACHED", 3, 1, True
            )
        ]

        for (
            name,
            field_count,
            max_attempts,
            auto_fill,
            expected_status,
            expected_attempts,
            expected_deferred,
            expected_exhausted
        ) in scenarios:

            print(f"\nTEST: {name}")

            page = browser.new_page()
            page.set_content(create_html(field_count))

            result = execute_screening(
                page,
                PROFILE,
                auto_fill=auto_fill,
                scan_delay_ms=0,
                max_attempts=max_attempts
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
                "Correct budget exhaustion status",
                result["attempt_budget_exhausted"]
                == expected_exhausted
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
                "Correct successful fill count",
                result["filled_count"]
                == (
                    expected_attempts
                    if auto_fill else 0
                )
            )

            check(
                "Correct dry-run answer count",
                result["answer_found_count"]
                == (
                    0 if auto_fill
                    else expected_attempts
                )
            )

            filled_inputs = sum(
                bool(
                    page.locator(
                        f"#salary_{index}"
                    ).input_value()
                )
                for index in range(field_count)
            )

            check(
                "Actual browser writes are correct",
                filled_inputs
                == (
                    expected_attempts
                    if auto_fill else 0
                )
            )

            validate_reporting(result)

            page.close()

        print("\nTEST: SCAN LIMIT")

        page = browser.new_page()
        page.set_content(create_html(3))

        result = execute_screening(
            page,
            PROFILE,
            auto_fill=True,
            max_scans=1,
            stable_scans=1,
            scan_delay_ms=0
        )

        check(
            "Scan limit detected",
            result["status"] == "MAX_SCANS_REACHED"
        )

        check(
            "Candidate reporting not verified",
            result["candidate_reporting_verified"] is False
        )

        check(
            "Remaining count is unknown",
            result["remaining_candidate_count"] is None
        )

        check(
            "Deferred count is unknown",
            result["limit_deferred_count"] is None
        )

        check(
            "Remaining candidates are unknown",
            result["remaining_candidates"] is None
        )

        check(
            "Deferred fields are unknown",
            result["limit_deferred_fields"] is None
        )

        page.close()

        print("\nTEST: CLOSED PAGE")

        page = browser.new_page()
        page.close()

        result = execute_screening(
            page,
            PROFILE
        )

        check(
            "Closed page detected",
            result["status"] == "PAGE_CLOSED"
        )

        check(
            "Candidate reporting not verified",
            result["candidate_reporting_verified"] is False
        )

        check(
            "Remaining count is unknown",
            result["remaining_candidate_count"] is None
        )

        check(
            "Deferred count is unknown",
            result["limit_deferred_count"] is None
        )

        check(
            "Attempt budget not exhausted",
            result["attempt_budget_exhausted"] is False
        )

        browser.close()

    print("\n" + "=" * 65)
    print("PROCESSING LIMIT BOUNDARY TEST SUMMARY")
    print("=" * 65)
    print(f"Tests performed: {passed + failed}")
    print(f"Tests passed:    {passed}")
    print(f"Tests failed:    {failed}")
    print("=" * 65)

    raise SystemExit(1 if failed else 0)


if __name__ == "__main__":
    main()
