from playwright.sync_api import sync_playwright
from screening_executor import execute_screening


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

    <select id="relocate" onchange="revealFields()">
        <option value="">Select...</option>
        <option value="yes">Yes</option>
        <option value="no">No</option>
    </select>

    <div id="followup" hidden>

        <label for="salary">
            What is your desired annual salary?
        </label>

        <input id="salary" type="number">

        <label for="conditional">
            If yes, provide details.
        </label>

        <textarea id="conditional"></textarea>

    </div>

    <label for="existing">
        What is your desired annual salary?
    </label>

    <input id="existing" value="85000">

    <div id="dynamic_fields"></div>

</form>

<script>

    function revealFields() {

        const relocate = document.getElementById("relocate");

        if (relocate.value !== "yes") {
            return;
        }

        document.getElementById("followup").hidden = false;

        if (!document.getElementById("timezone")) {

            document.getElementById(
                "dynamic_fields"
            ).innerHTML = `
                <label for="timezone">
                    What is your time zone?
                </label>
                <input id="timezone">
            `;
        }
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

    with sync_playwright() as playwright:

        browser = playwright.chromium.launch(
            headless=True
        )

        page = browser.new_page()
        page.set_content(HTML)

        print("=" * 65)
        print("DYNAMIC SCREENING EXECUTOR TESTS")
        print("=" * 65)

        check(
            "Follow-up initially hidden",
            not page.locator("#salary").is_visible()
        )

        check(
            "Dynamic field initially absent",
            page.locator("#timezone").count() == 0
        )

        result = execute_screening(
            page,
            PROFILE,
            auto_fill=True,
            scan_delay_ms=100
        )

        print("\nEXECUTOR STATUS:", result["status"])
        print("Scans:", result["scan_count"])
        print("Fields filled:", result["filled_count"])

        for item in result["results"]:
            print(
                f"  {item['status']}: "
                f"{item['question']}"
            )

        check(
            "Executor stabilizes",
            result["status"] == "STABILIZED"
        )

        check(
            "Three fields filled",
            result["filled_count"] == 3
        )

        check(
            "Parent dropdown answered",
            page.locator("#relocate").input_value()
            == "yes"
        )

        check(
            "Follow-up becomes visible",
            page.locator("#salary").is_visible()
        )

        check(
            "Newly visible salary answered",
            page.locator("#salary").input_value()
            == "65000"
        )

        check(
            "Dynamic field created",
            page.locator("#timezone").count() == 1
        )

        check(
            "Dynamic field answered",
            page.locator("#timezone").input_value()
            == "Eastern Time"
        )

        check(
            "Conditional question remains empty",
            page.locator("#conditional").input_value()
            == ""
        )

        check(
            "Conditional question reported for review",
            any(
                "If yes" in item["question"]
                for item in result["manual_review"]
            )
        )

        check(
            "Existing answer preserved",
            page.locator("#existing").input_value()
            == "85000"
        )

        keys = [
            item["field_key"]
            for item in result["results"]
        ]

        check(
            "No duplicate processing",
            len(keys) == len(set(keys))
        )

        repeated = execute_screening(
            page,
            PROFILE,
            auto_fill=True,
            scan_delay_ms=100
        )

        check(
            "Repeated execution stabilizes",
            repeated["status"] == "STABILIZED"
        )

        check(
            "Repeated execution fills nothing",
            repeated["filled_count"] == 0
        )

        check(
            "Dynamic answer preserved",
            page.locator("#timezone").input_value()
            == "Eastern Time"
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
