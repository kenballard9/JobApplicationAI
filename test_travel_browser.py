from copy import deepcopy
from html import escape

from playwright.sync_api import sync_playwright

from screening_handler import detect_screening_questions

from test_travel_integration import build_test_cases

from test_travel_intent import profile


def normalize(value):

    if value is None:
        return ""

    return " ".join(
        str(value).strip().casefold().split()
    )


def build_form(question, control_type):

    label = escape(question)

    if control_type == "radio":

        return f"""
        <html>
        <body>
            <form>
                <fieldset>
                    <legend>{label}</legend>

                    <input type="radio"
                           id="answer_yes"
                           name="answer"
                           value="Yes">

                    <label for="answer_yes">Yes</label>

                    <input type="radio"
                           id="answer_no"
                           name="answer"
                           value="No">

                    <label for="answer_no">No</label>
                </fieldset>
            </form>
        </body>
        </html>
        """

    if control_type == "incompatible":

        options = """
            <option value="">Select</option>
            <option value="Domestic">Domestic</option>
            <option value="International">
                International
            </option>
        """

    else:

        options = """
            <option value="">Select</option>
            <option value="Yes">Yes</option>
            <option value="No">No</option>
        """

    return f"""
    <html>
    <body>
        <form>
            <label for="answer">{label}</label>

            <select id="answer" name="answer">
                {options}
            </select>
        </form>
    </body>
    </html>
    """


def get_actual_value(page, control_type):

    if control_type == "radio":

        selected = page.locator(
            'input[name="answer"]:checked'
        )

        if selected.count() == 1:

            return selected.get_attribute("value")

        return ""

    return page.locator("#answer").input_value()


def build_browser_cases():

    cases = []

    # Import travel integration cases.
    for question, test_profile, expected, source in (
        build_test_cases()
    ):

        if not question.strip():
            continue

        # Non-travel functionality is already covered
        # by other browser regression suites.
        if not any(
            word in question.lower()
            for word in [
                "travel",
                "overnight",
                "international",
                "domestic",
                "overseas",
                "abroad"
            ]
        ):
            continue

        control_type = (
            "select"
            if len(cases) % 2 == 0
            else "radio"
        )

        cases.append({
            "question": question,
            "profile": test_profile,
            "expected_answer": expected,
            "expected_source": source,
            "expected_value": expected or "",
            "control_type": control_type,
            "should_fill": expected is not None
        })

    # Valid Yes answer with incompatible options.
    cases.append({
        "question": "Are you willing to travel up to 25%?",
        "profile": profile,
        "expected_answer": "Yes",
        "expected_source": "travel_preferences",
        "expected_value": "",
        "control_type": "incompatible",
        "should_fill": False
    })

    # Valid No answer with incompatible options.
    cases.append({
        "question": "Are you willing to travel internationally?",
        "profile": profile,
        "expected_answer": "No",
        "expected_source": "travel_preferences",
        "expected_value": "",
        "control_type": "incompatible",
        "should_fill": False
    })

    # Unlabeled dropdown must remain untouched.
    cases.append({
        "question": "",
        "profile": profile,
        "expected_answer": None,
        "expected_source": None,
        "expected_value": "",
        "control_type": "select",
        "should_fill": False
    })

    # Changed international travel preference.
    modified_profile = deepcopy(profile)

    modified_profile["travel_preferences"][
        "accept_international"
    ] = True

    cases.append({
        "question": "Are you willing to travel internationally?",
        "profile": modified_profile,
        "expected_answer": "Yes",
        "expected_source": "travel_preferences",
        "expected_value": "Yes",
        "control_type": "radio",
        "should_fill": True
    })

    # Changed overnight travel preference.
    modified_profile = deepcopy(profile)

    modified_profile["travel_preferences"][
        "accept_overnight"
    ] = False

    cases.append({
        "question": "Are you willing to travel overnight?",
        "profile": modified_profile,
        "expected_answer": "No",
        "expected_source": "travel_preferences",
        "expected_value": "No",
        "control_type": "select",
        "should_fill": True
    })

    return cases


def main():

    cases = build_browser_cases()

    passed = 0
    failed = 0

    filled = 0
    untouched = 0

    print("=" * 65)
    print("TRAVEL BROWSER AUTOFILL TEST")
    print("=" * 65)

    with sync_playwright() as playwright:

        browser = playwright.chromium.launch(
            headless=True
        )

        try:

            page = browser.new_page()

            for index, case in enumerate(
                cases, start=1
            ):

                question = case["question"]

                try:

                    page.set_content(
                        build_form(
                            question,
                            case["control_type"]
                        )
                    )

                    results = detect_screening_questions(
                        page,
                        case["profile"],
                        auto_fill=True
                    )

                    actual_value = get_actual_value(
                        page,
                        case["control_type"]
                    )

                    matching_results = [
                        result
                        for result in results
                        if normalize(result["question"])
                        == normalize(question)
                    ]

                    value_matches = (
                        normalize(actual_value)
                        == normalize(case["expected_value"])
                    )

                    if not question.strip():

                        actual_answer = None
                        actual_source = None

                        selection_successful = any(
                            result.get(
                                "selection_successful",
                                False
                            )
                            for result in results
                        )

                        success = (
                            value_matches
                            and not selection_successful
                            and not results
                        )

                    elif len(matching_results) == 1:

                        result = matching_results[0]

                        actual_answer = result["answer"]

                        actual_source = result[
                            "answer_source"
                        ]

                        selection_successful = result[
                            "selection_successful"
                        ]

                        success = (
                            value_matches
                            and normalize(actual_answer)
                            == normalize(
                                case["expected_answer"]
                            )
                            and actual_source
                            == case["expected_source"]
                            and selection_successful
                            == case["should_fill"]
                        )

                    else:

                        actual_answer = None
                        actual_source = None
                        selection_successful = False
                        success = False

                    if success:

                        passed += 1
                        status = "PASS"

                        if selection_successful:
                            filled += 1
                        else:
                            untouched += 1

                    else:

                        failed += 1
                        status = "FAIL"

                    print("\n" + "-" * 65)

                    print(f"Test {index}: {status}")

                    print(f"Question: {question}")

                    print(
                        "Control:",
                        case["control_type"]
                    )

                    print(
                        "Expected answer:",
                        case["expected_answer"]
                    )

                    print(
                        "Actual answer:",
                        actual_answer
                    )

                    print(
                        "Expected source:",
                        case["expected_source"]
                    )

                    print(
                        "Actual source:",
                        actual_source
                    )

                    print(
                        "Expected browser value:",
                        repr(case["expected_value"])
                    )

                    print(
                        "Actual browser value:",
                        repr(actual_value)
                    )

                    print(
                        "Selection successful:",
                        selection_successful
                    )

                except Exception as error:

                    failed += 1

                    print(f"\nTest {index}: ERROR")
                    print(f"Question: {question}")
                    print(f"Error: {error}")

        finally:

            browser.close()

    print("\n" + "=" * 65)
    print("TRAVEL BROWSER AUTOFILL TEST SUMMARY")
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
