from playwright.sync_api import sync_playwright

from session_identity import SessionIdentityGuard
from radio_group_handler import capture_logical_form_state
from targeted_screening import process_targeted_field


PROFILE = {
    "screening_answers": {
        "willing_to_relocate": "Yes",
        "requires_sponsorship": False,
        "work_arrangement": "Remote"
    }
}


def create_form(
    question,
    options,
    selected=None,
    disabled=None,
    hidden=None
):
    html = '<form id="application"><fieldset>'
    html += f"<legend>{question}</legend>"

    for index, option in enumerate(options):

        attributes = ""

        if index == selected:
            attributes += " checked"

        if index == disabled:
            attributes += " disabled"

        if index == hidden:
            attributes += ' style="display:none"'

        html += (
            f'<input type="radio" '
            f'id="option{index}" '
            f'name="answer" '
            f'value="{index}"'
            f'{attributes}>'
            f'<label for="option{index}">'
            f'{option}</label>'
        )

    html += "</fieldset></form>"

    return html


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

        def run_case(
            question,
            options,
            selected=None,
            disabled=None,
            hidden=None,
            auto_fill=True
        ):

            page = browser.new_page()

            page.set_content(
                create_form(
                    question,
                    options,
                    selected,
                    disabled,
                    hidden
                )
            )

            guard = SessionIdentityGuard(page)

            state = capture_logical_form_state(page)

            groups = [
                field for field in state["fields"]
                if field.get("is_radio_group")
            ]

            if len(groups) != 1:
                raise RuntimeError(
                    "Expected one logical radio group"
                )

            key = groups[0]["key"]

            result = process_targeted_field(
                page,
                PROFILE,
                key,
                guard,
                auto_fill=auto_fill
            )

            checked = page.locator(
                'input[type="radio"]:checked'
            ).evaluate_all(
                "elements => elements.map(el => el.value)"
            )

            print(
                f"  {result['status']}: "
                f"{result['reason']}"
            )

            page.close()

            return result, checked

        relocate = "Are you willing to relocate?"
        sponsorship = "Do you require visa sponsorship?"
        arrangement = "What is your preferred work arrangement?"

        print("=" * 65)
        print("TARGETED RADIO AUTOFILL TESTS")
        print("=" * 65)

        result, checked = run_case(
            relocate, ["Yes", "No"]
        )

        check(
            "Yes answer reports filled",
            result["status"] == "FILLED"
        )

        check(
            "Correct Yes option selected",
            checked == ["0"]
        )

        result, checked = run_case(
            sponsorship, ["Yes", "No"]
        )

        check(
            "No answer reports filled",
            result["status"] == "FILLED"
        )

        check(
            "Correct No option selected",
            checked == ["1"]
        )

        result, checked = run_case(
            relocate, ["No", "Yes"]
        )

        check(
            "Reversed option order supported",
            result["status"] == "FILLED"
        )

        check(
            "Correct reversed option selected",
            checked == ["1"]
        )

        result, checked = run_case(
            arrangement,
            ["On-site", "Hybrid", "Remote"]
        )

        check(
            "Multiple options supported",
            result["status"] == "FILLED"
        )

        check(
            "Correct Remote option selected",
            checked == ["2"]
        )

        result, checked = run_case(
            arrangement,
            ["On-site", "Fully Remote"]
        )

        check(
            "Option alias supported",
            result["status"] == "FILLED"
        )

        check(
            "Correct alias selected",
            checked == ["1"]
        )

        result, checked = run_case(
            relocate,
            ["Yes", "No"],
            auto_fill=False
        )

        check(
            "Dry run retrieves answer",
            result["status"] == "ANSWER_FOUND"
        )

        check(
            "Dry run does not select an option",
            checked == []
        )

        result, checked = run_case(
            relocate,
            ["Yes", "No"],
            selected=1
        )

        check(
            "Existing answer recognized",
            result["status"] == "PRESERVED"
        )

        check(
            "Existing answer remains unchanged",
            checked == ["1"]
        )

        result, checked = run_case(
            relocate,
            ["Yes", "Yes", "No"]
        )

        check(
            "Duplicate options rejected",
            result["status"] == "MANUAL_REVIEW"
        )

        check(
            "Duplicate options remain unselected",
            checked == []
        )

        result, checked = run_case(
            relocate,
            ["Yes", "No"],
            disabled=0
        )

        check(
            "Disabled option protected",
            result["status"] != "FILLED"
        )

        check(
            "Disabled option remains unselected",
            checked == []
        )

        result, checked = run_case(
            relocate,
            ["Yes", "No"],
            hidden=0
        )

        check(
            "Hidden option protected",
            result["status"] != "FILLED"
        )

        check(
            "Hidden option remains unselected",
            checked == []
        )

        result, checked = run_case(
            relocate,
            ["Maybe", "Unsure"]
        )

        check(
            "Incompatible options rejected",
            result["status"] != "FILLED"
        )

        check(
            "Incompatible options remain unselected",
            checked == []
        )

        result, checked = run_case(
            "If yes, are you willing to relocate?",
            ["Yes", "No"]
        )

        check(
            "Conditional question protected",
            result["status"] == "MANUAL_REVIEW"
        )

        check(
            "Conditional options remain unselected",
            checked == []
        )

        result, checked = run_case(
            "Do you have Kubernetes experience?",
            ["Yes", "No"]
        )

        check(
            "Unknown experience not filled",
            result["status"] == "NO_ANSWER"
        )

        check(
            "Unknown experience remains unselected",
            checked == []
        )

        result, checked = run_case(
            relocate,
            ["Yes"]
        )

        check(
            "Incomplete radio group rejected",
            result["status"] == "MANUAL_REVIEW"
        )

        check(
            "Incomplete group remains unselected",
            checked == []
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
