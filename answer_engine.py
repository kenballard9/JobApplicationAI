from knowledge_handler import load_knowledge

from question_matcher import (
    classify_question,
    answer_experience_question,
    answer_qualification_question
)

from ambiguity_handler import analyze_ambiguity


def manual_review_result(
    question,
    category,
    reasons
):

    return {
        "question": question,
        "category": category,
        "answer": None,
        "source": None,
        "status": "MANUAL REVIEW",
        "requires_manual_review": True,
        "reason": "; ".join(reasons)
    }


def generate_answer(question, knowledge=None):

    if knowledge is None:

        knowledge = load_knowledge()

    # Check ambiguity before generating answers.

    ambiguity = analyze_ambiguity(question)

    category = ambiguity["category"]

    if ambiguity["requires_manual_review"]:

        return manual_review_result(
            question,
            category,
            ambiguity["reasons"]
        )

    # Experience questions

    if category in [

        "skill_experience",

        "years_of_experience",

        "minimum_experience"

    ]:

        result = answer_experience_question(
            question,
            knowledge
        )

    # Qualification questions

    elif category in [

        "education",

        "certification"

    ]:

        result = answer_qualification_question(
            question,
            knowledge
        )

    # Unsupported questions

    else:

        return manual_review_result(
            question,
            category,
            ["Unsupported question category"]
        )

    # Final answer validation

    answer = result.get("answer")

    if answer is None:

        result["requires_manual_review"] = True

        result["status"] = "MANUAL REVIEW"

    else:

        result["requires_manual_review"] = False

        result["status"] = "ANSWER FOUND"

    return result
