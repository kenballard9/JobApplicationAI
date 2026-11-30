from html import escape

from playwright.sync_api import sync_playwright

from screening_handler import detect_screening_questions

from test_compensation_intent import (
    TEST_CASES,
    profile
)


def build_form(question, control_type):

    label = escape(question)

    if control_type == "radio":

        field = f"""
            <fieldset>
                <legend>{label}</legend>

                <label>
                    <input
                        type="radio"
                        id="answer_yes"
                        name="answer"
                        value="Yes">
                    Yes
                </label>

                <label>
                    <input
                        type="radio"
                        id="answer_no"
                        name="answer"
                        value="No">
                    No
                </label>
            </fieldset>
        """

    elif control_type == "incompatible":

        field = f"""
            <label for="answer">{label}</label>

            <select id="answer">
                <option value="">Select</option>
                <option value="Annual">Annual</option>
                <option value="Hourly">Hourly</option>
            </select>
        """

    else:

        field = f"""
            <label for="answer">{label}</label>

            <select id="answer">
                <option value="">Select</option>
                <option value="Yes">Yes</option>
                <option value="No">No</option>
            </select>
        """

    return (
        "<html><body><form>"
        + field
        + "</form></body></html>"
    )


def get_actual_value(page, control_type):

    if control_type == "radio":

        selected = page.locator(
            'input[name="answer"]:checked'
        )

        if selected.count() == 0:
            return ""

        return selected.input_value()

    return page.locator("#answer").input_value()


def normalize_question(question):

    return " ".join(
        str(question or "")
        .strip()
        .rstrip("*")
        .strip()
        .casefold()
        .split()
    )


def main():

    passed = 0
    failed = 0

    browser_tests = []

    for index, (question, expected) in enumerate(
        TEST_CASES, start=1
    ):

        # An empty question is not a normal labeled field.
        if not question.strip():
            continue

        control_type = (
            "radio"
            if index % 2 == 0
            else "select"
        )

        browser_tests.append(
            (
                question,
                expected,
                control_type,
                expected is not None
            )
        )

    # An answer is known, but the dropdown options
    # do not permit a valid Yes/No selection.
    browser_tests.append(
        (
            "Annual salary is $75k. "
            "Are you comfortable with this salary?",
            "Yes",
            "incompatible",
            False
        )
    )

    # Unlabeled controls must remain untouched.
    browser_tests.append(
        (
            "",
            None,
            "select",
            False
        )
    )

    print("=" * 65)
    print("COMPENSATION BROWSER AUTOFILL TEST")
    print("=" * 65)

    with sync_playwright() as playwright:

        browser = playwright.chromium.launch(
            headless=True
        )

        try:

            page = browser.new_page()

            for index, test in enumerate(
                browser_tests, start=1
            ):

                (
                    question,
                    expected_answer,
                    control_type,
                    should_fill
                ) = test

                try:

                    # Isolate each test in a fresh form.
                    page.set_content(
                        build_form(
                            question,
                            control_type
                        )
                    )

                    results = detect_screening_questions(
                        page,
                        profile,
                        auto_fill=True
                    )

                    actual_value = get_actual_value(
                        page,
                        control_type
                    )

                    expected_value = (
                        str(expected_answer)
                        if should_fill
                        else ""
                    )

                    matching_results = [
                        item for item in results
                        if normalize_question(
                            item.get("question")
                        ) == normalize_question(question)
                    ]

                    if not question.strip():

                        # Empty labels may be excluded
                        # from screening detection.
                        source_correct = all(
                            item.get("answer_source") is None
                            for item in results
                        )

                        fill_correct = not any(
                            item.get("selection_successful")
                            for item in results
                        )

                    else:

                        expected_source = (
                            "compensation_preferences"
                            if expected_answer is not None
                            else None
                        )

                        source_correct = (
                            len(matching_results) == 1
                            and matching_results[0].get(
                                "answer_source"
                            ) == expected_source
                        )

                        fill_correct = (
                            len(matching_results) == 1
                            and bool(
                                matching_results[0].get(
                                    "selection_successful"
                                )
                            ) == should_fill
                        )

                    success = (
                        actual_value == expected_value
                        and source_correct
                        and fill_correct
                    )

                    if success:
                        passed += 1
                        status = "PASS"
                    else:
                        failed += 1
                        status = "FAIL"

                    print(f"\nTest {index}: {status}")
                    print(f"Question: {question}")
                    print(f"Control: {control_type}")
                    print(f"Expected value: {expected_value!r}")
                    print(f"Actual value: {actual_value!r}")
                    print(f"Source correct: {source_correct}")
                    print(f"Fill status correct: {fill_correct}")

                except Exception as error:

                    failed += 1

                    print(f"\nTest {index}: ERROR")
                    print(f"Question: {question}")
                    print(f"Error: {error}")

        finally:

            browser.close()

    print("\n" + "=" * 65)
    print("COMPENSATION BROWSER TEST SUMMARY")
    print("=" * 65)
    print(f"Tests performed: {len(browser_tests)}")
    print(f"Tests passed:    {passed}")
    print(f"Tests failed:    {failed}")
    print("=" * 65)

    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
