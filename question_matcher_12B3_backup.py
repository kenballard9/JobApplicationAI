import re

from knowledge_handler import (
    load_knowledge,
    normalize_text,
    has_skill,
    get_years_of_experience
)


SKILL_PATTERNS = {
    "Power BI": ["power bi", "powerbi"],
    "Power Apps": ["power apps", "powerapps"],
    "Power Automate": ["power automate", "powerautomate"],
    "SQL": ["sql", "sql server", "t sql", "tsql"],
    "C#": ["c#", "c sharp"],
    "Python": ["python"],
    "Salesforce": ["salesforce"],
    "Technical Support": [
        "technical support",
        "help desk",
        "helpdesk",
        "it support"
    ],
    "Business Intelligence": [
        "business intelligence",
        "bi"
    ],
    "DAX": ["dax"]
}


def detect_skills(question):
    normalized = normalize_text(question)
    matches = []

    for skill, aliases in SKILL_PATTERNS.items():
        for alias in aliases:
            pattern = (
                r"(?<!\w)"
                + re.escape(alias)
                + r"(?!\w)"
            )

            if re.search(pattern, normalized):
                matches.append(skill)
                break

    # Power BI should not also count as
    # a separate Business Intelligence match.
    if "Power BI" in matches:
        if "business intelligence" not in normalized:
            matches = [
                skill for skill in matches
                if skill != "Business Intelligence"
            ]

    return matches


# ==========================================
# QUESTION CLASSIFICATION
# ==========================================

QUESTION_PATTERNS = {

    "minimum_experience": [
        r"\bat least\b.*\byears?\b",
        r"\bminimum\b.*\byears?\b",
        r"\b\d+\s+or more years?\b",
        r"\b\d+\s*\+\s*years?\b",
        r"\bmore than\b.*\byears?\b"
    ],

    "years_of_experience": [
        r"\bhow many years\b",
        r"\bnumber of years\b",
        r"\byears? of experience\b",
        r"\byears? of .* experience\b",
        r"\btotal years\b"
    ],

    "certification": [
        r"\bcertifications?\b",
        r"\bcertified\b",
        r"\bprofessional credentials\b"
    ],

    "education": [
        r"\bhighest.*education\b",
        r"\bhighest.*degree\b",
        r"\bfield of study\b",
        r"\beducational background\b",
        r"\bbachelor\b",
        r"\bmaster\b",
        r"\buniversity\b",
        r"\bcollege\b"
    ],

    "skill_experience": [
        r"^do you have .*experience\b",
        r"^have you worked with\b",
        r"^have you used\b",
        r"^are you familiar with\b",
        r"^do you know\b",
        r"^are you proficient in\b",
        r"^have you ever used\b"
    ]
}


MANUAL_REVIEW_PATTERNS = [
    r"\bconsent\b",
    r"\battest\b",
    r"\bcertify\b",
    r"\backnowledge\b",
    r"\bagree\b",
    r"\bterms and conditions\b",
    r"\bprivacy policy\b",
    r"\bsignature\b",
    r"\bdisability\b",
    r"\bethnicity\b",
    r"\brace\b",
    r"\bgender\b",
    r"\bveteran\b",
    r"\bcriminal history\b",
    r"\bsecurity clearance\b",
    r"\bnot\b",
    r"\bnever\b",
    r"\bunless\b",
    r"\bexcept\b"
]


def classify_question(question):

    normalized = normalize_text(question)

    if not normalized:
        return "manual_review"

    # Check questions that require manual review.

    for pattern in MANUAL_REVIEW_PATTERNS:

        if re.search(pattern, normalized):
            return "manual_review"

    # Preserve plus signs for minimum experience
    # questions such as "3+ years".

    raw_question = str(question or "").lower()

    if re.search(r"\b\d+\s*\+\s*years?\b", raw_question):
        return "minimum_experience"

    # Identify the question category.

    for category, patterns in QUESTION_PATTERNS.items():

        for pattern in patterns:

            if re.search(pattern, normalized):
                return category

    return "manual_review"


# ==========================================
# QUESTION ANALYSIS
# ==========================================

def analyze_question(question):

    skills = detect_skills(question)

    category = classify_question(question)

    return {
        "question": question,
        "normalized_question": normalize_text(question),
        "category": category,
        "skills": skills,
        "skill_count": len(skills),
        "requires_manual_review": (
            category == "manual_review"
            or len(skills) > 1
        )
    }


# ==========================================
# EXPERIENCE QUESTION PATTERNS
# ==========================================

EXPERIENCE_QUESTION_PATTERNS = [

    r"do you have experience (?:with|in|using) (.+)",
    r"do you have (.+) experience",
    r"have you worked with (.+)",
    r"have you used (.+)",
    r"have you ever used (.+)"

]


YEARS_QUESTION_PATTERNS = [

    r"how many years of (.+) experience do you have",
    r"how many years of (.+) experience",
    r"how many years of experience do you have (?:with|in|using) (.+)",
    r"years of experience (?:with|in|using) (.+)",
    r"years of (.+) experience",
    r"number of years of (.+) experience"

]


# ==========================================
# RESOLVE EXACT SKILL
# ==========================================

def resolve_exact_skill(value):

    normalized = normalize_text(value)

    for skill, aliases in SKILL_PATTERNS.items():

        if normalized in aliases:

            return skill

    return None


# ==========================================
# CREATE ANSWER RESULT
# ==========================================

def create_answer_result(
    question,
    category,
    skill=None,
    answer=None,
    reason=None
):

    return {
        "question": question,
        "category": category,
        "skill": skill,
        "answer": answer,
        "source": (
            "applicant_knowledge"
            if answer is not None
            else None
        ),
        "status": (
            "ANSWER FOUND"
            if answer is not None
            else "MANUAL REVIEW"
        ),
        "reason": reason
    }


# ==========================================
# RETRIEVE SKILL EXPERIENCE
# ==========================================

def retrieve_skill_experience(skill, knowledge):

    if skill == "Business Intelligence":

        years = get_years_of_experience(
            skill,
            knowledge
        )

        if years is None:
            return None

        return years > 0

    if skill == "DAX":

        power_bi = knowledge.get(
            "technical_skills", {}
        ).get("Power BI", {})

        skills = [
            normalize_text(item)
            for item in power_bi.get("skills", [])
        ]

        if "dax" in skills:
            return True

        return None

    return has_skill(skill, knowledge)


# ==========================================
# MATCH EXACT QUESTION PATTERNS
# ==========================================

def extract_requested_skill(question, patterns):

    normalized = normalize_text(question)

    for pattern in patterns:

        match = re.fullmatch(
            pattern,
            normalized
        )

        if match:

            return resolve_exact_skill(
                match.group(1)
            )

    return None


# ==========================================
# EXTRACT MINIMUM EXPERIENCE REQUIREMENT
# ==========================================

def extract_minimum_requirement(question):

    raw = str(question or "").lower().strip()

    raw = raw.rstrip("?* ")

    patterns = [

        (
            r"do you have at least (\d+) years? of (.+) experience",
            ">="
        ),

        (
            r"do you have a minimum of (\d+) years? of (.+) experience",
            ">="
        ),

        (
            r"do you have (\d+)\s*\+ years? of (.+) experience",
            ">="
        ),

        (
            r"do you have more than (\d+) years? of (.+) experience",
            ">"
        ),

        (
            r"do you have (\d+) or more years? of (.+) experience",
            ">="
        ),

        (
            r"do you have at least (\d+) years? of experience with (.+)",
            ">="
        )

    ]

    for pattern, operator in patterns:

        match = re.fullmatch(pattern, raw)

        if match:

            skill = resolve_exact_skill(
                match.group(2)
            )

            if skill is None:
                return None

            return {
                "required_years": int(match.group(1)),
                "operator": operator,
                "skill": skill
            }

    return None


# ==========================================
# ANSWER EXPERIENCE QUESTIONS
# ==========================================

def answer_experience_question(
    question,
    knowledge=None
):

    if knowledge is None:

        knowledge = load_knowledge()

    analysis = analyze_question(question)

    category = analysis["category"]

    if analysis["requires_manual_review"]:

        return create_answer_result(
            question,
            category,
            reason="Ambiguous or unsupported question"
        )

    # --------------------------------------
    # GENERAL EXPERIENCE
    # --------------------------------------

    if category == "skill_experience":

        skill = extract_requested_skill(
            question,
            EXPERIENCE_QUESTION_PATTERNS
        )

        if skill is None:

            return create_answer_result(
                question,
                category,
                reason="Exact skill not confirmed"
            )

        experience = retrieve_skill_experience(
            skill,
            knowledge
        )

        answer = None

        if experience is True:
            answer = "Yes"

        elif experience is False:
            answer = "No"

        return create_answer_result(
            question,
            category,
            skill=skill,
            answer=answer,
            reason=(
                "Stored skill experience"
                if answer is not None
                else "Experience not confirmed"
            )
        )

    # --------------------------------------
    # YEARS OF EXPERIENCE
    # --------------------------------------

    if category == "years_of_experience":

        skill = extract_requested_skill(
            question,
            YEARS_QUESTION_PATTERNS
        )

        if skill is None:

            return create_answer_result(
                question,
                category,
                reason="Exact skill not confirmed"
            )

        years = get_years_of_experience(
            skill,
            knowledge
        )

        return create_answer_result(
            question,
            category,
            skill=skill,
            answer=years,
            reason=(
                "Stored experience duration"
                if years is not None
                else "Experience duration not confirmed"
            )
        )

    # --------------------------------------
    # MINIMUM EXPERIENCE
    # --------------------------------------

    if category == "minimum_experience":

        requirement = extract_minimum_requirement(
            question
        )

        if requirement is None:

            return create_answer_result(
                question,
                category,
                reason="Unsupported minimum requirement"
            )

        skill = requirement["skill"]

        actual_years = get_years_of_experience(
            skill,
            knowledge
        )

        if actual_years is None:

            return create_answer_result(
                question,
                category,
                skill=skill,
                reason="Experience duration not confirmed"
            )

        required_years = requirement["required_years"]

        operator = requirement["operator"]

        if operator == ">":

            qualified = actual_years > required_years

        else:

            qualified = actual_years >= required_years

        return create_answer_result(
            question,
            category,
            skill=skill,
            answer="Yes" if qualified else "No",
            reason=(
                f"Stored years: {actual_years}; "
                f"Requirement: {operator} {required_years}"
            )
        )

    # --------------------------------------
    # UNSUPPORTED QUESTION CATEGORY
    # --------------------------------------

    return create_answer_result(
        question,
        category,
        reason="Question category not yet supported"
    )
