import json

from screening_handler import get_control_metadata
from radio_group_handler import capture_logical_form_state


def verify_live_control(page, field, session_guard):

    def result(valid, reason, control=None):
        return {
            "valid": valid,
            "reason": reason,
            "control": control
        }

    try:
        if session_guard.page is not page:
            return result(False, "Wrong browser session")

        if not session_guard.verify_scope()["processing_allowed"]:
            return result(False, "Invalid browser session")

        state = capture_logical_form_state(page)

        matches = [
            item for item in state["fields"]
            if item["key"] == field["key"]
        ]

        if len(matches) != 1:
            return result(False, "Field missing or ambiguous")

        current = matches[0]

        properties = (
            "id",
            "name",
            "tag",
            "type",
            "role",
            "question",
            "form_index",
            "options"
        )

        for name in properties:
            if current.get(name) != field.get(name):
                return result(
                    False,
                    f"Field property changed: {name}"
                )

        if current.get("answered"):
            return result(False, "Field already answered")

        if not current.get("actionable"):
            return result(False, "Field unavailable")

        if current.get("requires_manual_review"):
            return result(False, "Field protected")

        if not current.get("id"):
            return result(False, "Missing unique control ID")

        if current.get("type") not in (
            "text", "number", "textarea", "select-one"
        ):
            return result(False, "Unsupported control type")

        if current.get("role") == "combobox":
            return result(False, "Custom dropdown unsupported")

        selector = "[id=" + json.dumps(current["id"]) + "]"

        locator = page.main_frame.locator(selector)

        if locator.count() != 1:
            return result(False, "Control ID is not unique")

        control = locator.element_handle(timeout=3000)

        if control is None:
            return result(False, "Control no longer exists")

        metadata = get_control_metadata(control)

        for name in (
            "id", "name", "tag", "type",
            "role", "question", "form_index"
        ):
            if metadata.get(name) != current.get(name):
                return result(
                    False,
                    f"Live metadata changed: {name}"
                )

        available = control.evaluate("""
            el => {
                const style = getComputedStyle(el);

                return (
                    el.isConnected &&
                    !el.matches(":disabled") &&
                    !el.readOnly &&
                    !el.closest(
                        '[inert], [aria-disabled="true"]'
                    ) &&
                    el.getAttribute("aria-readonly") !== "true" &&
                    el.getClientRects().length > 0 &&
                    style.visibility === "visible" &&
                    style.display !== "none" &&
                    String(el.value || "") === ""
                );
            }
        """)

        if not available:
            return result(
                False,
                "Control unavailable or already answered"
            )

        if not session_guard.verify_scope()["processing_allowed"]:
            return result(False, "Session changed")

        return result(
            True,
            "Live control verified",
            control
        )

    except Exception as error:
        return result(
            False,
            f"Verification failed: {type(error).__name__}"
        )
