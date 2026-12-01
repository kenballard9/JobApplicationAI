from html import escape
from playwright.sync_api import sync_playwright

from session_identity import SessionIdentityGuard
from radio_group_handler import capture_logical_form_state
from targeted_screening import process_targeted_field


PROFILE = {
    "screening_answers": {
        "willing_to_relocate": "Yes",
        "requires_sponsorship": False,
        "work_arrangement": "Remote",
        "time_zone": "Eastern Time"
    }
}


def create_form(
    question,
    options,
    existing="",
    disabled=None,
    hidden=None,
    unavailable=False,
    associated=True,
    verify_selection=True
):
    attributes = " disabled" if unavailable else ""

    association = (
        'aria-controls="options"'
        if associated else ""
    )

    html = f'''
    <form id="application">
        <label for="target">{escape(question)}</label>

        <input
            id="target"
            name="target"
            role="combobox"
            aria-expanded="false"
            {association}
            value="{escape(existing, quote=True)}"
            {attributes}
            onclick="openOptions()"
            onkeydown="closeOnEscape(event)"
        >

        <div id="options" role="listbox" hidden>
    '''

    for index, option in enumerate(options):

        attrs = ""

        if index == disabled:
            attrs += ' aria-disabled="true"'

        if index == hidden:
            attrs += ' hidden'

        html += f'''
            <div
                role="option"
                {attrs}
                onclick="chooseOption(this)"
            >{escape(option)}</div>
        '''

    html += '''
        </div>

        <label for="unrelated">Unrelated field</label>

        <input
            id="unrelated"
            role="combobox"
            aria-expanded="false"
            aria-controls="unrelated_options"
            value="Original"
        >

        <div id="unrelated_options" role="listbox" hidden>
            <div role="option">Yes</div>
            <div role="option">No</div>
        </div>
    </form>
    '''

    selection = (
        "target.value = option.innerText.trim();"
        if verify_selection else ""
    )

    html += f'''
    <script>
        const target = document.getElementById("target");
        const options = document.getElementById("options");

        function openOptions() {{
            options.hidden = false;
            target.setAttribute("aria-expanded", "true");
        }}

        function closeOptions() {{
            options.hidden = true;
            target.setAttribute("aria-expanded", "false");
        }}

        function closeOnEscape(event) {{
            if (event.key === "Escape") {{
                closeOptions();
            }}
        }}

        function chooseOption(option) {{
            if (
                option.hidden ||
                option.getAttribute("aria-disabled") === "true"
            ) return;

            {selection}

            target.dispatchEvent(
                new Event("change", {{bubbles: true}})
            );

            closeOptions();
        }}
    </script>
    '''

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
            auto_fill=True,
            **kwargs
        ):

            page = browser.new_page()

            try:

                page.set_content(
                    create_form(
                        question,
                        options,
                        **kwargs
                    )
                )

                guard = SessionIdentityGuard(page)

                state = capture_logical_form_state(page)

                fields = [
                    field for field in state["fields"]
                    if field.get("id") == "target"
                ]

                if len(fields) != 1:
                    raise RuntimeError(
                        "Expected one target dropdown"
                    )

                result = process_targeted_field(
                    page,
                    PROFILE,
                    fields[0]["key"],
                    guard,
                    auto_fill=auto_fill
                )

                value = page.locator(
                    "#target"
                ).input_value()

                unrelated = page.locator(
                    "#unrelated"
                ).input_value()

                expanded = page.locator(
                    "#target"
                ).get_attribute("aria-expanded")

                print(
                    f"  {result['status']}: "
                    f"{result['reason']}"
                )

                return result, value, unrelated, expanded

            finally:
                page.close()

        relocate = "Are you willing to relocate?"
        sponsor = "Do you require visa sponsorship?"
        arrangement = "What is your preferred work arrangement?"
        timezone = "What is your time zone?"

        cases = [
            (
                "Yes selection",
                relocate,
                ["Yes", "No"],
                {},
                "FILLED",
                "Yes"
            ),
            (
                "No selection",
                sponsor,
                ["Yes", "No"],
                {},
                "FILLED",
                "No"
            ),
            (
                "Reversed options",
                relocate,
                ["No", "Yes"],
                {},
                "FILLED",
                "Yes"
            ),
            (
                "Multiple options",
                arrangement,
                ["On-site", "Hybrid", "Remote"],
                {},
                "FILLED",
                "Remote"
            ),
            (
                "Remote alias",
                arrangement,
                ["On-site", "Fully Remote"],
                {},
                "FILLED",
                "Fully Remote"
            ),
            (
                "Time zone alias",
                timezone,
                ["Pacific", "Central", "Eastern"],
                {},
                "FILLED",
                "Eastern"
            ),
            (
                "Dry run",
                relocate,
                ["Yes", "No"],
                {"auto_fill": False},
                "ANSWER_FOUND",
                ""
            ),
            (
                "Existing selection",
                relocate,
                ["Yes", "No"],
                {"existing": "No"},
                "PRESERVED",
                "No"
            ),
            (
                "Duplicate options",
                relocate,
                ["Yes", "Yes", "No"],
                {},
                "FAILED",
                ""
            ),
            (
                "Disabled option",
                relocate,
                ["Yes", "No"],
                {"disabled": 0},
                "FAILED",
                ""
            ),
            (
                "Hidden option",
                relocate,
                ["Yes", "No"],
                {"hidden": 0},
                "FAILED",
                ""
            ),
            (
                "Incompatible options",
                relocate,
                ["Maybe", "Unsure"],
                {},
                "FAILED",
                ""
            ),
            (
                "Conditional question",
                "If yes, are you willing to relocate?",
                ["Yes", "No"],
                {},
                "MANUAL_REVIEW",
                ""
            ),
            (
                "Unknown experience",
                "Do you have Kubernetes experience?",
                ["Yes", "No"],
                {},
                "NO_ANSWER",
                ""
            ),
            (
                "Disabled dropdown",
                relocate,
                ["Yes", "No"],
                {"unavailable": True},
                "SKIPPED",
                ""
            ),
            (
                "Unassociated listbox",
                relocate,
                ["Yes", "No"],
                {"associated": False},
                "FAILED",
                ""
            ),
            (
                "Unverified selection",
                relocate,
                ["Yes", "No"],
                {"verify_selection": False},
                "FAILED",
                ""
            ),
            (
                "Ambiguous aliases",
                arrangement,
                ["Remote", "Fully Remote"],
                {},
                "FAILED",
                ""
            )
        ]

        print("=" * 65)
        print("TARGETED CUSTOM DROPDOWN TESTS")
        print("=" * 65)

        for (
            name,
            question,
            options,
            kwargs,
            expected_status,
            expected_value
        ) in cases:

            print(f"\nCASE: {name}")

            result, value, unrelated, expanded = run_case(
                question,
                options,
                **kwargs
            )

            check(
                f"{name}: correct status",
                result["status"] == expected_status
            )

            check(
                f"{name}: correct field value",
                value == expected_value
            )

            check(
                f"{name}: unrelated field protected",
                unrelated == "Original"
            )

            check(
                f"{name}: dropdown closed",
                expanded == "false"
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
