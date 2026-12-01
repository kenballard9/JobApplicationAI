import json

from radio_group_handler import capture_logical_form_state

from screening_handler import (
    get_control_metadata,
    resolve_option_match,
    identify_screening_question,
    normalize_question
)


def read_dropdown_state(control):

    return control.evaluate("""
        el => {

            const clean = value =>
                String(value || "").trim();

            const parent = el.closest(
                'div[class*="control"]'
            );

            const selected = parent
                ? Array.from(parent.querySelectorAll(
                    '[class*="singleValue"], [class*="multiValue"]'
                )).map(node => clean(node.innerText))
                : [];

            return {
                connected: el.isConnected,
                available:
                    el.isConnected &&
                    !el.matches(":disabled") &&
                    !el.readOnly &&
                    !el.closest(
                        '[inert], [aria-disabled="true"]'
                    ) &&
                    el.getAttribute("aria-readonly") !== "true" &&
                    el.getClientRects().length > 0 &&
                    getComputedStyle(el).visibility === "visible",
                value: clean(el.value),
                text: clean(el.innerText),
                selected: selected.filter(Boolean),
                expanded: el.getAttribute("aria-expanded")
            };
        }
    """)


def has_existing_answer(state):

    return bool(
        state["value"]
        or state["text"]
        or state["selected"]
    )


def get_associated_listbox(page, control):

    ids = (
        (control.get_attribute("aria-controls") or "")
        + " " +
        (control.get_attribute("aria-owns") or "")
    ).split()

    candidates = []

    for listbox_id in dict.fromkeys(ids):

        locator = page.main_frame.locator(
            "[id=" + json.dumps(listbox_id) + "]"
        )

        if locator.count() != 1:
            continue

        if locator.get_attribute("role") != "listbox":
            continue

        if locator.is_visible():
            candidates.append(locator)

    if len(candidates) == 1:
        return candidates[0]

    return None


def get_available_options(listbox):

    options = []

    for option in listbox.locator(
        '[role="option"]'
    ).element_handles():

        available = option.evaluate("""
            el => (
                el.isConnected &&
                !el.matches(":disabled") &&
                !el.closest(
                    '[inert], [aria-disabled="true"]'
                ) &&
                el.getClientRects().length > 0 &&
                getComputedStyle(el).visibility === "visible"
            )
        """)

        if not available:
            continue

        label = option.inner_text().strip()

        if label:
            options.append({
                "label": label,
                "control": option
            })

    return options


def fill_targeted_custom_dropdown(
    page,
    field,
    answer,
    answer_source,
    session_guard
):

    control = None
    opened = False

    def result(filled, reason, preserved=False):

        return {
            "filled": filled,
            "reason": reason,
            "preserved": preserved
        }

    try:

        if session_guard.page is not page:
            return result(False, "Wrong browser session")

        if not session_guard.verify_scope()["processing_allowed"]:
            return result(False, "Invalid browser session")

        if answer is None or not str(answer).strip():
            return result(False, "No verified answer")

        state = capture_logical_form_state(page)

        matches = [
            item for item in state["fields"]
            if item["key"] == field["key"]
        ]

        if len(matches) != 1:
            return result(False, "Field missing or ambiguous")

        current = matches[0]

        properties = (
            "id", "name", "tag", "type",
            "role", "question", "form_index"
        )

        for name in properties:

            if current.get(name) != field.get(name):
                return result(
                    False,
                    f"Field changed: {name}"
                )

        if current.get("role") != "combobox":
            return result(False, "Not a custom combobox")

        if current.get("answered"):
            return result(
                False,
                "Existing answer preserved",
                preserved=True
            )

        if not current.get("actionable"):
            return result(False, "Field unavailable")

        if current.get("requires_manual_review"):
            return result(False, "Protected field")

        if not current.get("id"):
            return result(False, "Unique control ID required")

        locator = page.main_frame.locator(
            "[id=" + json.dumps(current["id"]) + "]"
        )

        if locator.count() != 1:
            return result(False, "Duplicate control ID")

        control = locator.element_handle(timeout=3000)

        if control is None:
            return result(False, "Control no longer exists")

        metadata = get_control_metadata(control)

        for name in properties:

            if metadata.get(name) != current.get(name):
                return result(
                    False,
                    f"Live metadata changed: {name}"
                )

        initial = read_dropdown_state(control)

        if has_existing_answer(initial):
            return result(
                False,
                "Existing dropdown selection preserved",
                preserved=True
            )

        if not initial["available"]:
            return result(False, "Dropdown unavailable")

        if initial["expanded"] != "false":
            return result(
                False,
                "Dropdown must be closed before processing"
            )

        if not session_guard.verify_scope()["processing_allowed"]:
            return result(False, "Session changed")

        control.click(timeout=3000)
        opened = True

        listbox = None
        options = []

        for _ in range(12):

            listbox = get_associated_listbox(page, control)

            if listbox is not None:

                options = get_available_options(listbox)

                if options:
                    break

            page.wait_for_timeout(250)

        if not options:
            return result(False, "No associated options found")

        labels = [
            option["label"]
            for option in options
        ]

        matched, match_type, reason = resolve_option_match(
            current["question"],
            answer,
            answer_source,
            labels,
            field=identify_screening_question(
                current["question"]
            )
        )

        if matched is None:
            return result(False, reason)

        if not session_guard.verify_scope()["processing_allowed"]:
            return result(False, "Session changed")

        metadata = get_control_metadata(control)

        for name in properties:

            if metadata.get(name) != current.get(name):
                return result(False, "Dropdown identity changed")

        live = read_dropdown_state(control)

        if not live["available"]:
            return result(False, "Dropdown became unavailable")

        if has_existing_answer(live):
            return result(
                False,
                "Existing answer preserved",
                preserved=True
            )

        if live["expanded"] != "true":
            return result(False, "Dropdown unexpectedly closed")

        listbox = get_associated_listbox(page, control)

        if listbox is None:
            return result(False, "Associated listbox changed")

        refreshed = get_available_options(listbox)

        if [item["label"] for item in refreshed] != labels:
            return result(False, "Dropdown options changed")

        targets = [
            item for item in refreshed
            if item["label"] == matched
        ]

        if len(targets) != 1:
            return result(False, "Ambiguous selection")

        targets[0]["control"].click(timeout=3000)

        for _ in range(12):

            if not session_guard.verify_scope()["processing_allowed"]:
                return result(False, "Session changed after selection")

            metadata = get_control_metadata(control)

            if any(
                metadata.get(name) != current.get(name)
                for name in properties
            ):
                return result(False, "Control changed after selection")

            actual = read_dropdown_state(control)

            values = [
                actual["value"],
                actual["text"],
                *actual["selected"]
            ]

            if (
                actual["connected"]
                and actual["expanded"] == "false"
                and any(
                    normalize_question(value)
                    == normalize_question(matched)
                    for value in values
                )
            ):
                return result(
                    True,
                    f"Dropdown selection verified: {matched}"
                )

            page.wait_for_timeout(250)

        return result(False, "Selection could not be verified")

    except Exception as error:

        return result(
            False,
            f"Dropdown autofill failed: {type(error).__name__}: {error}"
        )

    finally:

        if opened and control is not None:

            try:

                if (
                    session_guard.verify_scope()["processing_allowed"]
                    and control.get_attribute("aria-expanded") == "true"
                ):
                    control.press("Escape", timeout=1000)

            except Exception:
                pass
