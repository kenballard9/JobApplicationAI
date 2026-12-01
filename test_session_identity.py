from copy import deepcopy

from playwright.sync_api import sync_playwright

from session_identity import SessionIdentityGuard

from radio_group_handler import capture_logical_form_state


passed = 0
failed = 0


HTML = """
<html>
<body>

<form id="application">

    <fieldset>
        <legend>Are you authorized to work?</legend>

        <label>
            <input type="radio"
                   id="auth_yes"
                   name="authorization"
                   value="yes">
            Yes
        </label>

        <label>
            <input type="radio"
                   id="auth_no"
                   name="authorization"
                   value="no">
            No
        </label>
    </fieldset>

    <label for="salary">Desired annual salary</label>

    <input type="number"
           id="salary"
           name="salary">

</form>

<form id="secondary">

    <label for="experience">Years of experience</label>

    <input type="number"
           id="experience"
           name="experience">

</form>

</body>
</html>
"""


def check(description, actual, expected):

    global passed, failed

    if actual == expected:
        passed += 1
        print(f"[PASS] {description}")
    else:
        failed += 1
        print(f"[FAIL] {description}")
        print(f"  Expected: {expected}")
        print(f"  Actual:   {actual}")


def setup(browser):

    page = browser.new_page()
    page.set_content(HTML)

    guard = SessionIdentityGuard(page)

    guard.inspect_state(
        capture_logical_form_state(page)
    )

    return page, guard


def inspect(page, guard):

    return guard.inspect_state(
        capture_logical_form_state(page)
    )


def main():

    print("=" * 60)
    print("SESSION IDENTITY PROTECTION TESTS")
    print("=" * 60)

    with sync_playwright() as playwright:

        browser = playwright.chromium.launch(
            headless=True
        )

        # Normal application activity

        page, guard = setup(browser)

        check("Initial session valid",
              guard.get_status()["valid"], True)

        check("Processing initially allowed",
              guard.get_status()["processing_allowed"],
              True)

        check("Unchanged document remains valid",
              guard.verify_scope()["valid"], True)

        page.locator("#salary").fill("65000")

        check("Normal text entry allowed",
              inspect(page, guard)["valid"], True)

        page.locator("#auth_yes").check()

        check("Normal radio selection allowed",
              inspect(page, guard)["valid"], True)

        # Conditional field creation

        page.evaluate("""
            () => {
                const input = document.createElement("input");
                input.id = "followup";
                input.name = "followup";

                document.getElementById(
                    "application"
                ).appendChild(input);
            }
        """)

        check("New conditional field allowed",
              inspect(page, guard)["valid"], True)

        page.locator("#followup").evaluate(
            "el => el.remove()"
        )

        check("Conditional text field removal allowed",
              inspect(page, guard)["valid"], True)

        # Radio element ID changes

        page.locator("#auth_yes").evaluate(
            "el => el.id = 'new_auth_yes'"
        )

        check("Radio member ID change allowed",
              inspect(page, guard)["valid"], True)

        page.close()

        # Form reordering

        page, guard = setup(browser)

        page.evaluate("""
            () => document.body.prepend(
                document.getElementById("secondary")
            )
        """)

        check("Form reordering detected",
              guard.verify_scope()["valid"], False)

        check("Reordered forms block processing",
              guard.get_status()["processing_allowed"],
              False)

        page.evaluate("""
            () => document.body.prepend(
                document.getElementById("application")
            )
        """)

        check("Restored order remains blocked",
              guard.verify_scope()["valid"], False)

        page.close()

        # Form replacement

        page, guard = setup(browser)

        page.locator("#application").evaluate("""
            el => el.replaceWith(el.cloneNode(true))
        """)

        check("Cloned form replacement detected",
              guard.verify_scope()["valid"], False)

        page.close()

        # Form addition

        page, guard = setup(browser)

        page.evaluate("""
            () => document.body.appendChild(
                document.createElement("form")
            )
        """)

        check("New form detected",
              guard.verify_scope()["valid"], False)

        page.close()

        # Form removal

        page, guard = setup(browser)

        page.locator("#secondary").evaluate(
            "el => el.remove()"
        )

        check("Removed form detected",
              guard.verify_scope()["valid"], False)

        page.close()

        # Form ID modification

        page, guard = setup(browser)

        page.locator("#application").evaluate(
            "el => el.id = 'changed_application'"
        )

        check("Changed form ID detected",
              guard.verify_scope()["valid"], False)

        page.close()

        # Form destination modification

        page, guard = setup(browser)

        page.locator("#application").evaluate("""
            el => el.action = "https://example.test/other"
        """)

        check("Changed form action detected",
              guard.verify_scope()["valid"], False)

        page.close()

        # Renamed radio group

        page, guard = setup(browser)

        page.evaluate("""
            () => {
                document.querySelectorAll(
                    'input[name="authorization"]'
                ).forEach(
                    el => el.name = "new_authorization"
                );
            }
        """)

        check("Renamed radio group detected",
              inspect(page, guard)["valid"], False)

        page.close()

        # Removed radio group

        page, guard = setup(browser)

        page.locator("fieldset").evaluate(
            "el => el.remove()"
        )

        check("Removed radio group detected",
              inspect(page, guard)["valid"], False)

        page.close()

        # Duplicate logical keys

        page, guard = setup(browser)

        snapshot = capture_logical_form_state(page)

        snapshot["fields"].append(
            deepcopy(snapshot["fields"][0])
        )

        check("Duplicate logical keys detected",
              guard.inspect_state(snapshot)["valid"],
              False)

        page.close()

        # Missing logical identity

        page, guard = setup(browser)

        snapshot = capture_logical_form_state(page)
        snapshot["fields"][0]["key"] = ""

        check("Missing logical identity detected",
              guard.inspect_state(snapshot)["valid"],
              False)

        page.close()

        # Invalid snapshot

        page, guard = setup(browser)

        check("Invalid snapshot rejected",
              guard.inspect_state({})["valid"], False)

        page.close()

        # Actual same-URL navigation

        page = browser.new_page()

        page.route(
            "https://example.test/**",
            lambda route: route.fulfill(
                status=200,
                content_type="text/html",
                body=HTML
            )
        )

        page.goto(
            "https://example.test/application"
        )

        guard = SessionIdentityGuard(page)

        original_url = page.url

        page.reload()

        check("Reload retains same URL",
              page.url, original_url)

        check("Same-URL reload detected",
              guard.verify_scope()["valid"], False)

        page.close()

        # URL navigation

        page = browser.new_page()

        page.route(
            "https://example.test/**",
            lambda route: route.fulfill(
                status=200,
                content_type="text/html",
                body=HTML
            )
        )

        page.goto(
            "https://example.test/application"
        )

        guard = SessionIdentityGuard(page)

        page.goto(
            "https://example.test/another"
        )

        check("Navigation detected",
              guard.verify_scope()["valid"], False)

        page.close()

        # Browser page closure

        page, guard = setup(browser)

        page.close()

        check("Closed page detected",
              guard.verify_scope()["valid"], False)

        # Independent sessions

        page, first = setup(browser)

        second = SessionIdentityGuard(page)

        check("Unique session identifiers",
              first.session_id != second.session_id,
              True)

        first.invalidate("Test invalidation")

        check("First session blocked",
              first.get_status()["valid"], False)

        check("Independent session remains valid",
              second.get_status()["valid"], True)

        first.invalidate("Another reason")

        check("Original invalidation reason retained",
              first.get_status()["reason"],
              "Test invalidation")

        page.close()
        browser.close()

    print("\n" + "=" * 60)
    print(f"Tests performed: {passed + failed}")
    print(f"Tests passed:    {passed}")
    print(f"Tests failed:    {failed}")
    print("=" * 60)

    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
