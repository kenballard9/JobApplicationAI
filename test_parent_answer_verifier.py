from copy import deepcopy

from playwright.sync_api import sync_playwright

from session_identity import SessionIdentityGuard
from parent_answer_verifier import verify_parent_answer


HTML = """
<!DOCTYPE html>
<html>
<body>

<form id="application">

    <fieldset>
        <legend>Do you have Power BI experience?</legend>

        <label>
            <input type="radio" name="experience" value="yes">
            Yes
        </label>

        <label>
            <input type="radio" name="experience" value="no">
            No
        </label>

        <label>
            <input type="radio" name="experience" value="other">
            Other
        </label>
    </fieldset>

    <label for="sponsorship">
        Do you require sponsorship?
    </label>

    <select id="sponsorship" name="sponsorship">
        <option value="">Please select</option>
        <option value="yes">Yes</option>
        <option value="no">No</option>
    </select>

    <label for="followup">If yes, provide details.</label>
    <textarea id="followup"></textarea>

</form>

</body>
</html>
"""


RADIO = {
    "key": "experience_group",
    "question": "Do you have Power BI experience?",
    "form_index": 0,
    "name": "experience",
    "type": "radio",
    "tag": "input",
    "is_radio_group": True,
    "options": ["Yes", "No", "Other"]
}


DROPDOWN = {
    "key": "sponsorship",
    "question": "Do you require sponsorship?",
    "form_index": 0,
    "id": "sponsorship",
    "name": "sponsorship",
    "type": "select-one",
    "tag": "select",
    "options": ["Yes", "No"]
}


def relationship(parent, expected="Yes"):

    return {
        "status": "PARENT_IDENTIFIED",
        "parent_key": parent["key"],
        "expected_parent_answer": expected
    }


def main():

    passed = 0
    failed = 0

    def check(description, actual, expected):

        nonlocal passed, failed

        if actual == expected:

            passed += 1
            print(f"[PASS] {description}")

        else:

            failed += 1
            print(f"[FAIL] {description}")
            print(f"  Expected: {expected}")
            print(f"  Actual:   {actual}")

    print("=" * 60)
    print("PARENT ANSWER VERIFICATION TESTS")
    print("=" * 60)

    with sync_playwright() as playwright:

        browser = playwright.chromium.launch(
            headless=True
        )

        page = browser.new_page()

        page.set_content(HTML)

        guard = SessionIdentityGuard(page)

        def verify(parent=RADIO, expected="Yes"):

            return verify_parent_answer(
                page,
                parent,
                relationship(parent, expected),
                guard
            )

        # Unanswered radio group

        result = verify()

        check("Unanswered radio group detected",
              result["status"], "UNANSWERED")

        check("Unanswered group not eligible",
              result["eligible_for_evaluation"], False)

        # Actual Yes selection

        page.locator(
            'input[value="yes"]'
        ).check()

        result = verify()

        check("Radio Yes matches condition",
              result["status"], "MATCH")

        check("Actual radio answer retrieved",
              result["actual_parent_answer"], "Yes")

        check("Matching condition eligible",
              result["eligible_for_evaluation"], True)

        check("Matching condition cannot authorize filling",
              result["automatic_fill_allowed"], False)

        # Actual No selection

        page.locator(
            'input[value="no"]'
        ).check()

        result = verify()

        check("Changed radio answer detected",
              result["actual_parent_answer"], "No")

        check("Opposite answer rejected",
              result["status"], "MISMATCH")

        check("Opposite answer not eligible",
              result["eligible_for_evaluation"], False)

        check("No condition supported",
              verify(expected="No")["status"], "MATCH")

        # Other selection

        page.locator(
            'input[value="other"]'
        ).check()

        check("Other condition supported",
              verify(expected="Other")["status"], "MATCH")

        check("Other does not satisfy Yes",
              verify()["status"], "MISMATCH")

        # Cleared radio answer

        page.evaluate("""
            document.querySelectorAll(
                'input[type="radio"]'
            ).forEach(el => el.checked = false)
        """)

        check("Cleared radio answer detected",
              verify()["status"], "UNANSWERED")

        # Native dropdown

        check("Dropdown placeholder is unanswered",
              verify(DROPDOWN)["status"], "UNANSWERED")

        page.locator("#sponsorship").select_option("yes")

        check("Dropdown Yes verified",
              verify(DROPDOWN)["status"], "MATCH")

        page.locator("#sponsorship").select_option("no")

        check("Dropdown changed answer detected",
              verify(DROPDOWN)["actual_parent_answer"], "No")

        check("Dropdown mismatch detected",
              verify(DROPDOWN)["status"], "MISMATCH")

        check("Dropdown No condition verified",
              verify(DROPDOWN, "No")["status"], "MATCH")

        page.locator("#sponsorship").select_option("")

        check("Cleared dropdown detected",
              verify(DROPDOWN)["status"], "UNANSWERED")

        # Relationship safeguards

        invalid = relationship(RADIO)
        invalid["status"] = "CANDIDATE_FOUND"

        check("Unconfirmed relationship rejected",
              verify_parent_answer(
                  page, RADIO, invalid, guard
              )["status"], "MANUAL_REVIEW")

        invalid = relationship(RADIO)
        invalid["parent_key"] = "incorrect"

        check("Incorrect parent identity rejected",
              verify_parent_answer(
                  page, RADIO, invalid, guard
              )["status"], "MANUAL_REVIEW")

        check("Unsupported condition rejected",
              verify(expected="Maybe")["status"],
              "MANUAL_REVIEW")

        # Changed question

        page.locator("legend").evaluate(
            'el => el.textContent = "Do you have SQL experience?"'
        )

        check("Changed parent question rejected",
              verify()["status"], "MANUAL_REVIEW")

        page.locator("legend").evaluate(
            'el => el.textContent = "Do you have Power BI experience?"'
        )

        # Changed options

        page.locator("#sponsorship").evaluate("""
            el => {
                el.options[1].text = "Maybe";
            }
        """)

        check("Changed dropdown options rejected",
              verify(DROPDOWN)["status"], "MANUAL_REVIEW")

        page.locator("#sponsorship").evaluate("""
            el => {
                el.options[1].text = "Yes";
            }
        """)

        # Unavailable controls

        page.locator("#sponsorship").evaluate(
            "el => el.disabled = true"
        )

        check("Disabled dropdown rejected",
              verify(DROPDOWN)["status"], "MANUAL_REVIEW")

        page.locator("#sponsorship").evaluate(
            "el => el.disabled = false"
        )

        page.locator("fieldset").evaluate(
            'el => el.style.display = "none"'
        )

        check("Hidden radio group rejected",
              verify()["status"], "MANUAL_REVIEW")

        page.locator("fieldset").evaluate(
            'el => el.style.display = ""'
        )

        # Unsupported control

        unsupported = deepcopy(DROPDOWN)
        unsupported["tag"] = "input"
        unsupported["type"] = "text"

        check("Unsupported control rejected",
              verify(unsupported)["status"], "MANUAL_REVIEW")

        # Preserve browser and metadata integrity

        original = deepcopy(RADIO)

        page.locator(
            'input[value="yes"]'
        ).check()

        verify()

        check("Original parent metadata unchanged",
              RADIO, original)

        check("Radio answer preserved",
              page.locator(
                  'input[value="yes"]'
              ).is_checked(), True)

        check("Follow-up remains untouched",
              page.locator("#followup").input_value(), "")

        # Session invalidation

        guard.invalidate("Test invalidation")

        check("Invalidated session blocks verification",
              verify()["status"], "MANUAL_REVIEW")

        browser.close()

    print("\\n" + "=" * 60)
    print(f"Tests performed: {passed + failed}")
    print(f"Tests passed:    {passed}")
    print(f"Tests failed:    {failed}")
    print("=" * 60)

    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
