import re
import unicodedata


CONDITION_PATTERNS = [
    r"^if\s+(yes|no|other|so|not)\b",
    r"^if\s+you\s+"
    r"(?:answered|selected|chose|responded)"
    r"\s+(?:with\s+)?"
    r"""["']?(yes|no|other)["']?\b""",
    r"^if\s+your\s+"
    r"(?:answer|response|selection)"
    r"\s+(?:is|was)\s+"
    r"""["']?(yes|no|other)["']?\b"""
]


AMBIGUOUS_PATTERNS = [
    r"\bif\b",
    r"\bunless\b",
    r"\botherwise\b",
    r"\bwhen applicable\b",
    r"\bwhere applicable\b",
    r"\bas applicable\b",
    r"\bwhen necessary\b",
    r"\bdepending on\b",
    r"\bprovided that\b",
    r"\bassuming that\b",
    r"\bin the event that\b",
    r"\bprevious answer\b",
    r"\bprevious response\b",
    r"\bprevious selection\b",
    r"\banswer above\b",
    r"\bresponse above\b",
    r"\bselection above\b",
    r"\bquestion above\b",
    r"\bpreceding question\b",
    r"\bselected above\b",
    r"\banswered above\b",
    r"\byour answer to\b",
    r"\byour response to\b"
]


RESTRICTED_PATTERNS = [
    r"\bconsent\b",
    r"\bagree\b",
    r"\bagreement\b",
    r"\backnowledge\b",
    r"\backnowledgment\b",
    r"\battest\b",
    r"\bcertify\b",
    r"\bsignature\b",
    r"\bprivacy policy\b",
    r"\bterms and conditions\b",
    r"\bdisability\b",
    r"\bethnicity\b",
    r"\brace\b",
    r"\bgender\b",
    r"\bveteran\b",
    r"\bcriminal history\b",
    r"\bsecurity clearance\b",
    r"\bsexual orientation\b"
]


def normalize_text(value):

    text = unicodedata.normalize(
        "NFKC",
        str(value or "")
    ).casefold()

    text = (
        text.replace("’", "'")
        .replace("‘", "'")
        .replace("“", '"')
        .replace("”", '"')
    )

    return " ".join(text.split())


def create_result(
    question,
    classification,
    condition=None,
    followup=None,
    reason=None
):

    return {
        "question": question,
        "classification": classification,
        "is_conditional": classification in (
            "CONDITIONAL",
            "AMBIGUOUS"
        ),
        "expected_parent_answer": condition,
        "followup_question": followup,
        "requires_parent_verification": (
            classification == "CONDITIONAL"
        ),
        "requires_manual_review": (
            classification in (
                "AMBIGUOUS",
                "RESTRICTED",
                "INVALID"
            )
        ),
        "automatic_fill_allowed": False,
        "reason": reason
    }


def detect_conditional_intent(question):

    if not isinstance(question, str):

        return create_result(
            question,
            "INVALID",
            reason="Question must be a string"
        )

    normalized = normalize_text(question)

    if not normalized:

        return create_result(
            question,
            "INVALID",
            reason="Question is empty"
        )

    # Restricted language takes priority.

    if any(
        re.search(pattern, normalized)
        for pattern in RESTRICTED_PATTERNS
    ):

        return create_result(
            question,
            "RESTRICTED",
            reason="Restricted question language"
        )

    # Recognize explicitly stated conditions.

    for pattern in CONDITION_PATTERNS:

        match = re.match(pattern, normalized)

        if match is None:
            continue

        condition = match.group(1)

        aliases = {
            "yes": "Yes",
            "no": "No",
            "other": "Other",
            "so": "Yes",
            "not": "No"
        }

        remainder = normalized[match.end():]

        # Require a clear boundary between the
        # condition and the follow-up question.

        separator = re.match(
            r"""^["']?\s*[,:\-–—]\s*""",
            remainder
        )

        if separator is None:

            return create_result(
                question,
                "AMBIGUOUS",
                reason="Unclear conditional boundary"
            )

        followup = remainder[
            separator.end():
        ].strip(" *")

        if not followup or not re.search(
            r"\w", followup
        ):

            return create_result(
                question,
                "AMBIGUOUS",
                reason="Missing follow-up question"
            )

        # Reject additional conditions and
        # potentially conflicting instructions.

        if re.search(
            r"\b(?:if|unless|otherwise|"
            r"depending on|provided that|"
            r"assuming that)\b",
            followup
        ):

            return create_result(
                question,
                "AMBIGUOUS",
                reason="Multiple or nested conditions"
            )

        return create_result(
            question,
            "CONDITIONAL",
            condition=aliases[condition],
            followup=followup,
            reason="Parent answer must be verified"
        )

    # Detect unsupported conditional wording.

    if any(
        re.search(pattern, normalized)
        for pattern in AMBIGUOUS_PATTERNS
    ):

        return create_result(
            question,
            "AMBIGUOUS",
            reason="Unsupported conditional language"
        )

    return create_result(
        question,
        "STANDALONE",
        reason="No recognized conditional language"
    )
