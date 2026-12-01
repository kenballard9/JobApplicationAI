from radio_group_handler import capture_logical_form_state
from primary_field_handler import classify_primary_field
from conditional_intent import detect_conditional_intent
from screening_handler import (
    resolve_screening_answer,
    resolve_option_match,
    identify_screening_question,
    get_control_metadata
)


def process_targeted_field(
    page,
    profile,
    field_key,
    session_guard,
    job_context=None,
    auto_fill=False,
    navigation_guard=None
):

    def result(status, reason, answer=None, source=None):
        return {
            "field_key": field_key,
            "status": status,
            "reason": reason,
            "answer": answer,
            "answer_source": source,
            "filled": status == "FILLED"
        }

    try:
        if session_guard.page is not page:
            return result("MANUAL_REVIEW", "Wrong browser session")

        if not session_guard.verify_scope()["processing_allowed"]:
            return result("MANUAL_REVIEW", "Invalid session")

        state = capture_logical_form_state(page)

        matches = [
            field for field in state["fields"]
            if field["key"] == field_key
        ]

        if len(matches) != 1:
            return result(
                "MANUAL_REVIEW",
                "Field identity is missing or ambiguous"
            )

        if navigation_guard is not None:

            if navigation_guard.page is not page:

                return result(
                    "SECURITY_BLOCKED",
                    "Navigation guard page mismatch"
                )

            security = navigation_guard.verify()

            if not security["valid"]:

                return result(
                    "SECURITY_BLOCKED",
                    security["reason"]
                )

        field = matches[0]

        # Protect primary fields before attempting
        # screening answer retrieval or browser writes.

        primary = classify_primary_field(field)

        if primary["is_primary"]:

            return result(
                "SKIPPED",
                "Protected primary field: "
                + str(primary["category"])
            )

        if field.get("answered"):
            return result("PRESERVED", "Existing answer preserved")

        if field.get("requires_manual_review"):
            return result("MANUAL_REVIEW", "Protected field")

        if not field.get("actionable"):
            return result("SKIPPED", "Field unavailable")

        question = field.get("question", "")

        intent = detect_conditional_intent(question)

        if intent["classification"] != "STANDALONE":
            return result(
                "MANUAL_REVIEW",
                "Conditional or restricted question"
            )

        is_custom = field.get("role") == "combobox"

        is_radio = field.get("is_radio_group") is True

        if not is_radio and not is_custom and field.get("type") not in (
            "text", "number", "textarea", "select-one"
        ):
            return result(
                "MANUAL_REVIEW",
                "Unsupported control type"
            )

        if not is_radio and not field.get("id"):
            return result(
                "MANUAL_REVIEW",
                "Unique control ID required"
            )

        answer, source, reason = resolve_screening_answer(
            question,
            profile,
            job_context=job_context
        )

        if answer is None:
            return result("NO_ANSWER", reason)

        if not auto_fill:
            return result(
                "ANSWER_FOUND",
                reason,
                answer,
                source
            )

        if is_custom:
            from custom_dropdown_filler import fill_targeted_custom_dropdown

            outcome = fill_targeted_custom_dropdown(
                page,
                field,
                answer,
                source,
                session_guard
            )

            if outcome.get("preserved"):
                return result(
                    "PRESERVED",
                    outcome["reason"]
                )

        elif is_radio:
            from radio_group_filler import fill_radio_group

            outcome = fill_radio_group(
                page,
                field,
                answer,
                source,
                session_guard
            )

        else:
            from native_control_filler import fill_native_control

            outcome = fill_native_control(
                page,
                field,
                answer,
                source,
                session_guard
            )

        return result(
            "FILLED" if outcome["filled"] else "FAILED",
            outcome["reason"],
            answer,
            source
        )

    except Exception as error:
        return result(
            "FAILED",
            f"{type(error).__name__}: {error}"
        )
