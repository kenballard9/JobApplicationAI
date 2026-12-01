from radio_group_handler import capture_logical_form_state

from radio_group_safety import RadioGroupSafety

from screening_handler import (
    resolve_option_match,
    identify_screening_question
)


def fill_radio_group(
    page,
    field,
    answer,
    answer_source,
    session_guard
):

    def result(filled, reason):
        return {
            "filled": filled,
            "reason": reason
        }

    try:
        if session_guard.page is not page:
            return result(False, "Wrong browser session")

        if not session_guard.verify_scope()["processing_allowed"]:
            return result(False, "Invalid browser session")

        if not field.get("is_radio_group"):
            return result(False, "Not a logical radio group")

        if field.get("form_index", -1) < 0:
            return result(False, "Missing form identity")

        state = capture_logical_form_state(page)

        matches = [
            item for item in state["fields"]
            if item["key"] == field["key"]
        ]

        if len(matches) != 1:
            return result(False, "Radio group missing or ambiguous")

        current = matches[0]

        safety = getattr(
            session_guard,
            "_targeted_radio_safety",
            None
        )

        if safety is None:
            safety = RadioGroupSafety()
            session_guard._targeted_radio_safety = safety

        safety.observe(state)

        if safety.is_protected(field["key"]):
            return result(
                False,
                safety.get_reason(field["key"])
            )

        for property_name in (
            "name",
            "question",
            "form_index",
            "options",
            "member_keys",
            "member_count"
        ):
            if current.get(property_name) != field.get(property_name):
                return result(
                    False,
                    f"Radio group changed: {property_name}"
                )

        if current.get("answered"):
            return result(False, "Existing selection preserved")

        if not current.get("actionable"):
            return result(False, "Radio group unavailable")

        if current.get("requires_manual_review"):
            return result(False, "Radio group requires review")

        options = [
            option["label"]
            for option in current["options"]
            if not option["disabled"]
        ]

        matched, match_type, reason = resolve_option_match(
            current["question"],
            answer,
            answer_source,
            options,
            field=identify_screening_question(
                current["question"]
            )
        )

        if matched is None:
            return result(False, reason)

        if not session_guard.verify_scope()["processing_allowed"]:
            return result(False, "Session changed")

        outcome = page.evaluate("""
            args => {

                const clean = value =>
                    (value || "").replace(/\\s+/g, " ").trim();

                const referencedLabel = node => clean(
                    (node.getAttribute("aria-labelledby") || "")
                        .split(/\\s+/)
                        .filter(Boolean)
                        .map(id => document.getElementById(id))
                        .filter(Boolean)
                        .map(node => node.innerText)
                        .join(" ")
                );

                const optionLabel = el => clean(
                    Array.from(el.labels || [])
                        .map(node => node.innerText)
                        .join(" ")
                ) || clean(el.getAttribute("aria-label"));

                const questionLabel = el => {
                    const fieldset = el.closest("fieldset");

                    const legend = fieldset
                        ? fieldset.querySelector("legend")
                        : null;

                    const group = el.closest(
                        '[role="radiogroup"], [role="group"]'
                    );

                    return clean(
                        (legend ? legend.innerText : "") ||
                        (group
                            ? referencedLabel(group) ||
                              group.getAttribute("aria-label")
                            : "") ||
                        referencedLabel(el) ||
                        optionLabel(el)
                    );
                };

                const form = document.forms[args.formIndex];

                if (!form) {
                    return false;
                }

                const radios = Array.from(
                    document.querySelectorAll('input[type="radio"]')
                ).filter(el =>
                    el.form === form &&
                    el.name === args.name
                );

                if (radios.length !== args.options.length) {
                    return false;
                }

                if (radios.some(el => el.checked)) {
                    return false;
                }

                for (const el of radios) {
                    const style = getComputedStyle(el);

                    if (
                        !el.isConnected ||
                        el.matches(":disabled") ||
                        el.readOnly ||
                        el.closest('[inert], [aria-disabled="true"]') ||
                        el.getAttribute("aria-readonly") === "true" ||
                        el.getClientRects().length === 0 ||
                        style.visibility !== "visible" ||
                        style.display === "none" ||
                        questionLabel(el) !== args.question
                    ) {
                        return false;
                    }
                }

                const actualOptions = radios
                    .map(optionLabel)
                    .sort();

                const expectedOptions = [...args.options].sort();

                if (
                    JSON.stringify(actualOptions) !==
                    JSON.stringify(expectedOptions)
                ) {
                    return false;
                }

                const matches = radios.filter(
                    el => optionLabel(el) === args.answer
                );

                if (matches.length !== 1) {
                    return false;
                }

                matches[0].click();

                return (
                    matches[0].isConnected &&
                    matches[0].checked &&
                    radios.filter(el => el.checked).length === 1
                );
            }
        """, {
            "formIndex": current["form_index"],
            "name": current["name"],
            "question": current["question"],
            "options": options,
            "answer": matched
        })

        if not outcome:
            safety.block(
                field["key"],
                "Radio selection could not be verified"
            )

            return result(False, "Radio selection rejected or unverified")

        if not session_guard.verify_scope()["processing_allowed"]:
            return result(False, "Session changed after selection")

        final_state = capture_logical_form_state(page)

        safety.observe(final_state)

        verified = [
            item for item in final_state["fields"]
            if item["key"] == field["key"]
            and item.get("answered")
            and item.get("selected_option") == matched
            and item.get("question") == current["question"]
            and item.get("options") == current["options"]
            and item.get("member_keys") == current["member_keys"]
        ]

        if len(verified) != 1:
            safety.block(
                field["key"],
                "Final radio verification failed"
            )

            return result(False, "Final radio verification failed")

        return result(
            True,
            "Radio answer selected and verified"
        )

    except Exception as error:
        return result(
            False,
            f"Radio autofill failed: {type(error).__name__}: {error}"
        )
