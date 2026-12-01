from playwright.sync_api import sync_playwright

from form_state import (
    capture_form_state,
    compare_form_states,
    get_unanswered_fields
)

from radio_group_handler import capture_logical_form_state
from session_identity import SessionIdentityGuard
from targeted_screening import process_targeted_field


PROFILE = {
    "screening_answers": {
        "willing_to_relocate": "Yes"
    }
}


HTML = """
<form id="application">

    <label for="target">
        Are you willing to relocate?
    </label>

    <div class="select-control">

        <div id="display"></div>

        <input
            id="target"
            name="target"
            role="combobox"
            aria-expanded="false"
            aria-controls="options"
            onclick="openOptions()"
            onkeydown="closeOnEscape(event)"
        >

        <div id="options" role="listbox" hidden>
            <div role="option" onclick="choose(this)">Yes</div>
            <div role="option" onclick="choose(this)">No</div>
        </div>

    </div>

    <label for="unrelated">Unrelated field</label>
    <input id="unrelated" value="Original">

</form>

<script>

    const target = document.getElementById("target");
    const display = document.getElementById("display");
    const options = document.getElementById("options");

    function openOptions() {
        options.hidden = false;
        target.setAttribute("aria-expanded", "true");
    }

    function closeOptions() {
        options.hidden = true;
        target.setAttribute("aria-expanded", "false");
    }

    function closeOnEscape(event) {
        if (event.key === "Escape") {
            closeOptions();
        }
    }

    function setSelection(value) {
        display.innerHTML = "";

        if (value) {
            const selected = document.createElement("div");
            selected.className = "select-singleValue";
            selected.textContent = value;
            display.appendChild(selected);
        }

        target.value = "";
    }

    function choose(option) {
        setSelection(option.innerText.trim());
        closeOptions();
    }

</script>
"""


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

        page = browser.new_page()
        page.set_content(HTML)

        def target_field(state):

            return next(
                field for field in state["fields"]
                if field["id"] == "target"
            )

        print("=" * 65)
        print("REACT-STYLE DROPDOWN STATE TESTS")
        print("=" * 65)

        # Initial empty state

        initial = capture_form_state(page)
        field = target_field(initial)

        check(
            "Empty dropdown is unanswered",
            not field["answered"]
        )

        check(
            "Empty dropdown is actionable",
            field["actionable"]
        )

        check(
            "Empty dropdown appears in unanswered fields",
            any(
                item["key"] == field["key"]
                for item in get_unanswered_fields(initial)
            )
        )

        # Separately displayed selection

        page.evaluate("setSelection('No')")

        selected = capture_form_state(page)

        check(
            "Displayed selection recognized",
            target_field(selected)["answered"]
        )

        check(
            "Underlying input remains empty",
            page.locator("#target").input_value() == ""
        )

        check(
            "Field identity remains unchanged",
            target_field(selected)["key"] == field["key"]
        )

        check(
            "Selection changes fingerprint",
            initial["fingerprint"] != selected["fingerprint"]
        )

        check(
            "Selection change detected",
            compare_form_states(initial, selected)["has_changed"]
        )

        check(
            "Answered dropdown excluded from unanswered fields",
            not any(
                item["key"] == field["key"]
                for item in get_unanswered_fields(selected)
            )
        )

        # Existing selection protection

        guard = SessionIdentityGuard(page)

        result = process_targeted_field(
            page,
            PROFILE,
            field["key"],
            guard,
            auto_fill=True
        )

        check(
            "Existing displayed answer preserved",
            result["status"] == "PRESERVED"
        )

        check(
            "Existing No answer not overwritten",
            page.locator("#display").inner_text() == "No"
        )

        check(
            "Unrelated field remains unchanged",
            page.locator("#unrelated").input_value() == "Original"
        )

        # Cleared selection

        page.evaluate("setSelection('')")

        cleared = capture_form_state(page)

        check(
            "Cleared selection recognized",
            not target_field(cleared)["answered"]
        )

        check(
            "Clearing selection detected",
            compare_form_states(selected, cleared)["has_changed"]
        )

        # Placeholder protection

        page.evaluate("""
            document.getElementById("display").innerHTML =
                '<div class="select-placeholder">Select...</div>';
        """)

        check(
            "Placeholder is not an answer",
            not target_field(
                capture_form_state(page)
            )["answered"]
        )

        # Hidden selection

        page.evaluate("""
            setSelection("No");
            document.querySelector(
                ".select-singleValue"
            ).style.display = "none";
        """)

        check(
            "Hidden selection ignored by form state",
            not target_field(
                capture_form_state(page)
            )["answered"]
        )

        # Multiple displayed selections

        page.evaluate("""
            document.getElementById("display").innerHTML =
                '<div class="select-multiValue">Option A</div>' +
                '<div class="select-multiValue">Option B</div>';
        """)

        check(
            "Existing multiple selections recognized",
            target_field(
                capture_form_state(page)
            )["answered"]
        )

        page.evaluate("setSelection('')")

        # Fresh session for autofill

        page.close()
        page = browser.new_page()
        page.set_content(HTML)

        guard = SessionIdentityGuard(page)

        logical = capture_logical_form_state(page)
        key = target_field(logical)["key"]

        result = process_targeted_field(
            page,
            PROFILE,
            key,
            guard,
            auto_fill=True
        )

        check(
            "React-style dropdown autofill succeeds",
            result["status"] == "FILLED"
        )

        check(
            "Correct displayed answer selected",
            page.locator("#display").inner_text() == "Yes"
        )

        check(
            "Input remains empty after selection",
            page.locator("#target").input_value() == ""
        )

        check(
            "Autofilled dropdown recognized as answered",
            target_field(
                capture_form_state(page)
            )["answered"]
        )

        check(
            "Dropdown closes after selection",
            page.locator("#target").get_attribute(
                "aria-expanded"
            ) == "false"
        )

        # Repeated processing

        repeated = process_targeted_field(
            page,
            PROFILE,
            key,
            guard,
            auto_fill=True
        )

        check(
            "Repeated processing preserves answer",
            repeated["status"] == "PRESERVED"
        )

        check(
            "Repeated processing leaves selection unchanged",
            page.locator("#display").inner_text() == "Yes"
        )

        check(
            "Unrelated field remains protected",
            page.locator("#unrelated").input_value() == "Original"
        )

        final = capture_form_state(page)

        check(
            "Final form state is stable",
            not compare_form_states(
                final,
                capture_form_state(page)
            )["has_changed"]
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
