from playwright.sync_api import sync_playwright

from dynamic_scope_guard import DynamicScopeGuard
from radio_group_handler import capture_logical_form_state


HTML = """
<html>
<body>

<form id="application">

    <label for="first">First Name</label>
    <input id="first">

    <label for="last">Last Name</label>
    <input id="last">

    <label for="email">Email Address</label>
    <input id="email" type="email">

    <label for="salary">
        What is your desired annual salary?
    </label>
    <input id="salary" type="number">

    <div id="dynamic"></div>

</form>

<form id="newsletter">

    <label for="newsletter_email">Email Address</label>
    <input id="newsletter_email" type="email">

</form>

</body>
</html>
"""


passed = 0
failed = 0


def check(description, actual, expected):

    global passed, failed

    if actual == expected:

        passed += 1
        print(f"PASS: {description}")

    else:

        failed += 1
        print(f"FAIL: {description}")
        print(f"  Expected: {expected}")
        print(f"  Actual:   {actual}")


def create_session(browser):

    page = browser.new_page()
    page.set_content(HTML)

    return page, DynamicScopeGuard(page)


def get_field(page, field_id):

    state = capture_logical_form_state(page)

    return next(
        field for field in state["fields"]
        if field.get("id") == field_id
    )


def cleanup(page, guard):

    guard.close()
    page.close()


def main():

    print("=" * 65)
    print("DYNAMIC APPLICATION SCOPE TESTS")
    print("=" * 65)

    with sync_playwright() as playwright:

        browser = playwright.chromium.launch(
            headless=True
        )

        try:

            print("\nSCENARIO 1: Initial scope")

            page, guard = create_session(browser)

            status = guard.refresh()

            check("Initial scope verified",
                  status["valid"], True)

            check("Correct form index",
                  status["form_index"], 0)

            check("Four known fields",
                  status["known_field_count"], 4)

            check("Four active fields",
                  status["active_field_count"], 4)

            check("No removed fields",
                  status["removed_field_count"], 0)

            cleanup(page, guard)


            print("\nSCENARIO 2: Dynamic application field")

            page, guard = create_session(browser)

            page.evaluate("""
                () => {
                    document.getElementById(
                        "dynamic"
                    ).innerHTML = `
                        <label for="timezone">
                            What is your time zone?
                        </label>
                        <input id="timezone">
                    `;
                }
            """)

            status = guard.refresh()

            check("Dynamic scope remains valid",
                  status["valid"], True)

            check("New field discovered",
                  status["known_field_count"], 5)

            check("Five active fields",
                  status["active_field_count"], 5)

            check("Dynamic field permitted",
                  guard.is_field_allowed(
                      get_field(page, "timezone")
                  ), True)

            check("Scoped snapshot updated",
                  guard.capture_scoped_state()[
                      "field_count"
                  ], 5)

            cleanup(page, guard)


            print("\nSCENARIO 3: Unrelated dynamic field")

            page, guard = create_session(browser)

            page.evaluate("""
                () => {
                    document.getElementById(
                        "newsletter"
                    ).insertAdjacentHTML(
                        "beforeend",
                        '<input id="unrelated">'
                    );
                }
            """)

            status = guard.refresh()

            check("Application remains valid",
                  status["valid"], True)

            check("Unrelated field not counted",
                  status["known_field_count"], 4)

            check("Unrelated field rejected",
                  guard.is_field_allowed(
                      get_field(page, "unrelated")
                  ), False)

            check("Scoped snapshot unchanged",
                  guard.capture_scoped_state()[
                      "field_count"
                  ], 4)

            cleanup(page, guard)


            print("\nSCENARIO 4: Field removal")

            page, guard = create_session(browser)

            original = get_field(page, "salary")

            page.locator("#salary").evaluate(
                "element => element.remove()"
            )

            status = guard.refresh()

            check("Scope remains valid",
                  status["valid"], True)

            check("Removed field recorded",
                  status["removed_field_count"], 1)

            check("Active field count reduced",
                  status["active_field_count"], 3)

            check("Historical field count preserved",
                  status["known_field_count"], 4)

            check("Removed field rejected",
                  guard.is_field_allowed(original), False)

            cleanup(page, guard)


            print("\nSCENARIO 5: Field reappearance")

            page, guard = create_session(browser)

            page.evaluate("""
                () => {
                    window.savedField =
                        document.getElementById("salary");

                    window.savedField.remove();
                }
            """)

            check("Removal detected",
                  guard.refresh()["removed_field_count"],
                  1)

            page.evaluate("""
                () => {
                    document.getElementById(
                        "application"
                    ).appendChild(window.savedField);
                }
            """)

            check("Reappearing field invalidates scope",
                  guard.refresh()["valid"], False)

            check("Processing blocked",
                  guard.get_status()["processing_allowed"],
                  False)

            check("Scoped capture blocked",
                  guard.capture_scoped_state(), None)

            cleanup(page, guard)


            print("\nSCENARIO 6: Form replacement")

            page, guard = create_session(browser)

            page.evaluate("""
                () => {
                    const form =
                        document.getElementById(
                            "application"
                        );

                    form.replaceWith(
                        form.cloneNode(true)
                    );
                }
            """)

            check("Replacement invalidates scope",
                  guard.refresh()["valid"], False)

            check("Processing blocked",
                  guard.get_status()["processing_allowed"],
                  False)

            check("Scoped capture blocked",
                  guard.capture_scoped_state(), None)

            cleanup(page, guard)


            print("\nSCENARIO 7: Primary field disappearance")

            page, guard = create_session(browser)

            page.locator("#first").evaluate(
                "element => element.remove()"
            )

            check("Incomplete application rejected",
                  guard.refresh()["valid"], False)

            check("Processing blocked",
                  guard.get_status()["processing_allowed"],
                  False)

            cleanup(page, guard)


            print("\nSCENARIO 8: Scoped snapshot")

            page, guard = create_session(browser)

            state = guard.capture_scoped_state()

            check("Four scoped fields",
                  state["field_count"], 4)

            check("Four visible fields",
                  state["visible_count"], 4)

            check("Four actionable fields",
                  state["actionable_count"], 4)

            check("No answered fields",
                  state["answered_count"], 0)

            check("Newsletter excluded",
                  any(
                      field["id"] == "newsletter_email"
                      for field in state["fields"]
                  ), False)

            cleanup(page, guard)


            print("\nSCENARIO 9: Guard cleanup")

            page, guard = create_session(browser)

            guard.close()

            check("Closed guard invalid",
                  guard.refresh()["valid"], False)

            check("Processing blocked",
                  guard.get_status()["processing_allowed"],
                  False)

            check("Scoped capture blocked",
                  guard.capture_scoped_state(), None)

            page.close()

        finally:

            browser.close()

    print("\n" + "=" * 65)
    print("DYNAMIC SCOPE TEST SUMMARY")
    print("=" * 65)
    print(f"Tests performed: {passed + failed}")
    print(f"Tests passed:    {passed}")
    print(f"Tests failed:    {failed}")
    print("=" * 65)

    raise SystemExit(1 if failed else 0)


if __name__ == "__main__":
    main()
