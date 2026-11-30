import re
from decimal import Decimal


AMOUNT = r"\$\s*(\d[\d,]*(?:\.\d{1,2})?)\s*([kK])?"

RANGE_PATTERN = (
    AMOUNT
    + r"\s*(?:-|–|—|to)\s*"
    + AMOUNT
)

HOURLY_PATTERN = (
    r"\b(?:per hour|an hour|hourly)\b|/\s*(?:hr|hour)\b"
)

ANNUAL_PATTERN = (
    r"\b(?:per year|annually|annual|yearly|per annum)\b"
    r"|/\s*(?:yr|year)\b"
)


def parse_amount(number, suffix):

    amount = Decimal(number.replace(",", ""))

    if suffix and suffix.lower() == "k":
        amount *= 1000

    return amount


def create_result(
    question,
    minimum=None,
    maximum=None,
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
        "annual_minimum": minimum,
        "annual_maximum": maximum,
        "frequency": frequency,
        "decision": decision,
        "answer": answers[decision],
        "reason": reason,
        "requires_manual_review": decision == "MANUAL REVIEW"
    }


def evaluate_compensation(question, profile):

    preferences = profile.get(
        "compensation_preferences", {}
    )

    if not preferences:
        return create_result(
            question,
            reason="Compensation preferences missing"
        )

    text = str(question or "").lower()

    # Do not assume foreign currencies are USD.
    if re.search(
        r"\b(?:cad|aud|nzd|eur|gbp|inr)\b|[£€]",
        text
    ):
        return create_result(
            question,
            reason="Unsupported currency"
        )

    # Do not interpret legal agreements or acceptance
    # of binding employment offers.
    if re.search(
        r"\b(?:agree|consent|attest|contract|"
        r"binding|signature|accept this offer)\b",
        text
    ):
        return create_result(
            question,
            reason="Employment agreement requires review"
        )

    # Unsupported payment periods.
    if re.search(
        r"\b(?:monthly|weekly|daily|biweekly|"
        r"per month|per week|per day)\b",
        text
    ):
        return create_result(
            question,
            reason="Unsupported payment frequency"
        )

    # Commission preference.
    if "commission" in text:

        if not preferences.get("accept_commission"):
            return create_result(
                question,
                decision="REJECT",
                reason="Commission positions not accepted"
            )

    # Variable compensation cannot establish base pay.
    if re.search(
        r"\b(?:ote|on.target earnings|"
        r"total compensation|commission.only|"
        r"uncapped earnings|earning potential)\b",
        text
    ):
        return create_result(
            question,
            reason="Guaranteed base compensation unclear"
        )

    amounts = list(re.finditer(AMOUNT, text))

    if not amounts:
        return create_result(
            question,
            reason="No supported compensation amount found"
        )

    if len(amounts) > 2:
        return create_result(
            question,
            reason="Multiple compensation amounts"
        )

    # Reject open-ended or qualified amounts.
    if re.search(
        r"\b(?:up to|starting at|at least|"
        r"more than|less than|depending on)\b",
        text
    ):
        return create_result(
            question,
            reason="Compensation amount is qualified"
        )

    range_match = re.search(RANGE_PATTERN, text)

    if range_match and len(amounts) == 2:

        low = parse_amount(
            range_match.group(1),
            range_match.group(2)
        )

        high = parse_amount(
            range_match.group(3),
            range_match.group(4)
        )

    elif len(amounts) == 1:

        low = parse_amount(
            amounts[0].group(1),
            amounts[0].group(2)
        )

        high = low

    else:

        return create_result(
            question,
            reason="Unrecognized compensation range"
        )

    if low <= 0 or high < low:

        return create_result(
            question,
            reason="Invalid compensation range"
        )

    hourly = bool(re.search(HOURLY_PATTERN, text))
    annual = bool(re.search(ANNUAL_PATTERN, text))

    if hourly and annual:

        return create_result(
            question,
            reason="Conflicting payment frequencies"
        )

    if hourly:

        if not preferences.get("accept_hourly"):

            return create_result(
                question,
                frequency="hourly",
                decision="REJECT",
                reason="Hourly positions not accepted"
            )

        # Explicit alternative work schedules need review.
        if re.search(
            r"\b(?:part.time|variable hours|"
            r"hours per week|hours/week)\b",
            text
        ):
            return create_result(
                question,
                reason="Work schedule requires review"
            )

        multiplier = (
            preferences.get("hours_per_week", 40)
            * preferences.get("weeks_per_year", 52)
        )

        low *= multiplier
        high *= multiplier

        frequency = "hourly"

    elif annual:

        frequency = "annual"

    else:

        return create_result(
            question,
            reason="Payment frequency not confirmed"
        )

    # Require explicit base compensation wording
    # when commission or bonuses are mentioned.
    if re.search(r"\b(?:commission|bonus)\b", text):

        if not re.search(r"\bbase\b", text):

            return create_result(
                question,
                reason="Base salary not confirmed"
            )

    minimum = Decimal(
        str(preferences["minimum_annual_base_salary"])
    )

    if low >= minimum:

        decision = "ACCEPT"
        reason = "Entire range meets minimum salary"

    elif high < minimum:

        decision = "REJECT"
        reason = "Entire range below minimum salary"

    elif preferences.get("accept_overlapping_ranges"):

        decision = "ACCEPT"
        reason = "Range overlaps acceptable minimum"

    else:

        decision = "MANUAL REVIEW"
        reason = "Range crosses minimum salary"

    return create_result(
        question,
        minimum=float(low),
        maximum=float(high),
        frequency=frequency,
        decision=decision,
        reason=reason
    )
