from collections import Counter

from conditional_intent import (
    detect_conditional_intent,
    normalize_text
)


def create_result(
    child_key,
    status,
    parent_key=None,
    candidates=None,
    expected_answer=None,
    reason=None
):

    return {
        "child_key": child_key,
        "status": status,
        "parent_key": parent_key,
        "candidate_keys": candidates or [],
        "expected_parent_answer": expected_answer,
        "requires_manual_review": status in (
            "AMBIGUOUS",
            "INVALID",
            "RESTRICTED"
        ),
        "requires_parent_verification": (
            status == "PARENT_IDENTIFIED"
        ),
        "automatic_fill_allowed": False,
        "reason": reason
    }


def get_option_labels(field):

    labels = []

    for option in field.get("options", []):

        if isinstance(option, str):
            label = option

        elif isinstance(option, dict):

            if (
                option.get("disabled")
                or option.get("placeholder")
            ):
                continue

            label = option.get("label", "")

        else:
            continue

        normalized = normalize_text(label)

        if normalized:
            labels.append(normalized)

    return labels


def is_compatible_parent(
    parent,
    child,
    expected_answer
):

    if parent.get("key") == child.get("key"):
        return False

    if (
        type(parent.get("form_index")) is not int
        or parent["form_index"] < 0
        or parent["form_index"] != child.get("form_index")
    ):
        return False

    if not parent.get("actionable"):
        return False

    if parent.get("requires_manual_review"):
        return False

    if parent.get("type") not in (
        "radio",
        "select-one"
    ) and parent.get("tag") != "select":
        return False

    if parent.get("type") == "radio":
        if not parent.get("is_radio_group"):
            return False

    if parent.get("type") == "select-multiple":
        return False

    intent = detect_conditional_intent(
        parent.get("question")
    )

    if intent["classification"] != "STANDALONE":
        return False

    options = get_option_labels(parent)

    if len(options) < 2:
        return False

    if len(options) != len(set(options)):
        return False

    expected = normalize_text(expected_answer)

    if options.count(expected) != 1:
        return False

    if expected in ("yes", "no"):
        if not {"yes", "no"}.issubset(options):
            return False

    return True


def identify_parent_question(
    child_key,
    fields,
    explicit_parent_key=None
):

    if not isinstance(fields, list):

        return create_result(
            child_key,
            "INVALID",
            reason="Invalid field collection"
        )

    if any(
        not isinstance(field, dict)
        for field in fields
    ):

        return create_result(
            child_key,
            "INVALID",
            reason="Invalid field metadata"
        )

    keys = [
        field.get("key")
        for field in fields
    ]

    if any(
        not isinstance(key, str)
        or not key.strip()
        for key in keys
    ):

        return create_result(
            child_key,
            "INVALID",
            reason="Missing field identity"
        )

    if any(
        count > 1
        for count in Counter(keys).values()
    ):

        return create_result(
            child_key,
            "INVALID",
            reason="Duplicate field identities"
        )

    indexed = {
        field["key"]: field
        for field in fields
    }

    child = indexed.get(child_key)

    if child is None:

        return create_result(
            child_key,
            "INVALID",
            reason="Child question not found"
        )

    intent = detect_conditional_intent(
        child.get("question")
    )

    classification = intent["classification"]

    if classification != "CONDITIONAL":

        return create_result(
            child_key,
            classification,
            reason=intent["reason"]
        )

    expected = intent["expected_parent_answer"]

    if (
        not child.get("actionable")
        or child.get("requires_manual_review")
    ):

        return create_result(
            child_key,
            "AMBIGUOUS",
            expected_answer=expected,
            reason="Child field unavailable or restricted"
        )

    child_order = child.get("document_order")

    if type(child_order) is not int or child_order < 0:

        return create_result(
            child_key,
            "AMBIGUOUS",
            expected_answer=expected,
            reason="Reliable document order unavailable"
        )

    candidates = []

    for field in fields:

        order = field.get("document_order")

        if type(order) is not int or order < 0:
            continue

        if order >= child_order:
            continue

        if is_compatible_parent(
            field,
            child,
            expected
        ):

            candidates.append(field["key"])

    # Explicit references must still satisfy
    # all structural compatibility checks.

    if explicit_parent_key is not None:

        if explicit_parent_key not in candidates:

            return create_result(
                child_key,
                "AMBIGUOUS",
                candidates=candidates,
                expected_answer=expected,
                reason="Explicit parent reference incompatible"
            )

        return create_result(
            child_key,
            "PARENT_IDENTIFIED",
            parent_key=explicit_parent_key,
            candidates=candidates,
            expected_answer=expected,
            reason="Compatible explicit parent reference"
        )

    # Without explicit relationship evidence,
    # candidates are suggestions only.

    if not candidates:

        return create_result(
            child_key,
            "AMBIGUOUS",
            expected_answer=expected,
            reason="No compatible preceding parent"
        )

    if len(candidates) > 1:

        return create_result(
            child_key,
            "AMBIGUOUS",
            candidates=candidates,
            expected_answer=expected,
            reason="Multiple compatible parent questions"
        )

    return create_result(
        child_key,
        "CANDIDATE_FOUND",
        candidates=candidates,
        expected_answer=expected,
        reason="Parent relationship requires confirmation"
    )
