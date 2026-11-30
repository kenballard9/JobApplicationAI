import re
import unicodedata

from job_context import get_discovery_source


APPROVED_QUESTIONS = {

    # Position discovery.
    "how did you hear about this position",
    "how did you hear about this job",
    "how did you hear about this opportunity",
    "how did you hear about this role",
    "how did you hear about this opening",

    # Job discovery.
    "where did you find this job",
    "where did you find this position",
    "where did you find this job posting",
    "where did you find this opportunity",
    "where did you see this job posting",
    "where did you discover this job",

    # Learning about an opportunity.
    "how did you learn about this position",
    "how did you learn about this opportunity",
    "how did you learn about this job",
    "how did you learn about this role",
    "how did you find this position",
    "how did you find this job",
    "how did you find this opportunity",

    # Application source.
    "what is your application source",
    "please specify your application source",
    "please select your application source",
    "application source",
    "job discovery source",
    "job posting source",
    "source of application",
    "how did you find this job posting"
}


JOB_BOARD_QUESTIONS = {
    "which job board did you use",
    "which job board did you find this job on",
    "which job board did you find this position on",
    "which job board referred you to this opportunity",
    "which job board did you use to find this position",
    "what job board did you use",
    "which job board"
}


KNOWN_JOB_BOARDS = {
    "linkedin",
    "indeed",
    "glassdoor",
    "ziprecruiter",
    "dice",
    "flexjobs",
    "wellfound",
    "remote.co",
    "we work remotely",
    "built in",
    "monster",
    "careerbuilder",
    "simplyhired"
}


APPROVED_PREFIXES = {
    "please tell us",
    "please indicate",
    "please specify",
    "please select"
}


def normalize_question(question):

    text = unicodedata.normalize(
        "NFKC",
        str(question or "")
    )

    text = text.casefold().strip()

    # Remove required-field markers.
    text = re.sub(
        r"\s*\*+\s*$",
        "",
        text
    )

    # Remove trailing question punctuation.
    text = text.rstrip("?!:.").strip()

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


def detect_source_intent(question):

    normalized = normalize_question(question)

    if not normalized:

        return {
            "matched": False,
            "reason": "Empty question"
        }

    candidates = [normalized]

    # Remove only explicitly approved prefixes.
    for prefix in APPROVED_PREFIXES:

        marker = prefix + " "

        if normalized.startswith(marker):

            candidates.append(
                normalized[len(marker):].strip()
            )

    for candidate in candidates:

        if candidate in APPROVED_QUESTIONS:

            return {
                "matched": True,
                "intent": "job_discovery_source",
                "matched_question": candidate,
                "reason": "Approved discovery question"
            }

        if candidate in JOB_BOARD_QUESTIONS:

            return {
                "matched": True,
                "intent": "job_board_source",
                "matched_question": candidate,
                "reason": "Approved job board question"
            }

    return {
        "matched": False,
        "reason": "Unsupported source question"
    }


def resolve_source_question(question, context):

    intent = detect_source_intent(question)

    if not intent["matched"]:

        return manual_review(
            question,
            intent["reason"]
        )

    if not isinstance(context, dict):

        return manual_review(
            question,
            "Job context missing"
        )

    discovery_source = get_discovery_source(
        context
    )

    if (
        not isinstance(discovery_source, str)
        or not discovery_source.strip()
    ):

        return manual_review(
            question,
            "Discovery source unknown"
        )

    discovery_source = discovery_source.strip()

    source_method = context.get(
        "discovery_source_method"
    )

    if source_method not in (
        "explicit",
        "discovery_url"
    ):

        return manual_review(
            question,
            "Discovery source method not confirmed"
        )

    # A referral or company website is not
    # necessarily a job board.
    if intent["intent"] == "job_board_source":

        if (
            discovery_source.casefold()
            not in KNOWN_JOB_BOARDS
        ):

            return manual_review(
                question,
                "Discovery source is not a recognized job board"
            )

    # Generic unknown values must not be filled.
    if discovery_source.casefold() in {
        "unknown",
        "none",
        "n/a",
        "other",
        "unspecified"
    }:

        return manual_review(
            question,
            "Discovery source is not specific"
        )

    return {
        "question": question,
        "intent": intent["intent"],
        "answer": discovery_source,
        "source": "job_context",
        "discovery_source_method": source_method,
        "reason": intent["reason"],
        "requires_manual_review": False
    }
