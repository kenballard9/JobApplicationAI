from form_state import compare_form_states


REVIEW_PROPERTIES = {
    "question",
    "role",
    "options"
}


def create_event(field, event_type, action, reason):

    return {
        "key": field["key"],
        "question": field["question"],
        "event_type": event_type,
        "action": action,
        "reason": reason,
        "actionable": field["actionable"],
        "answered": field["answered"],
        "required": field["required"]
    }


def classify_new_field(field):

    if not field["actionable"]:

        return create_event(
            field,
            "field_added",
            "SKIP",
            "New field is not actionable"
        )

    if field["answered"]:

        return create_event(
            field,
            "field_added",
            "PRESERVE",
            "New field already contains an answer"
        )

    return create_event(
        field,
        "field_added",
        "EVALUATE",
        "New unanswered actionable field"
    )


def classify_changed_field(previous, current, changes):

    changed_properties = set(changes)

    # Never process unavailable controls.

    if not current["actionable"]:

        return create_event(
            current,
            "field_unavailable",
            "SKIP",
            "Field is hidden, disabled or readonly"
        )

    # A changed question or changed options
    # may invalidate an existing answer.

    if changed_properties & REVIEW_PROPERTIES:

        if current["answered"]:

            return create_event(
                current,
                "field_definition_changed",
                "REVIEW",
                "Existing answer may no longer be valid"
            )

        return create_event(
            current,
            "field_definition_changed",
            "REEVALUATE",
            "Question or available options changed"
        )

    # Preserve existing answers.

    if current["answered"]:

        return create_event(
            current,
            "field_answered",
            "PRESERVE",
            "Field already contains an answer"
        )

    # Previously unavailable field is now usable.

    if (
        not previous["actionable"]
        and current["actionable"]
    ):

        return create_event(
            current,
            "field_activated",
            "EVALUATE",
            "Previously unavailable field is actionable"
        )

    # Detect cleared answers.

    if (
        previous["answered"]
        and not current["answered"]
    ):

        return create_event(
            current,
            "answer_cleared",
            "REVIEW",
            "Previously answered field was cleared"
        )

    # Detect newly required fields.

    if (
        not previous["required"]
        and current["required"]
    ):

        return create_event(
            current,
            "field_required",
            "EVALUATE",
            "Unanswered field became required"
        )

    return create_event(
        current,
        "field_changed",
        "NO_ACTION",
        "No additional processing required"
    )


def analyze_conditional_changes(previous, current):

    differences = compare_form_states(
        previous,
        current
    )

    previous_fields = {
        field["key"]: field
        for field in previous["fields"]
    }

    current_fields = {
        field["key"]: field
        for field in current["fields"]
    }

    events = []

    # Newly created fields.

    for field in differences["added"]:

        events.append(
            classify_new_field(field)
        )

    # Removed fields.

    for field in differences["removed"]:

        events.append(
            create_event(
                field,
                "field_removed",
                "REMOVE",
                "Field no longer exists"
            )
        )

    # Existing fields that changed.

    for change in differences["changed"]:

        key = change["key"]

        events.append(
            classify_changed_field(
                previous_fields[key],
                current_fields[key],
                change["changes"]
            )
        )

    evaluation_queue = [
        event
        for event in events
        if event["action"] in (
            "EVALUATE",
            "REEVALUATE"
        )
    ]

    manual_review = [
        event
        for event in events
        if event["action"] == "REVIEW"
    ]

    return {
        "has_changed": differences["has_changed"],
        "events": events,
        "evaluation_queue": evaluation_queue,
        "manual_review": manual_review,
        "event_count": len(events),
        "evaluation_count": len(evaluation_queue),
        "manual_review_count": len(manual_review),
        "removed_count": sum(
            event["action"] == "REMOVE"
            for event in events
        ),
        "preserved_count": sum(
            event["action"] == "PRESERVE"
            for event in events
        ),
        "skipped_count": sum(
            event["action"] == "SKIP"
            for event in events
        )
    }
