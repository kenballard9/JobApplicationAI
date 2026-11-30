import re

from travel_handler import evaluate_travel


NUMBER = r"[0-9]+(?:\.[0-9]+)?"

PERCENTAGE = (
    rf"{NUMBER}\s*(?:%|percent)"
)

PERCENTAGE_RANGE = (
    rf"{NUMBER}\s*(?:%|percent)?\s*"
    rf"(?:-|–|—|to)\s*"
    rf"{PERCENTAGE}"
)

QUANTITY = (
    rf"(?:up to\s+{PERCENTAGE}|"
    rf"{PERCENTAGE_RANGE}|"
    rf"{PERCENTAGE})"
)

TRAVEL_TYPE = (
    r"(?:domestic and international|"
    r"international and domestic|"
    r"overnight domestic|"
    r"domestic overnight|"
    r"overnight international|"
    r"international overnight|"
    r"domestic|international|overnight|"
    r"overseas|global|worldwide)"
)

DESTINATION = (
    r"(?:domestically|internationally|"
    r"overnight|overseas|abroad|"
    r"within the united states|"
    r"outside the united states|"
    r"within the usa|outside the usa|"
    r"within the us|outside the us)"
)

# Examples:
# 10% travel
# 10-15% overnight domestic travel
# Occasional international travel
# Travel required

REQUIREMENT = (
    rf"(?:(?:{QUANTITY}|occasional)\s+)?"
    rf"(?:{TRAVEL_TYPE}\s+)?"
    rf"travel"
    rf"(?:\s+{DESTINATION})?"
    rf"(?:\s+required)?"
)

# Examples:
# travel up to 25%
# travel internationally
# travel 50% of the time
# travel domestically up to 10%

DIRECT_REQUIREMENT = (
    rf"travel"
    rf"(?:\s+{DESTINATION})?"
    rf"(?:\s+(?:{QUANTITY}|occasionally))?"
    rf"(?:\s+of the time)?"
    rf"(?:\s+{DESTINATION})?"
)

DIRECT_PREFIX = (
    r"(?:are you willing to|"
    r"would you be willing to|"
    r"are you comfortable with|"
    r"would you be comfortable with)"
)

CONTEXT_PREFIX = (
    r"(?:this position requires|"
    r"this role requires|"
    r"this job requires|"
    r"the position requires|"
    r"the role requires)"
)

APPROVED_FOLLOWUPS = {
    "are you willing to travel",
    "are you comfortable with this requirement",
    "are you comfortable with this travel requirement",
    "are you willing to meet this travel requirement",
    "are you comfortable with this level of travel",
    "are you willing to meet this requirement"
}


def normalize_text(value):

    text = " ".join(
        str(value or "").lower().strip().split()
    )

    return re.sub(
        r"\s*\*+\s*$",
        "",
        text
    ).strip()


def manual_review(question, reason):

    return {
        "question": question,
        "intent": "manual_review",
        "answer": None,
        "source": None,
        "reason": reason,
        "requires_manual_review": True
    }


def detect_travel_intent(question):

    text = normalize_text(question)

    if not text:

        return {
            "matched": False,
            "reason": "Empty question"
        }

    # Match direct willingness questions.
    direct = re.fullmatch(
        rf"{DIRECT_PREFIX}\s+"
        rf"({DIRECT_REQUIREMENT}|{REQUIREMENT})"
        rf"\??",
        text
    )

    if direct:

        requirement = direct.group(1)

        return {
            "matched": True,
            "intent": "travel_compatibility",
            "travel_requirement": requirement,
            "reason": "Approved direct travel question"
        }

    # Match a complete travel statement followed
    # by an approved compatibility question.
    contextual = re.fullmatch(
        rf"{CONTEXT_PREFIX}\s+"
        rf"({REQUIREMENT}|{DIRECT_REQUIREMENT})"
        rf"[.!]\s+(.+?)\??",
        text
    )

    if contextual:

        requirement = contextual.group(1)
        followup = contextual.group(2).strip()

        if followup in APPROVED_FOLLOWUPS:

            return {
                "matched": True,
                "intent": "travel_compatibility",
                "travel_requirement": requirement,
                "reason": "Approved contextual travel question"
            }

    return {
        "matched": False,
        "reason": "Unsupported travel question structure"
    }


def resolve_travel_question(question, profile):

    intent = detect_travel_intent(question)

    if not intent["matched"]:

        return manual_review(
            question,
            intent["reason"]
        )

    requirement = intent["travel_requirement"]

    # Normalize adverbs for the standalone evaluator.
    requirement = re.sub(
        r"\bdomestically\b",
        "domestic",
        requirement
    )

    requirement = re.sub(
        r"\binternationally\b",
        "international",
        requirement
    )

    try:

        evaluation = evaluate_travel(
            requirement,
            profile
        )

    except Exception as error:

        return manual_review(
            question,
            f"Travel evaluation failed: "
            f"{type(error).__name__}"
        )

    if evaluation["requires_manual_review"]:

        return manual_review(
            question,
            evaluation["reason"]
        )

    return {
        "question": question,
        "intent": "travel_compatibility",
        "answer": evaluation["answer"],
        "source": "travel_preferences",
        "reason": evaluation["reason"],
        "minimum_travel_percentage": evaluation[
            "minimum_travel_percentage"
        ],
        "maximum_travel_percentage": evaluation[
            "maximum_travel_percentage"
        ],
        "travel_types": evaluation["travel_types"],
        "frequency": evaluation["frequency"],
        "decision": evaluation["decision"],
        "requires_manual_review": False
    }
