from playwright.sync_api import sync_playwright
from session_identity import SessionIdentityGuard
from radio_group_handler import capture_logical_form_state
from targeted_screening import process_targeted_field


PROFILE = {
    "screening_answers": {
        "desired_salary": 65000,
        "willing_to_relocate": "Yes",
        "notice_period": "Immediately",
        "time_zone": "Eastern Time"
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
        <option value="">Select</option>
        <option value="yes">Yes</option>
        <option value="no">No</option>
    </select>

    <label for="notice">
        What is your notice period?
    </label>
    <textarea id="notice"></textarea>

    <label for="timezone">
        What is your time zone?
    </label>
    <input id="timezone" type="text">

    <label for="existing">
        What is your desired annual salary?
    </label>
    <input id="existing" value="85000">

    <label for="conditional">
        If yes, provide details.
    </label>
    <textarea id="conditional"></textarea>

    <label for="unknown">
        How many years of Kubernetes experience do you have?
    </label>
    <input id="unknown" type="text">

    <label for="disabled">
        What is your desired annual salary?
    </label>
    <input id="disabled" disabled>

    <label for="hidden">
        What is your desired annual salary?
    </label>
    <input id="hidden" style="display:none">

    <label for="readonly">
        What is your desired annual salary?
    </label>
    <input id="readonly" readonly>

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

        page = browser.new_page()
        page.set_content(HTML)

        guard = SessionIdentityGuard(page)

        def process(control_id, auto_fill=True):

            state = capture_logical_form_state(page)

            matches = [
                field for field in state["fields"]
                if field.get("id") == control_id
            ]

            if len(matches) != 1:
                raise RuntimeError(
                    f"Cannot identify {control_id}"
                )

            result = process_targeted_field(
                page,
                PROFILE,
                matches[0]["key"],
                guard,
                auto_fill=auto_fill
            )

            print(
                f"  {control_id}: "
                f"{result['status']} - "
                f"{result['reason']}"
            )

            return result

        def value(control_id):
            return page.locator(
                "#" + control_id
            ).input_value()

        print("=" * 65)
        print("TARGETED NATIVE AUTOFILL TESTS")
        print("=" * 65)

        result = process("salary", auto_fill=False)

        check(
            "Dry run retrieves answer",
            result["status"] == "ANSWER_FOUND"
        )

        check(
            "Dry run does not modify field",
            value("salary") == ""
        )

        result = process("salary")

        check(
            "Number field reports filled",
            result["status"] == "FILLED"
        )

        check(
            "Number field contains correct salary",
            value("salary") == "65000"
        )

        check(
            "Unrelated dropdown remains untouched",
            value("relocate") == ""
        )

        result = process("relocate")

        check(
            "Native dropdown reports filled",
            result["status"] == "FILLED"
        )

        check(
            "Correct dropdown option selected",
            value("relocate") == "yes"
        )

        result = process("notice")

        check(
            "Textarea reports filled",
            result["status"] == "FILLED"
        )

        check(
            "Textarea contains correct answer",
            value("notice") == "Immediately"
        )

        result = process("timezone")

        check(
            "Text input reports filled",
            result["status"] == "FILLED"
        )

        check(
            "Text input contains correct answer",
            value("timezone") == "Eastern Time"
        )

        result = process("existing")

        check(
            "Existing answer recognized",
            result["status"] == "PRESERVED"
        )

        check(
            "Existing salary remains unchanged",
            value("existing") == "85000"
        )

        result = process("salary")

        check(
            "Repeated processing preserves answer",
            result["status"] == "PRESERVED"
        )

        result = process("conditional")

        check(
            "Conditional question requires review",
            result["status"] == "MANUAL_REVIEW"
        )

        check(
            "Conditional question remains empty",
            value("conditional") == ""
        )

        result = process("unknown")

        check(
            "Unknown question not filled",
            result["status"] == "NO_ANSWER"
        )

        check(
            "Unknown question remains empty",
            value("unknown") == ""
        )

        for control_id in (
            "disabled", "hidden", "readonly"
        ):

            result = process(control_id)

            check(
                f"{control_id} control protected",
                result["status"] == "SKIPPED"
                and value(control_id) == ""
            )

        result = process_targeted_field(
            page,
            PROFILE,
            "nonexistent-field-key",
            guard,
            auto_fill=True
        )

        check(
            "Invalid field identity rejected",
            result["status"] == "MANUAL_REVIEW"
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
