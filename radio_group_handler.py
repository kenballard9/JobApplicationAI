from copy import deepcopy
from collections import defaultdict

from form_state import (
    capture_form_state,
    create_fingerprint
)


def create_radio_group_key(form_index, name):
    return "radio_group:" + create_fingerprint({
        "form_index": form_index,
        "name": name
    })


def build_radio_group(members):

    first = members[0]

    questions = {
        member.get("question", "").strip()
        for member in members
    }

    labels = [
        member.get("option_label", "").strip()
        for member in members
    ]

    selected = [
        member for member in members
        if member.get("answered")
    ]

    available = [
        member for member in members
        if member.get("actionable")
    ]

    reasons = []

    if not first.get("name", "").strip():
        reasons.append("Missing radio group name")

    if len(questions) != 1 or "" in questions:
        reasons.append("Conflicting question labels")

    if any(not label for label in labels):
        reasons.append("Missing option label")

    if len(set(labels)) != len(labels):
        reasons.append("Duplicate option labels")

    if len(selected) > 1:
        reasons.append("Multiple selected options")

    if len(available) != len(members):
        reasons.append("Unavailable radio options")

    if len(members) < 2:
        reasons.append("Incomplete radio group")

    group = deepcopy(first)

    group.update({
        "key": create_radio_group_key(
            first["form_index"],
            first["name"]
        ),
        "id": "",
        "type": "radio",
        "role": "radiogroup",
        "option_label": "",
        "is_radio_group": True,
        "member_count": len(members),
        "member_keys": sorted(
            member["key"] for member in members
        ),
        "visible": any(
            member["visible"] for member in members
        ),
        "disabled": all(
            member["disabled"] for member in members
        ),
        "readonly": any(
            member["readonly"] for member in members
        ),
        "required": any(
            member["required"] for member in members
        ),
        "answered": bool(selected),
        "selected_option": (
            selected[0]["option_label"]
            if len(selected) == 1
            else None
        ),
        "options": sorted(
            [
                {
                    "label": member["option_label"],
                    "disabled": not member["actionable"],
                    "placeholder": False
                }
                for member in members
            ],
            key=lambda option: option["label"]
        ),
        "requires_manual_review": bool(reasons),
        "review_reasons": reasons,
        "actionable": bool(available) and not reasons
    })

    return group


def group_radio_fields(state):

    groups = defaultdict(list)
    fields = []

    for original in state["fields"]:

        field = deepcopy(original)

        if field.get("type") != "radio":
            fields.append(field)
            continue

        if not field.get("name", "").strip():

            field["actionable"] = False
            field["requires_manual_review"] = True
            field["review_reasons"] = [
                "Missing radio group name"
            ]

            fields.append(field)
            continue

        identity = (
            field["form_index"],
            field["name"]
        )

        groups[identity].append(field)

    for members in groups.values():
        fields.append(build_radio_group(members))

    fields.sort(key=lambda field: field["key"])

    return {
        **deepcopy(state),
        "fields": fields,
        "field_count": len(fields),
        "visible_count": sum(
            field["visible"] for field in fields
        ),
        "actionable_count": sum(
            field["actionable"] for field in fields
        ),
        "answered_count": sum(
            field["answered"] for field in fields
        ),
        "radio_group_count": len(groups),
        "fingerprint": create_fingerprint(fields)
    }


def capture_logical_form_state(page):

    return group_radio_fields(
        capture_form_state(page)
    )
