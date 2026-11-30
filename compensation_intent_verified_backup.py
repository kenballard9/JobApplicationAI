import re

from compensation_handler import evaluate_compensation


APPROVED_QUESTIONS = {
    "are you comfortable with this salary",
    "are you comfortable with this salary range",
    "are you comfortable with this compensation",
    "are you comfortable with this compensation range",
    "are you comfortable with this pay rate",
    "are you comfortable with this hourly rate",
    "are you comfortable with this pay range",
    "are you comfortable moving forward with this compensation range",
    "are you comfortable moving forward with this salary range",
    "does this salary meet your expectations",
    "does this salary range meet your expectations",
    "does this compensation range meet your expectations",
    "does this pay rate meet your expectations",
    "is this salary range acceptable to you",
    "is this compensation range acceptable to you",
    "is this pay rate acceptable to you",
    "are you willing to proceed with this salary range",
    "are you willing to proceed with this compensation range"
}


RESTRICTED_PATTERNS = [
    r"\bcurrent salary\b",
    r"\bprevious salary\b",
    r"\bsalary history\b",
    r"\bcurrent compensation\b",
    r"\bprevious compensation\b",
    r"\bdesired salary\b",
    r"\bdesired annual salary\b",
    r"\bexpected salary\b",
    r"\bminimum salary\b",
    r"\baccept.{0,30}\boffer\b",
    r"\bemployment agreement\b",
    r"\bcontract\b",
    r"\bconsent\b",
    r"\bagree\b",
    r"\bcertify\b",
    r"\battest\b",
    r"\bnegotiate\b",
    r"\bnot\b",
    r"\bunless\b",
    r"\bexcept\b"
]


MONEY = (
    r"\$\s*"
    r"(?:\d{1,3}(?:,\d{3})+|\d+)"
    r"(?:\.\d{1,2})?"
    r"\s*k?"
)

PAY_RANGE = (
    MONEY
    + r"(?:\s*(?:-|–|—|to)\s*"
    + MONEY
    + r")?"
)

PAY_PERIOD = (
    r"(?:per year|annually|per hour|an hour|"
    r"/hr|/hour|/yr|/year)"
)

PAY_LABEL = (
    r"(?:(?:the|our)\s+)?"
    r"(?:(?:anticipated|advertised|offered)\s+)?"
    r"(?:(?:annual|hourly)\s+)?"
    r"(?:base\s+)?"
    r"(?:salary|compensation|pay|wage)"
    r"(?:\s+(?:range|rate))?"
    r"(?:\s+for this position)?"
    r"\s*(?:is|will be|:)\s*"
)

PAY_STATEMENT = (
    PAY_LABEL
    + PAY_RANGE
    + r"(?:\s*" + PAY_PERIOD + r")?"
    + r"(?:\s+plus\s+(?:commission|bonus))?"
)


def normalize_text(value):

    text = str(value or "").lower().strip()

    return " ".join(text.split())


def manual_review(question, reason):

    return {
        "question": question,
        "intent": "manual_review",
        "answer": None,
        "source": None,
        "reason": reason,
        "requires_manual_review": True
    }


def detect_compensation_intent(question):

    text = normalize_text(question)

    # Remove trailing required-field markers.
    text = re.sub(r"\s*\*+\s*$", "", text)

    for pattern in RESTRICTED_PATTERNS:

        if re.search(pattern, text):

            return {
                "matched": False,
                "reason": "Restricted or unsupported intent"
            }

    # Require a separate compensation statement
    # followed by a recognized screening question.
    match = re.fullmatch(
        r"(.+?)[.!]\s+([^.!?]+)\??",
        text
    )

    if not match:

        return {
            "matched": False,
            "reason": "No supported question structure"
        }

    statement = match.group(1).strip()
    candidate = match.group(2).strip()

    if candidate not in APPROVED_QUESTIONS:

        return {
            "matched": False,
            "reason": "Question intent not approved"
        }

    # Validate the entire compensation statement.
    # Extra conditions must not be silently ignored.
    if not re.fullmatch(PAY_STATEMENT, statement):

        return {
            "matched": False,
            "reason": "Unsupported compensation statement"
        }

    return {
        "matched": True,
        "intent": "compensation_compatibility",
        "compensation_statement": statement,
        "matched_question": candidate,
        "reason": "Approved compensation screening intent"
    }


def resolve_compensation_question(question, profile):

    intent = detect_compensation_intent(question)

    if not intent["matched"]:

        return manual_review(
            question,
            intent["reason"]
        )

    try:

        evaluation = evaluate_compensation(
            intent["compensation_statement"],
            profile
        )

    except Exception as error:

        return manual_review(
            question,
            f"Compensation evaluation failed: "
            f"{type(error).__name__}"
        )

    if evaluation["requires_manual_review"]:

        return manual_review(
            question,
            evaluation["reason"]
        )

    return {
        "question": question,
        "intent": "compensation_compatibility",
        "answer": evaluation["answer"],
        "source": "compensation_preferences",
        "reason": evaluation["reason"],
        "annual_minimum": evaluation["annual_minimum"],
        "annual_maximum": evaluation["annual_maximum"],
        "decision": evaluation["decision"],
        "requires_manual_review": False
    }
