from playwright.sync_api import sync_playwright

from radio_group_handler import capture_logical_form_state

from processing_history import ProcessingHistory

from form_state import (
    compare_form_states,
    get_required_unanswered_fields
)


passed = 0
failed = 0


HTML = """
<!DOCTYPE html>
<html>
<head>
    <title>Radio Group Browser Test</title>
</head>
<body>

<form id="application">

    <fieldset>
        <legend>Are you authorized to work?</legend>

        <label>
            <input type="radio" id="auth_yes"
                   name="authorization" value="yes" required>
            Yes
        </label>

        <label>
            <input type="radio" id="auth_no"
                   name="authorization" value="no" required>
            No
        </label>
    </fieldset>

    <fieldset>
        <legend>Do you require sponsorship?</legend>

        <label>
            <input type="radio" id="sponsor_yes"
                   name="sponsorship" value="yes">
            Yes
        </label>

        <label>
            <input type="radio" id="sponsor_no"
                   name="sponsorship" value="no" checked>
            No
        </label>
    </fieldset>

    <fieldset>
        <legend>Are you willing to relocate?</legend>

        <label>
            <input type="radio" id="relocate_yes"
                   name="relocation" value="yes" checked disabled>
            Yes
        </label>

        <label>
            <input type="radio" id="relocate_no"
                   name="relocation" value="no">
            No
        </label>
    </fieldset>

    <fieldset>
        <legend>Are you willing to travel?</legend>

        <label style="display:none">
            <input type="radio" id="travel_yes"
                   name="travel" value="yes" checked>
            Yes
        </label>

        <label>
            <input type="radio" id="travel_no"
                   name="travel" value="no">
            No
        </label>
    </fieldset>

    <fieldset>
        <legend>Duplicate option test</legend>

        <label>
            <input type="radio" name="duplicate" value="1">
            Yes
        </label>

        <label>
            <input type="radio" name="duplicate" value="2">
            Yes
        </label>
    </fieldset>

    <fieldset>
        <legend>Incomplete group</legend>

        <label>
            <input type="radio" name="incomplete" value="yes">
            Yes
        </label>
    </fieldset>

    <fieldset>
        <legend>Unnamed radio</legend>

        <label>
            <input type="radio" id="unnamed" value="yes">
            Yes
        </label>
    </fieldset>

    <label for="salary">Desired annual salary</label>
    <input type="number" id="salary" name="salary">

</form>

<form id="second_application">

    <fieldset>
        <legend>Second authorization question</legend>

        <label>
            <input type="radio" name="authorization" value="yes">
            Yes
        </label>

        <label>
            <input type="radio" name="authorization" value="no">
            No
        </label>
    </fieldset>

</form>

</body>
</html>
"""


def check(description, actual, expected):

    global passed, failed

    if actual == expected:
        passed += 1
        print(f"[PASS] {description}")
    else:
        failed += 1
        print(f"[FAIL] {description}")
        print(f"  Expected: {expected}")
        print(f"  Actual:   {actual}")


def get_group(state, name, form_index=0):

    matches = [
        field
        for field in state["fields"]
        if field.get("name") == name
        and field.get("form_index") == form_index
        and field.get("is_radio_group")
    ]

    if len(matches) != 1:
        raise RuntimeError(
            f"Expected one group: {name}, form {form_index}"
        )

    return matches[0]


def main():

    print("=" * 60)
    print("RADIO GROUP BROWSER TESTS")
    print("=" * 60)

    with sync_playwright() as playwright:

        browser = playwright.chromium.launch(
            headless=True
        )

        page = browser.new_page()
        page.set_content(HTML)

        initial = capture_logical_form_state(page)

        auth = get_group(initial, "authorization")
        sponsor = get_group(initial, "sponsorship")
        relocate = get_group(initial, "relocation")
        travel = get_group(initial, "travel")
        duplicate = get_group(initial, "duplicate")
        incomplete = get_group(initial, "incomplete")

        # Initial browser detection

        check("Seven named radio groups",
              initial["radio_group_count"], 7)

        check("Nine logical fields",
              initial["field_count"], 9)

        check("Authorization initially unanswered",
              auth["answered"], False)

        check("Authorization actionable",
              auth["actionable"], True)

        check("Authorization required",
              auth["required"], True)

        check("Two authorization options",
              len(auth["options"]), 2)

        check("Required unanswered group counted once",
              len(get_required_unanswered_fields(initial)), 1)

        # Existing browser selections

        check("Sponsorship already answered",
              sponsor["answered"], True)

        check("Sponsorship selected No",
              sponsor["selected_option"], "No")

        check("Disabled selection detected",
              relocate["answered"], True)

        check("Disabled group blocked",
              relocate["actionable"], False)

        check("Hidden selection detected",
              travel["answered"], True)

        check("Hidden group blocked",
              travel["actionable"], False)

        # Ambiguous controls

        check("Duplicate options blocked",
              duplicate["actionable"], False)

        check("Duplicate options require review",
              duplicate["requires_manual_review"], True)

        check("Incomplete group blocked",
              incomplete["actionable"], False)

        unnamed = next(
            field for field in initial["fields"]
            if field.get("id") == "unnamed"
        )

        check("Unnamed radio blocked",
              unnamed["actionable"], False)

        # Separate forms

        second_auth = get_group(
            initial, "authorization", 1
        )

        check("Same name in separate forms",
              auth["key"] != second_auth["key"], True)

        # Non-radio control

        salary = next(
            field for field in initial["fields"]
            if field.get("id") == "salary"
        )

        check("Salary field preserved",
              salary["type"], "number")

        check("Salary field actionable",
              salary["actionable"], True)

        # Processing queue

        history = ProcessingHistory()
        queue = history.build_queue(initial)

        check("Prefilled sponsorship excluded",
              sponsor["key"] not in [
                  field["key"] for field in queue
              ], True)

        check("Authorization included in queue",
              auth["key"] in [
                  field["key"] for field in queue
              ], True)

        check("Authorization attempt reserved",
              history.reserve_attempt(auth)["allowed"], True)

        # Simulate successful selection

        page.locator("#auth_yes").check()

        selected_state = capture_logical_form_state(page)
        selected_auth = get_group(
            selected_state, "authorization"
        )

        check("Browser selection detected",
              selected_auth["answered"], True)

        check("Browser selected Yes",
              selected_auth["selected_option"], "Yes")

        check("Identity unchanged after selection",
              selected_auth["key"], auth["key"])

        differences = compare_form_states(
            initial, selected_state
        )

        check("Selection changed one logical field",
              differences["changed_count"], 1)

        check("No new field after selection",
              differences["added_count"], 0)

        check("No removed field after selection",
              differences["removed_count"], 0)

        history.record_outcome(
            auth["key"], "FILLED"
        )

        check("Completed answer preserved",
              history.can_process(selected_auth)["action"],
              "PRESERVE")

        # Simulate website recreating element IDs

        page.locator("#auth_yes").evaluate(
            "el => el.id = 'new_auth_yes'"
        )

        page.locator("#auth_no").evaluate(
            "el => el.id = 'new_auth_no'"
        )

        renamed_state = capture_logical_form_state(page)

        renamed_auth = get_group(
            renamed_state, "authorization"
        )

        check("Identity survives changed IDs",
              renamed_auth["key"], auth["key"])

        check("Answer survives changed IDs",
              renamed_auth["selected_option"], "Yes")

        # Simulate a website clearing an answer

        page.locator("#new_auth_yes").evaluate(
            "el => el.checked = false"
        )

        cleared_state = capture_logical_form_state(page)

        cleared_auth = get_group(
            cleared_state, "authorization"
        )

        check("Cleared answer detected",
              cleared_auth["answered"], False)

        check("Cleared answer requires review",
              history.can_process(cleared_auth)["action"],
              "REVIEW")

        # Previously existing answer protection

        page.locator("#sponsor_no").evaluate(
            "el => el.checked = false"
        )

        cleared_sponsor = get_group(
            capture_logical_form_state(page),
            "sponsorship"
        )

        check("Prefilled answer clearing detected",
              cleared_sponsor["answered"], False)

        check("Prefilled answer remains protected",
              history.can_process(cleared_sponsor)["action"],
              "REVIEW")

        check("Only one automatic attempt recorded",
              history.get_summary()["total_attempts"], 1)

        browser.close()

    print("\n" + "=" * 60)
    print(f"Tests performed: {passed + failed}")
    print(f"Tests passed:    {passed}")
    print(f"Tests failed:    {failed}")
    print("=" * 60)

    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
