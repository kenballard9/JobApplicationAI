from copy import deepcopy

from playwright.sync_api import sync_playwright

from session_identity import SessionIdentityGuard

from conditional_dependency import evaluate_dependency

from test_parent_answer_verifier import (
    HTML,
    RADIO,
    DROPDOWN
)


def create_fields():

    radio = deepcopy(RADIO)

    radio.update({
        "document_order": 0,
        "actionable": True,
        "answered": False
    })

    dropdown = deepcopy(DROPDOWN)

    dropdown.update({
        "document_order": 1,
        "actionable": True,
        "answered": False
    })

    child = {
        "key": "followup",
        "id": "followup",
        "question": "If yes, provide details.",
        "form_index": 0,
        "document_order": 2,
        "tag": "textarea",
        "type": "textarea",
        "actionable": True,
        "answered": False,
        "options": []
    }

    return [radio, dropdown, child]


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
    print("CONDITIONAL DEPENDENCY INTEGRATION TESTS")
    print("=" * 60)

    with sync_playwright() as playwright:

        browser = playwright.chromium.launch(
            headless=True
        )

        page = browser.new_page()
        page.set_content(HTML)

        guard = SessionIdentityGuard(page)

        fields = create_fields()

        def evaluate(
            data=None,
            parent_key="experience_group"
        ):

            return evaluate_dependency(
                page,
                "followup",
                fields if data is None else data,
                guard,
                explicit_parent_key=parent_key
            )

        # Unanswered parent.

        result = evaluate()

        check("Unanswered parent deferred",
              result["action"], "DEFER")

        check("Deferred field not eligible",
              result["eligible_for_evaluation"], False)

        # Matching parent answer.

        page.locator(
            'input[value="yes"]'
        ).check()

        result = evaluate()

        check("Matching parent permits evaluation",
              result["action"], "EVALUATE")

        check("Matching condition eligible",
              result["eligible_for_evaluation"], True)

        check("Follow-up text extracted",
              result["followup_question"],
              "provide details.")

        check("Automatic filling remains disabled",
              result["automatic_fill_allowed"], False)

        # Opposite answer.

        page.locator(
            'input[value="no"]'
        ).check()

        result = evaluate()

        check("Opposite answer skips follow-up",
              result["action"], "SKIP")

        check("Skipped field not eligible",
              result["eligible_for_evaluation"], False)

        # Changed condition.

        modified = deepcopy(fields)

        modified[-1]["question"] = (
            "If no, provide details."
        )

        check("No condition evaluated correctly",
              evaluate(modified)["action"],
              "EVALUATE")

        # Other condition.

        page.locator(
            'input[value="other"]'
        ).check()

        modified[-1]["question"] = (
            "If other, provide details."
        )

        check("Other condition evaluated correctly",
              evaluate(modified)["action"],
              "EVALUATE")

        # Parent answer cleared.

        page.evaluate("""
            document.querySelectorAll(
                'input[type="radio"]'
            ).forEach(el => el.checked = false)
        """)

        check("Cleared parent deferred",
              evaluate()["action"], "DEFER")

        # Native dropdown parent.

        page.locator(
            "#sponsorship"
        ).select_option("yes")

        check("Dropdown dependency satisfied",
              evaluate(
                  parent_key="sponsorship"
              )["action"], "EVALUATE")

        page.locator(
            "#sponsorship"
        ).select_option("no")

        check("Dropdown dependency rejected",
              evaluate(
                  parent_key="sponsorship"
              )["action"], "SKIP")

        page.locator(
            "#sponsorship"
        ).select_option("")

        check("Unanswered dropdown deferred",
              evaluate(
                  parent_key="sponsorship"
              )["action"], "DEFER")

        # Unconfirmed relationships.

        check("Missing explicit relationship reviewed",
              evaluate(parent_key=None)["action"],
              "REVIEW")

        check("Unknown parent reviewed",
              evaluate(parent_key="missing")["action"],
              "REVIEW")

        check("Self-reference reviewed",
              evaluate(parent_key="followup")["action"],
              "REVIEW")

        # Child answer preservation.

        modified = deepcopy(fields)
        modified[-1]["answered"] = True

        check("Existing child answer preserved",
              evaluate(modified)["action"],
              "PRESERVE")

        modified = deepcopy(fields)
        modified[-1]["actionable"] = False

        check("Unavailable child skipped",
              evaluate(modified)["action"],
              "SKIP")

        modified = deepcopy(fields)
        modified[-1]["requires_manual_review"] = True

        check("Protected child reviewed",
              evaluate(modified)["action"],
              "REVIEW")

        # Conditional language safeguards.

        modified = deepcopy(fields)

        modified[-1]["question"] = (
            "If applicable, explain."
        )

        check("Ambiguous condition reviewed",
              evaluate(modified)["action"],
              "REVIEW")

        modified[-1]["question"] = (
            "If yes, provide consent."
        )

        check("Restricted follow-up reviewed",
              evaluate(modified)["action"],
              "REVIEW")

        modified[-1]["question"] = (
            "What is your desired salary?"
        )

        check("Standalone question recognized",
              evaluate(modified)["action"],
              "STANDALONE")

        # Invalid field metadata.

        check("Missing child reviewed",
              evaluate(fields[:-1])["action"],
              "REVIEW")

        check("Duplicate field identities reviewed",
              evaluate(fields + [fields[0]])["action"],
              "REVIEW")

        check("Invalid metadata reviewed",
              evaluate([None])["action"],
              "REVIEW")

        # Live parent changes.

        page.locator("legend").evaluate(
            'el => el.textContent = "Changed question"'
        )

        check("Changed parent question reviewed",
              evaluate()["action"],
              "REVIEW")

        page.locator("legend").evaluate(
            'el => el.textContent = "Do you have Power BI experience?"'
        )

        page.locator("fieldset").evaluate(
            'el => el.style.display = "none"'
        )

        check("Hidden parent reviewed",
              evaluate()["action"],
              "REVIEW")

        page.locator("fieldset").evaluate(
            'el => el.style.display = ""'
        )

        # Input and browser integrity.

        original = deepcopy(fields)

        page.locator(
            'input[value="yes"]'
        ).check()

        evaluate()

        check("Original metadata unchanged",
              fields, original)

        check("Parent selection preserved",
              page.locator(
                  'input[value="yes"]'
              ).is_checked(), True)

        check("Follow-up remains untouched",
              page.locator(
                  "#followup"
              ).input_value(), "")

        # Session protection.

        guard.invalidate("Test invalidation")

        check("Invalid session blocks evaluation",
              evaluate()["action"], "REVIEW")

        check("Invalid session cannot authorize filling",
              evaluate()["automatic_fill_allowed"],
              False)

        browser.close()

    print("\n" + "=" * 60)
    print(f"Tests performed: {passed + failed}")
    print(f"Tests passed:    {passed}")
    print(f"Tests failed:    {failed}")
    print("=" * 60)

    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
