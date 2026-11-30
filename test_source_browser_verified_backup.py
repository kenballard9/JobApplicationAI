from html import escape

from playwright.sync_api import sync_playwright

from screening_handler import detect_screening_questions

from test_source_integration import (
    OPTION_CASES,
    QUESTION,
    BOARD_QUESTION
)

from test_source_intent import (
    linkedin,
    indeed,
    company,
    referral,
    google,
    unknown,
    redirected
)


PROFILE = {
    "screening_answers": {}
}


def normalize(value):

    if value is None:
        return ""

    return " ".join(
        str(value).casefold().strip().split()
    )


def build_form(question, options, control_type):

    question = escape(question or "")

    if control_type == "radio":

        radio_buttons = []

        for index, option in enumerate(options):

            option = escape(option)

            radio_buttons.append(
                f'''
                <input type="radio"
                       id="option_{index}"
                       name="answer"
                       value="{option}">

                <label for="option_{index}">
                    {option}
                </label>
                '''
            )

        return f'''
        <form>
            <fieldset>
                <legend>{question}</legend>
                {"".join(radio_buttons)}
            </fieldset>
        </form>
        '''

    if control_type == "select":

        option_html = [
            '<option value="">Select</option>'
        ]

        for option in options:

            option = escape(option)

            option_html.append(
                f'<option value="{option}">{option}</option>'
            )

        return f'''
        <form>
            <label for="answer">{question}</label>

            <select id="answer" name="answer">
                {"".join(option_html)}
            </select>
        </form>
        '''

    if control_type == "custom":

        option_html = []

        for option in options:

            option = escape(option)

            option_html.append(
                f'''
                <div role="option"
                     tabindex="0"
                     onclick="chooseOption(this)">
                    {option}
                </div>
                '''
            )

        return f'''
        <form>
            <label for="answer">{question}</label>

            <input id="answer"
                   name="answer"
                   type="text"
                   role="combobox"
                   aria-controls="source_options"
                   aria-expanded="false"
                   onclick="openOptions()"
                   onkeydown="handleKey(event)">

            <div id="source_options"
                 role="listbox"
                 hidden>

                {"".join(option_html)}

            </div>
        </form>

        <script>

            const answer =
                document.getElementById("answer");

            const listbox =
                document.getElementById("source_options");

            function openOptions() {{
                listbox.hidden = false;
                answer.setAttribute(
                    "aria-expanded", "true"
                );
            }}

            function closeOptions() {{
                listbox.hidden = true;
                answer.setAttribute(
                    "aria-expanded", "false"
                );
            }}

            function chooseOption(option) {{
                answer.value = option.innerText.trim();
                closeOptions();
            }}

            function handleKey(event) {{
                if (event.key === "Escape") {{
                    closeOptions();
                }}
            }}

        </script>
        '''

    if control_type == "textarea":

        return f'''
        <form>
            <label for="answer">{question}</label>

            <textarea
                id="answer"
                name="answer">
            </textarea>
        </form>
        '''

    if control_type == "checkbox":

        return f'''
        <form>
            <input type="checkbox"
                   id="answer"
                   name="answer">

            <label for="answer">{question}</label>
        </form>
        '''

    return f'''
    <form>
        <label for="answer">{question}</label>

        <input id="answer"
               name="answer"
               type="{control_type}">
    </form>
    '''


def get_actual_value(page, control_type):

    if control_type == "radio":

        selected = page.locator(
            'input[name="answer"]:checked'
        )

        if selected.count() == 1:
            return selected.input_value()

        return ""

    if control_type == "checkbox":

        return (
            "checked"
            if page.locator("#answer").is_checked()
            else ""
        )

    return page.locator("#answer").input_value().strip()


def build_test_cases():

    cases = []

    # Test every integration option case against
    # all three supported selection controls.

    for case in OPTION_CASES:

        (
            question,
            context,
            options,
            expected_option,
            expected_type
        ) = case

        for control_type in (
            "select",
            "radio",
            "custom"
        ):

            cases.append({
                "question": question,
                "context": context,
                "options": options,
                "control_type": control_type,
                "expected_value": expected_option or "",
                "expected_match_type": expected_type,
                "should_fill": expected_option is not None,
                "profile": PROFILE,
                "auto_fill": True
            })

    # Direct text and textarea answers.

    direct_cases = [
        (QUESTION, linkedin, "LinkedIn"),
        (QUESTION, indeed, "Indeed"),
        (QUESTION, company, "Company Website"),
        (QUESTION, referral, "Employee Referral"),
        (QUESTION, google, "Google"),
        (QUESTION, redirected, "LinkedIn"),
        (QUESTION, unknown, None),
        (QUESTION, None, None),
        (BOARD_QUESTION, linkedin, "LinkedIn"),
        (BOARD_QUESTION, company, None),
        ("How did you hear about our company?",
         linkedin, None),
        ("Who referred you to this position?",
         referral, None)
    ]

    for question, context, expected in direct_cases:

        for control_type in ("text", "textarea"):

            cases.append({
                "question": question,
                "context": context,
                "options": [],
                "control_type": control_type,
                "expected_value": expected or "",
                "expected_match_type": (
                    "direct_text"
                    if expected is not None
                    else None
                ),
                "should_fill": expected is not None,
                "profile": PROFILE,
                "auto_fill": True
            })

    # Incompatible control types.

    for control_type in ("number", "checkbox"):

        cases.append({
            "question": QUESTION,
            "context": linkedin,
            "options": [],
            "control_type": control_type,
            "expected_value": "",
            "expected_match_type": None,
            "should_fill": False,
            "profile": PROFILE,
            "auto_fill": True
        })

    # Conflicting legacy profile answers.

    conflicting_profile = {
        "screening_answers": {
            "custom_answers": {
                QUESTION: "Indeed"
            }
        }
    }

    for control_type in (
        "select", "radio", "custom", "text"
    ):

        cases.append({
            "question": QUESTION,
            "context": linkedin,
            "options": ["LinkedIn", "Indeed"],
            "control_type": control_type,
            "expected_value": "LinkedIn",
            "expected_match_type": (
                "direct_text"
                if control_type == "text"
                else "exact"
            ),
            "should_fill": True,
            "profile": conflicting_profile,
            "auto_fill": True
        })

        cases.append({
            "question": QUESTION,
            "context": None,
            "options": ["LinkedIn", "Indeed"],
            "control_type": control_type,
            "expected_value": "",
            "expected_match_type": None,
            "should_fill": False,
            "profile": conflicting_profile,
            "auto_fill": True
        })

    # Detection-only mode.

    for control_type in (
        "select", "radio", "custom", "text"
    ):

        cases.append({
            "question": QUESTION,
            "context": linkedin,
            "options": ["LinkedIn", "Indeed"],
            "control_type": control_type,
            "expected_value": "",
            "expected_match_type": (
                "direct_text"
                if control_type == "text"
                else "exact"
            ),
            "should_fill": False,
            "profile": PROFILE,
            "auto_fill": False
        })

    return cases


def main():

    cases = build_test_cases()

    passed = 0
    failed = 0

    filled = 0
    untouched = 0

    print("=" * 65)
    print("SOURCE BROWSER AUTOFILL TEST")
    print("=" * 65)

    with sync_playwright() as playwright:

        browser = playwright.chromium.launch(
            headless=True
        )

        page = browser.new_page()

        for index, case in enumerate(cases, start=1):

            try:

                page.close()
                page = browser.new_page()

                page.set_content(
                    build_form(
                        case["question"],
                        case["options"],
                        case["control_type"]
                    )
                )

                results = detect_screening_questions(
                    page,
                    case["profile"],
                    auto_fill=case["auto_fill"],
                    job_context=case["context"]
                )

                actual_value = get_actual_value(
                    page,
                    case["control_type"]
                )

                matching_results = [
                    result
                    for result in results
                    if normalize(result["question"])
                    == normalize(case["question"])
                ]

                result = (
                    matching_results[0]
                    if len(matching_results) == 1
                    else {}
                )

                actual_match_type = result.get(
                    "option_match_type"
                )

                selection_successful = result.get(
                    "selection_successful",
                    False
                )

                success = (
                    len(matching_results) == 1
                    and actual_value
                    == case["expected_value"]
                    and actual_match_type
                    == case["expected_match_type"]
                    and selection_successful
                    == case["should_fill"]
                )

                if case["should_fill"]:

                    success = (
                        success
                        and result.get("answer_source")
                        == "job_context"
                    )

                if success:

                    passed += 1
                    status = "PASS"

                    if case["should_fill"]:
                        filled += 1
                    else:
                        untouched += 1

                else:

                    failed += 1
                    status = "FAIL"

                print(f"\nTEST {index}: {status}")
                print(f"Question: {case['question']}")
                print(f"Control: {case['control_type']}")
                print(f"Options: {case['options']}")
                print(
                    f"Expected value: "
                    f"{case['expected_value']!r}"
                )
                print(f"Actual value: {actual_value!r}")
                print(
                    f"Expected match type: "
                    f"{case['expected_match_type']}"
                )
                print(
                    f"Actual match type: "
                    f"{actual_match_type}"
                )
                print(
                    f"Answer source: "
                    f"{result.get('answer_source')}"
                )
                print(
                    f"Selection successful: "
                    f"{selection_successful}"
                )

            except Exception as error:

                failed += 1

                print(f"\nTEST {index}: ERROR")
                print(f"Question: {case['question']}")
                print(f"Error: {error}")

        browser.close()

    print("\n" + "=" * 65)
    print("SOURCE BROWSER TEST SUMMARY")
    print("=" * 65)

    print(f"Tests performed: {len(cases)}")
    print(f"Tests passed:    {passed}")
    print(f"Tests failed:    {failed}")

    print(f"Successfully filled: {filled}")
    print(f"Correctly untouched: {untouched}")

    print("=" * 65)

    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
