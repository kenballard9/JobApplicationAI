from playwright.sync_api import sync_playwright
from form_identity_guard import FormIdentityGuard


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

    guard = FormIdentityGuard(page)

    return page, guard


def cleanup(page, guard):

    guard.close()
    page.close()


def main():

    print("=" * 65)
    print("PERSISTENT FORM IDENTITY TESTS")
    print("=" * 65)

    with sync_playwright() as playwright:

        browser = playwright.chromium.launch(
            headless=True
        )

        try:

            print("\nSCENARIO 1: Initial verification")

            page, guard = create_session(browser)

            check("Original form verified",
                  guard.verify()["valid"], True)

            check("Correct form index",
                  guard.get_status()["form_index"], 0)

            check("Processing permitted",
                  guard.get_status()["processing_allowed"],
                  True)

            cleanup(page, guard)


            print("\nSCENARIO 2: Form replacement")

            page, guard = create_session(browser)

            page.evaluate("""
                () => {
                    const form = document.getElementById(
                        "application"
                    );
                    form.replaceWith(form.cloneNode(true));
                }
            """)

            check("Identical replacement rejected",
                  guard.verify()["valid"], False)

            check("Processing blocked",
                  guard.get_status()["processing_allowed"],
                  False)

            cleanup(page, guard)


            print("\nSCENARIO 3: Form removal")

            page, guard = create_session(browser)

            page.evaluate("""
                () => {
                    document.getElementById(
                        "application"
                    ).remove();
                }
            """)

            check("Removed form rejected",
                  guard.verify()["valid"], False)

            check("Processing blocked",
                  guard.get_status()["processing_allowed"],
                  False)

            cleanup(page, guard)


            print("\nSCENARIO 4: Form reordering")

            page, guard = create_session(browser)

            page.evaluate("""
                () => {
                    const newsletter =
                        document.getElementById("newsletter");

                    const application =
                        document.getElementById("application");

                    document.body.insertBefore(
                        newsletter,
                        application
                    );
                }
            """)

            check("Reordered form rejected",
                  guard.verify()["valid"], False)

            cleanup(page, guard)


            print("\nSCENARIO 5: Dynamic field insertion")

            page, guard = create_session(browser)

            page.evaluate("""
                () => {
                    document.getElementById(
                        "application"
                    ).insertAdjacentHTML(
                        "beforeend",
                        '<input id="dynamic_field">'
                    );
                }
            """)

            check("Original form remains valid",
                  guard.verify()["valid"], True)

            control = page.locator(
                "#dynamic_field"
            ).element_handle()

            check("Dynamic control belongs to form",
                  guard.verify_control(control)["valid"],
                  True)

            cleanup(page, guard)


            print("\nSCENARIO 6: Control ownership")

            page, guard = create_session(browser)

            control = page.locator(
                "#salary"
            ).element_handle()

            check("Application control accepted",
                  guard.verify_control(control)["valid"],
                  True)

            control = page.locator(
                "#newsletter_email"
            ).element_handle()

            check("Unrelated control rejected",
                  guard.verify_control(control)["valid"],
                  False)

            check("Processing blocked",
                  guard.get_status()["processing_allowed"],
                  False)

            cleanup(page, guard)


            print("\nSCENARIO 7: Disconnected control")

            page, guard = create_session(browser)

            control = page.locator(
                "#salary"
            ).element_handle()

            page.locator("#salary").evaluate(
                "element => element.remove()"
            )

            check("Disconnected control rejected",
                  guard.verify_control(control)["valid"],
                  False)

            cleanup(page, guard)


            print("\nSCENARIO 8: Historical invalidation")

            page, guard = create_session(browser)

            page.evaluate("""
                () => {
                    window.savedForm =
                        document.getElementById("application");

                    window.savedForm.remove();
                }
            """)

            check("Missing original form rejected",
                  guard.verify()["valid"], False)

            page.evaluate("""
                () => {
                    document.body.prepend(window.savedForm);
                }
            """)

            check("Restored form remains blocked",
                  guard.verify()["valid"], False)

            cleanup(page, guard)


            print("\nSCENARIO 9: Browser closure")

            page, guard = create_session(browser)

            page.close()

            check("Closed page rejected",
                  guard.verify()["valid"], False)

            check("Processing blocked",
                  guard.get_status()["processing_allowed"],
                  False)

            guard.close()


            print("\nSCENARIO 10: Guard cleanup")

            page, guard = create_session(browser)

            guard.close()

            check("Closed guard invalidated",
                  guard.verify()["valid"], False)

            check("Form handle released",
                  guard.form_handle, None)

            check("Processing blocked",
                  guard.get_status()["processing_allowed"],
                  False)

            page.close()

        finally:

            browser.close()

    print("\n" + "=" * 65)
    print("FORM IDENTITY TEST SUMMARY")
    print("=" * 65)
    print(f"Tests performed: {passed + failed}")
    print(f"Tests passed:    {passed}")
    print(f"Tests failed:    {failed}")
    print("=" * 65)

    raise SystemExit(1 if failed else 0)


if __name__ == "__main__":
    main()
