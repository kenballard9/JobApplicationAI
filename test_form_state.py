from playwright.sync_api import sync_playwright

from form_state import (
    capture_form_state,
    compare_form_states,
    get_actionable_fields,
    get_unanswered_fields,
    get_required_unanswered_fields
)


TEST_HTML = """
<form id="application">

    <label for="sponsorship">
        Do you require visa sponsorship?
    </label>

    <select id="sponsorship" required>
        <option value="">Select</option>
        <option value="yes">Yes</option>
        <option value="no">No</option>
    </select>

    <div id="followup" hidden>

        <label for="explanation">
            Please explain your sponsorship requirements.
        </label>

        <textarea id="explanation"></textarea>

    </div>

    <label for="salary">
        Desired annual salary
    </label>

    <input id="salary" type="number">

    <label for="experience">
        Years of experience
    </label>

    <input id="experience" type="number" disabled>

    <label for="education">
        Highest degree
    </label>

    <input id="education" type="text" readonly>

    <input type="hidden" id="internal">
    <input type="password" id="password">
    <input type="file" id="resume">

    <button type="submit">Submit</button>

</form>

<script>

    document.getElementById("sponsorship")
        .addEventListener("change", event => {

            const show = event.target.value === "yes";

            document.getElementById("followup")
                .hidden = !show;

            document.getElementById("explanation")
                .required = show;
        });

</script>
"""


def find_field(state, field_id):

    matches = [
        field
        for field in state["fields"]
        if field["id"] == field_id
    ]

    if len(matches) != 1:

        raise ValueError(
            f"Expected one field: {field_id}"
        )

    return matches[0]


def main():

    passed = 0
    failed = 0

    def check(name, actual, expected):

        nonlocal passed, failed

        success = actual == expected

        if success:
            passed += 1
            status = "PASS"
        else:
            failed += 1
            status = "FAIL"

        print(f"\n{status}: {name}")
        print(f"Expected: {expected}")
        print(f"Actual:   {actual}")

    print("=" * 65)
    print("FORM STATE DETECTION TEST")
    print("=" * 65)

    with sync_playwright() as playwright:

        browser = playwright.chromium.launch(
            headless=True
        )

        page = browser.new_page()

        page.set_content(TEST_HTML)

        initial = capture_form_state(page)

        # INITIAL STATE

        check(
            "Total tracked fields",
            initial["field_count"], 5
        )

        check(
            "Visible fields",
            initial["visible_count"], 4
        )

        check(
            "Actionable fields",
            initial["actionable_count"], 2
        )

        check(
            "Initially answered fields",
            initial["answered_count"], 0
        )

        check(
            "Hidden follow-up detected",
            find_field(initial, "explanation")["visible"],
            False
        )

        check(
            "Disabled field detected",
            find_field(initial, "experience")["disabled"],
            True
        )

        check(
            "Readonly field detected",
            find_field(initial, "education")["readonly"],
            True
        )

        check(
            "Required field detected",
            find_field(initial, "sponsorship")["required"],
            True
        )

        check(
            "Unanswered actionable fields",
            len(get_unanswered_fields(initial)), 2
        )

        check(
            "Required unanswered fields",
            len(get_required_unanswered_fields(initial)), 1
        )

        check(
            "Actionable field helper",
            len(get_actionable_fields(initial)), 2
        )

        check(
            "Native dropdown options",
            len(find_field(
                initial, "sponsorship"
            )["options"]),
            3
        )

        # STABILITY

        unchanged = capture_form_state(page)

        check(
            "Unchanged fingerprint",
            unchanged["fingerprint"],
            initial["fingerprint"]
        )

        check(
            "No changes detected",
            compare_form_states(
                initial, unchanged
            )["has_changed"],
            False
        )

        # CONDITIONAL FIELD REVEALED

        page.locator("#sponsorship").select_option("yes")

        revealed = capture_form_state(page)

        changes = compare_form_states(
            initial, revealed
        )

        check(
            "Conditional change detected",
            changes["has_changed"], True
        )

        check(
            "Follow-up becomes visible",
            find_field(
                revealed, "explanation"
            )["visible"],
            True
        )

        check(
            "Follow-up becomes required",
            find_field(
                revealed, "explanation"
            )["required"],
            True
        )

        check(
            "Follow-up becomes actionable",
            find_field(
                revealed, "explanation"
            )["actionable"],
            True
        )

        check(
            "Sponsorship marked answered",
            find_field(
                revealed, "sponsorship"
            )["answered"],
            True
        )

        check(
            "Two changed fields",
            changes["changed_count"], 2
        )

        check(
            "No new DOM fields created",
            changes["added_count"], 0
        )

        check(
            "Fingerprint changes",
            revealed["fingerprint"]
            != initial["fingerprint"],
            True
        )

        # CONDITIONAL FIELD HIDDEN AGAIN

        page.locator("#sponsorship").select_option("no")

        hidden = capture_form_state(page)

        check(
            "Follow-up hidden again",
            find_field(
                hidden, "explanation"
            )["visible"],
            False
        )

        check(
            "Follow-up no longer required",
            find_field(
                hidden, "explanation"
            )["required"],
            False
        )

        check(
            "Follow-up no longer actionable",
            find_field(
                hidden, "explanation"
            )["actionable"],
            False
        )

        # ENABLED FIELD

        page.locator("#experience").evaluate(
            "el => el.disabled = false"
        )

        enabled = capture_form_state(page)

        check(
            "Previously disabled field enabled",
            find_field(
                enabled, "experience"
            )["disabled"],
            False
        )

        check(
            "Enabled field actionable",
            find_field(
                enabled, "experience"
            )["actionable"],
            True
        )

        # READONLY FIELD

        page.locator("#education").evaluate(
            "el => el.readOnly = false"
        )

        editable = capture_form_state(page)

        check(
            "Readonly status removed",
            find_field(
                editable, "education"
            )["readonly"],
            False
        )

        check(
            "Previously readonly field actionable",
            find_field(
                editable, "education"
            )["actionable"],
            True
        )

        # ANSWER STATE

        page.locator("#salary").fill("65000")

        answered = capture_form_state(page)

        check(
            "Salary field marked answered",
            find_field(
                answered, "salary"
            )["answered"],
            True
        )

        check(
            "Entered salary value not stored",
            "65000" in str(answered),
            False
        )

        page.locator("#salary").fill("")

        cleared = capture_form_state(page)

        check(
            "Cleared field marked unanswered",
            find_field(
                cleared, "salary"
            )["answered"],
            False
        )

        # DYNAMIC FIELD CREATION

        before_add = capture_form_state(page)

        page.evaluate("""
            () => {

                const label = document.createElement("label");

                label.htmlFor = "new_question";
                label.innerText = "Additional experience";

                const input = document.createElement("input");

                input.id = "new_question";
                input.type = "text";

                const form =
                    document.getElementById("application");

                form.appendChild(label);
                form.appendChild(input);
            }
        """)

        after_add = capture_form_state(page)

        added = compare_form_states(
            before_add, after_add
        )

        check(
            "New field detected",
            added["added_count"], 1
        )

        check(
            "New field identity",
            added["added"][0]["id"]
            if added["added"] else None,
            "new_question"
        )

        check(
            "New field actionable",
            find_field(
                after_add, "new_question"
            )["actionable"],
            True
        )

        # DYNAMIC FIELD REMOVAL

        page.locator("#new_question").evaluate(
            "el => el.remove()"
        )

        after_remove = capture_form_state(page)

        removed = compare_form_states(
            after_add, after_remove
        )

        check(
            "Removed field detected",
            removed["removed_count"], 1
        )

        check(
            "Removed field identity",
            removed["removed"][0]["id"]
            if removed["removed"] else None,
            "new_question"
        )

        # DROPDOWN OPTION CHANGES

        before_options = capture_form_state(page)

        page.locator("#sponsorship").evaluate("""
            el => {

                const option =
                    document.createElement("option");

                option.value = "unsure";
                option.text = "Unsure";

                el.appendChild(option);
            }
        """)

        after_options = capture_form_state(page)

        option_changes = compare_form_states(
            before_options, after_options
        )

        check(
            "Dropdown option change detected",
            option_changes["has_changed"],
            True
        )

        check(
            "New dropdown option captured",
            len(find_field(
                after_options, "sponsorship"
            )["options"]),
            4
        )

        check(
            "Dropdown changes identified",
            any(
                "options" in field["changes"]
                for field in option_changes["changed"]
            ),
            True
        )

        # LABEL CHANGES

        before_label = capture_form_state(page)

        page.locator(
            'label[for="salary"]'
        ).evaluate("""
            el => el.innerText =
                "Expected annual compensation"
        """)

        after_label = capture_form_state(page)

        label_changes = compare_form_states(
            before_label, after_label
        )

        check(
            "Question label change detected",
            any(
                "question" in field["changes"]
                for field in label_changes["changed"]
            ),
            True
        )

        check(
            "Field identity preserved after label change",
            find_field(before_label, "salary")["key"],
            find_field(after_label, "salary")["key"]
        )

        # FINAL STABILITY

        final_state = capture_form_state(page)

        check(
            "Final form stabilized",
            compare_form_states(
                after_label, final_state
            )["has_changed"],
            False
        )

        browser.close()

    print("\n" + "=" * 65)
    print("FORM STATE TEST SUMMARY")
    print("=" * 65)

    print(f"Tests performed: {passed + failed}")
    print(f"Tests passed:    {passed}")
    print(f"Tests failed:    {failed}")

    print("=" * 65)

    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
