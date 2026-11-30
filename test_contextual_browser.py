from html import escape

from playwright.sync_api import sync_playwright

from screening_handler import detect_screening_questions

from test_contextual_integration import (
    TEST_CASES,
    profile
)


def build_test_form():

    fields = []

    for index, test in enumerate(TEST_CASES, start=1):

        question, expected_answer, expected_source = test

        field_id = f"q{index}"
        label = escape(question)

        # Test Yes/No dropdowns.
        if expected_answer in ("Yes", "No"):

            # Alternate between radio buttons and dropdowns.
            if index % 2 == 0:

                fields.append(f"""
                    <fieldset>
                        <legend>{label}</legend>

                        <label>
                            <input
                                type="radio"
                                id="{field_id}_yes"
                                name="{field_id}"
                                value="Yes">
                            Yes
                        </label>

                        <label>
                            <input
                                type="radio"
                                id="{field_id}_no"
                                name="{field_id}"
                                value="No">
                            No
                        </label>
                    </fieldset>
                """)

            else:

                fields.append(f"""
                    <label for="{field_id}">{label}</label>

                    <select id="{field_id}">
                        <option value="">Select</option>
                        <option value="Yes">Yes</option>
                        <option value="No">No</option>
                    </select>
                """)

        # Test numeric answers.
        elif isinstance(expected_answer, (int, float)):

            fields.append(f"""
                <label for="{field_id}">{label}</label>
                <input type="number" id="{field_id}">
            """)

        # Test unanswered questions.
        elif expected_answer is None:

            fields.append(f"""
                <label for="{field_id}">{label}</label>

                <select id="{field_id}">
                    <option value="">Select</option>
                    <option value="Yes">Yes</option>
                    <option value="No">No</option>
                </select>
            """)

        # Test text answers.
        else:

            fields.append(f"""
                <label for="{field_id}">{label}</label>
                <input type="text" id="{field_id}">
            """)

    return (
        "<html><body><form>"
        + "<br><br>".join(fields)
        + "</form></body></html>"
    )


def get_actual_value(page, index, expected_answer):

    field_id = f"q{index}"

    if expected_answer in ("Yes", "No") and index % 2 == 0:

        selected = page.locator(
            f'input[name="{field_id}"]:checked'
        )

        if selected.count() == 0:
            return ""

        return selected.input_value()

    return page.locator(f"#{field_id}").input_value()


def main():

    passed = 0
    failed = 0

    print("=" * 65)
    print("CONTEXTUAL BROWSER AUTOFILL TEST")
    print("=" * 65)

    with sync_playwright() as playwright:

        browser = playwright.chromium.launch(
            headless=True
        )

        try:

            page = browser.new_page()

            page.set_content(build_test_form())

            results = detect_screening_questions(
                page,
                profile,
                auto_fill=True
            )

            print("\n" + "=" * 65)
            print("VERIFYING BROWSER FIELD VALUES")
            print("=" * 65)

            for index, test in enumerate(
                TEST_CASES, start=1
            ):

                question, expected_answer, expected_source = test

                expected_value = (
                    ""
                    if expected_answer is None
                    else str(expected_answer)
                )

                actual_value = get_actual_value(
                    page,
                    index,
                    expected_answer
                )

                matching_results = [
                    item for item in results
                    if item["question"] == question
                ]

                source_correct = (
                    len(matching_results) == 1
                    and matching_results[0].get(
                        "answer_source"
                    ) == expected_source
                )

                fill_correct = (
                    len(matching_results) == 1
                    and matching_results[0].get(
                        "selection_successful"
                    ) == (expected_answer is not None)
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
                print(f"Expected value: {expected_value!r}")
                print(f"Actual value: {actual_value!r}")
                print(f"Source correct: {source_correct}")
                print(f"Fill status correct: {fill_correct}")

        finally:

            browser.close()

    print("\n" + "=" * 65)
    print("CONTEXTUAL BROWSER TEST SUMMARY")
    print("=" * 65)
    print(f"Tests performed: {len(TEST_CASES)}")
    print(f"Tests passed:    {passed}")
    print(f"Tests failed:    {failed}")
    print("=" * 65)

    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
