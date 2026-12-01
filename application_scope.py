from primary_field_handler import classify_primary_field
from radio_group_handler import capture_logical_form_state


REQUIRED_CATEGORIES = {
    "first_name",
    "last_name",
    "email"
}


def identify_application_scope(fields):

    result = {
        "verified": False,
        "form_index": None,
        "candidate_count": 0,
        "field_keys": [],
        "candidates": [],
        "reason": None
    }

    if not isinstance(fields, list):

        result["reason"] = "Invalid field collection"
        return result

    forms = {}

    for field in fields:

        if not isinstance(field, dict):

            result["reason"] = "Invalid field metadata"
            return result

        index = field.get("form_index")

        if type(index) is not int or index < 0:
            continue

        forms.setdefault(index, []).append(field)

    candidates = []

    for index, members in forms.items():

        categories = set()

        for field in members:

            if not field.get("visible"):
                continue

            if field.get("disabled"):
                continue

            classification = classify_primary_field(field)

            if classification["is_primary"]:

                categories.add(
                    classification["category"]
                )

        if REQUIRED_CATEGORIES.issubset(categories):

            candidates.append({
                "form_index": index,
                "primary_categories": sorted(categories),
                "field_count": len(members)
            })

    result["candidates"] = candidates
    result["candidate_count"] = len(candidates)

    if not candidates:

        result["reason"] = (
            "No identifiable application form"
        )

        return result

    if len(candidates) != 1:

        result["reason"] = (
            "Multiple possible application forms"
        )

        return result

    index = candidates[0]["form_index"]

    keys = [
        field.get("key")
        for field in forms[index]
    ]

    if any(
        not isinstance(key, str) or not key.strip()
        for key in keys
    ) or len(keys) != len(set(keys)):

        result["reason"] = (
            "Invalid or duplicate field identities"
        )

        return result

    result.update({
        "verified": True,
        "form_index": index,
        "field_keys": keys,
        "reason": "Unique application form candidate"
    })

    return result


def detect_application_scope(page):

    try:

        state = capture_logical_form_state(page)

        return identify_application_scope(
            state["fields"]
        )

    except Exception:

        return {
            "verified": False,
            "form_index": None,
            "candidate_count": 0,
            "field_keys": [],
            "candidates": [],
            "reason": "Unable to inspect application form"
        }


def is_field_in_scope(field, scope):

    if not isinstance(field, dict):
        return False

    if not isinstance(scope, dict):
        return False

    if scope.get("verified") is not True:
        return False

    return (
        field.get("form_index") == scope.get("form_index")
        and field.get("key") in scope.get("field_keys", [])
    )
