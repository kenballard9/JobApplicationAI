import re
from form_filler import FIELD_ALIASES


def normalize(text):

    text = str(text or "").lower()

    text = re.sub(
        r"[^a-z0-9]+",
        " ",
        text
    )

    return " ".join(text.split())


def normalize_identifier(text):

    text = re.sub(
        r"([a-z])([A-Z])",
        r"\1 \2",
        str(text or "")
    )

    return normalize(text)



PROTECTED_PROFILE_KEYS = {
    "first_name",
    "last_name",
    "email",
    "phone",
    "address",
    "city",
    "state",
    "zip_code",
    "country",
    "resume_path"
}


ADDITIONAL_ALIASES = {
    "first_name": [
        "legal first name"
    ],
    "last_name": [
        "legal last name"
    ],
    "personal_name": [
        "name",
        "full name",
        "legal name",
        "preferred name",
        "middle name"
    ],
    "phone": [
        "mobile phone",
        "mobile phone number",
        "telephone number"
    ],
    "phone_country_code": [
        "country code",
        "phone country code",
        "dialing code"
    ],
    "city": [
        "location"
    ],
    "address": [
        "address",
        "address line 2",
        "mailing address"
    ],
    "resume_path": [
        "curriculum vitae"
    ],
    "cover_letter": [
        "cover letter",
        "upload cover letter",
        "attach cover letter"
    ],
    "linkedin": [
        "linkedin",
        "linkedin url",
        "linkedin profile",
        "linkedin profile url",
        "linkedin profile link"
    ],
    "github": [
        "github",
        "github url",
        "github profile",
        "github profile url",
        "github profile link"
    ]
}


AUTOCOMPLETE_ALIASES = {
    "given-name": "first_name",
    "family-name": "last_name",
    "additional-name": "personal_name",
    "name": "personal_name",
    "email": "email",
    "tel": "phone",
    "tel-national": "phone",
    "tel-country-code": "phone_country_code",
    "street-address": "address",
    "address-line1": "address",
    "address-line2": "address",
    "address-level2": "city",
    "address-level1": "state",
    "postal-code": "zip_code",
    "country": "country",
    "country-name": "country"
}


def build_alias_lookup():

    lookup = {}

    for profile_key in PROTECTED_PROFILE_KEYS:

        aliases = FIELD_ALIASES.get(
            profile_key, []
        )

        for alias in aliases:
            lookup[normalize(alias)] = profile_key

        lookup[normalize(profile_key)] = profile_key

    for profile_key, aliases in ADDITIONAL_ALIASES.items():

        for alias in aliases:
            lookup[normalize(alias)] = profile_key

    return lookup


ALIAS_LOOKUP = build_alias_lookup()


def classify_primary_field(field):

    def result(protected, category=None,
               source=None, reason=""):

        return {
            "is_primary": protected,
            "category": category,
            "match_source": source,
            "reason": reason
        }

    if not isinstance(field, dict):

        return result(
            False,
            reason="Invalid field metadata"
        )

    # Radio groups and checkboxes are not
    # treated as primary contact fields.

    if (
        field.get("is_radio_group")
        or field.get("type") in ("radio", "checkbox")
    ):
        return result(
            False,
            reason="Screening selection control"
        )

    # Prefer the actual label or question.

    for key in (
        "label",
        "question",
        "aria_label"
    ):

        value = normalize(
            field.get(key) or ""
        )

        if value in ALIAS_LOOKUP:

            return result(
                True,
                ALIAS_LOOKUP[value],
                key,
                "Protected primary field"
            )

    # Recognize dedicated HTML contact types.

    field_type = field.get("type", "")

    if field_type in ("email", "tel", "file"):

        category = {
            "email": "email",
            "tel": "phone",
            "file": "attachment"
        }[field_type]

        return result(
            True,
            category,
            "type",
            "Protected contact or attachment control"
        )

    # Recognize standard browser autocomplete tokens.

    autocomplete = str(
        field.get("autocomplete") or ""
    ).lower().split()

    for token in autocomplete:

        if token in AUTOCOMPLETE_ALIASES:

            return result(
                True,
                AUTOCOMPLETE_ALIASES[token],
                "autocomplete",
                "Protected autocomplete field"
            )

    # Do not let an internal ID override
    # an explicit screening question.

    if any(
        normalize(field.get(key) or "")
        for key in ("label", "question", "aria_label")
    ):
        return result(
            False,
            reason="No exact primary label match"
        )

    # Fall back to metadata for unlabeled fields.

    for key in ("placeholder", "name", "id"):

        if key in ("name", "id"):
            value = normalize_identifier(
                field.get(key) or ""
            )
        else:
            value = normalize(
                field.get(key) or ""
            )

        category = ALIAS_LOOKUP.get(value)

        # Social profiles require a label.

        if category in ("linkedin", "github"):
            continue

        if category:

            return result(
                True,
                category,
                key,
                "Protected primary metadata"
            )

    return result(
        False,
        reason="No primary field match"
    )


def is_primary_field(field):

    return classify_primary_field(field)["is_primary"]
