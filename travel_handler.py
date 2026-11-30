import re
from decimal import Decimal


NUMBER = r"\d+(?:\.\d+)?"

PERCENTAGE_RANGE = (
    rf"({NUMBER})\s*%?\s*"
    rf"(?:-|–|—|to)\s*"
    rf"({NUMBER})\s*(?:%|percent\b)"
)

SINGLE_PERCENTAGE = (
    rf"({NUMBER})\s*(?:%|percent\b)"
)


def create_result(
    question,
    minimum=None,
    maximum=None,
    travel_types=None,
    frequency=None,
    decision="MANUAL REVIEW",
    reason=None
):

    answers = {
        "ACCEPT": "Yes",
        "REJECT": "No",
        "MANUAL REVIEW": None
    }

    return {
        "question": question,
        "minimum_travel_percentage": minimum,
        "maximum_travel_percentage": maximum,
        "travel_types": travel_types or [],
        "frequency": frequency,
        "decision": decision,
        "answer": answers[decision],
        "reason": reason,
        "requires_manual_review": (
            decision == "MANUAL REVIEW"
        )
    }


def evaluate_travel(question, profile):

    preferences = profile.get(
        "travel_preferences", {}
    )

    required_preferences = {
        "maximum_travel_percentage",
        "accept_domestic",
        "accept_international",
        "accept_overnight",
        "accept_occasional",
        "accept_unspecified"
    }

    if not required_preferences.issubset(preferences):

        return create_result(
            question,
            reason="Travel preferences missing"
        )

    try:

        allowed_maximum = Decimal(
            str(preferences["maximum_travel_percentage"])
        )

        if not allowed_maximum.is_finite():
            raise ValueError("Invalid travel maximum")

        if not 0 <= allowed_maximum <= 100:
            raise ValueError("Invalid travel maximum")

        for key in required_preferences - {
            "maximum_travel_percentage"
        }:

            if type(preferences[key]) is not bool:
                raise ValueError("Invalid travel preference")

    except Exception:

        return create_result(
            question,
            reason="Invalid travel preferences"
        )

    text = " ".join(
        str(question or "").lower().strip().split()
    )

    text = text.rstrip("*").strip()

    if not re.search(
        r"\b(?:travel|traveling|travelling|trips?)\b",
        text
    ):

        return create_result(
            question,
            reason="No travel requirement detected"
        )

    # Legal agreements, negations, and conditional
    # requirements must not be interpreted automatically.
    if re.search(
        r"\b(?:agree|consent|attest|certify|"
        r"contract|binding|signature|unless|"
        r"except|not|never|if|"
        r"depending on|subject to)\b",
        text
    ):

        return create_result(
            question,
            reason="Restricted or conditional requirement"
        )

    # Do not answer combined employment requirements.
    if re.search(
        r"\b(?:relocate|relocation|"
        r"driver.s license|passport|"
        r"personal vehicle|weekends?|"
        r"holidays?|on.call|overtime|"
        r"background check|security clearance)\b",
        text
    ):

        return create_result(
            question,
            reason="Additional employment requirement"
        )

    # Trip counts cannot reliably establish
    # a percentage without knowing trip duration.
    if re.search(
        r"\b(?:daily|weekly|monthly|"
        r"quarterly|annually|"
        r"per day|per week|per month|"
        r"per quarter|per year|"
        r"each week|each month|each year|"
        r"twice|once|every)\b",
        text
    ):

        return create_result(
            question,
            reason="Trip frequency requires review"
        )

    # Open-ended percentages are ambiguous.
    if re.search(
        r"\b(?:at least|more than|"
        r"or more|minimum of|"
        r"less than|approximately|"
        r"around|about|roughly)\b",
        text
    ):

        return create_result(
            question,
            reason="Qualified travel percentage"
        )

    if re.search(
        r"(?:^|\s)-\s*\d",
        text
    ):

        return create_result(
            question,
            reason="Invalid negative travel percentage"
        )

    if re.search(
        r"\d,\d|\d+\.\d+\.\d+",
        text
    ):

        return create_result(
            question,
            reason="Malformed numeric requirement"
        )

    travel_types = []

    if re.search(
        r"\b(?:domestic|within the united states|"
        r"within the usa|within the us)\b",
        text
    ):

        travel_types.append("domestic")

    if re.search(
        r"\b(?:international|overseas|"
        r"abroad|global|worldwide|"
        r"outside the united states|"
        r"outside the usa|outside the us)\b",
        text
    ):

        travel_types.append("international")

    if re.search(r"\bovernight\b", text):

        travel_types.append("overnight")

    occasional = bool(
        re.search(
            r"\b(?:occasional|occasionally)\b",
            text
        )
    )

    if re.search(
        r"\b(?:frequent|frequently|"
        r"extensive|heavy|constant|"
        r"regular|regularly)\b",
        text
    ):

        return create_result(
            question,
            travel_types=travel_types,
            reason="Unquantified travel frequency"
        )

    low = None
    high = None

    ranges = list(
        re.finditer(PERCENTAGE_RANGE, text)
    )

    percentages = list(
        re.finditer(SINGLE_PERCENTAGE, text)
    )

    if len(ranges) == 1:

        match = ranges[0]

        remaining = (
            text[:match.start()]
            + text[match.end():]
        )

        if re.search(SINGLE_PERCENTAGE, remaining):

            return create_result(
                question,
                reason="Multiple travel requirements"
            )

        low = Decimal(match.group(1))
        high = Decimal(match.group(2))

    elif len(ranges) > 1:

        return create_result(
            question,
            reason="Multiple travel ranges"
        )

    elif len(percentages) == 1:

        amount = Decimal(
            percentages[0].group(1)
        )

        if re.search(r"\bup to\b", text):

            low = Decimal("0")
            high = amount

        else:

            low = amount
            high = amount

    elif len(percentages) > 1:

        return create_result(
            question,
            reason="Multiple travel percentages"
        )

    # Reject numeric requirements that were not
    # fully accounted for by the percentage parser.
    remaining = re.sub(PERCENTAGE_RANGE, "", text)
    remaining = re.sub(SINGLE_PERCENTAGE, "", remaining)

    if re.search(r"\d|%", remaining):

        return create_result(
            question,
            reason="Unsupported numeric travel requirement"
        )

    if low is not None:

        if low < 0 or high > 100 or high < low:

            return create_result(
                question,
                reason="Invalid travel percentage"
            )

        frequency = "percentage"

    elif occasional:

        frequency = "occasional"

    else:

        frequency = "unspecified"

    def decision_result(decision, reason):

        return create_result(
            question,
            minimum=float(low) if low is not None else None,
            maximum=float(high) if high is not None else None,
            travel_types=travel_types,
            frequency=frequency,
            decision=decision,
            reason=reason
        )

    # Check explicitly stated travel restrictions.
    for travel_type in travel_types:

        preference_key = f"accept_{travel_type}"

        if not preferences[preference_key]:

            return decision_result(
                "REJECT",
                f"{travel_type.title()} travel not accepted"
            )

    if high is not None and high > allowed_maximum:

        return decision_result(
            "REJECT",
            "Travel exceeds maximum acceptable percentage"
        )

    if allowed_maximum == 0 and (
        high is None or high > 0
    ):

        return decision_result(
            "REJECT",
            "Travel is not accepted"
        )

    if occasional and not preferences["accept_occasional"]:

        return decision_result(
            "REJECT",
            "Occasional travel not accepted"
        )

    if frequency == "unspecified":

        if not preferences["accept_unspecified"]:

            return decision_result(
                "REJECT",
                "Unspecified travel not accepted"
            )

    return decision_result(
        "ACCEPT",
        "Travel requirement meets configured preferences"
    )
