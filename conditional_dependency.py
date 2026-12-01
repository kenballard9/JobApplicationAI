from conditional_intent import detect_conditional_intent

from parent_question_handler import (
    identify_parent_question
)

from parent_answer_verifier import (
    verify_parent_answer
)


def create_result(
    child_key,
    action,
    reason,
    relationship=None,
    verification=None,
    followup=None
):

    return {
        "child_key": child_key,
        "action": action,
        "reason": reason,
        "relationship": relationship,
        "verification": verification,
        "followup_question": followup,
        "eligible_for_evaluation": action == "EVALUATE",
        "requires_manual_review": action == "REVIEW",
        "automatic_fill_allowed": False
    }


def evaluate_dependency(
    page,
    child_key,
    fields,
    session_guard,
    explicit_parent_key=None
):

    def result(action, reason, **kwargs):

        return create_result(
            child_key,
            action,
            reason,
            **kwargs
        )

    try:

        # Verify the application session.

        if session_guard.page is not page:
            return result(
                "REVIEW",
                "Session belongs to another page"
            )

        if not session_guard.verify_scope()[
            "processing_allowed"
        ]:
            return result(
                "REVIEW",
                "Application session invalidated"
            )

        # Validate the field collection.

        if not isinstance(fields, list):
            return result(
                "REVIEW",
                "Invalid field collection"
            )

        if any(
            not isinstance(field, dict)
            for field in fields
        ):
            return result(
                "REVIEW",
                "Invalid field metadata"
            )

        keys = [
            field.get("key")
            for field in fields
        ]

        if any(
            not isinstance(key, str)
            or not key.strip()
            for key in keys
        ):
            return result(
                "REVIEW",
                "Missing field identity"
            )

        if len(keys) != len(set(keys)):
            return result(
                "REVIEW",
                "Duplicate field identities"
            )

        indexed = {
            field["key"]: field
            for field in fields
        }

        child = indexed.get(child_key)

        if child is None:
            return result(
                "REVIEW",
                "Child field not found"
            )

        # Preserve existing answers.

        if child.get("answered"):
            return result(
                "PRESERVE",
                "Child already contains an answer"
            )

        if child.get("requires_manual_review"):
            return result(
                "REVIEW",
                "Child marked for manual review"
            )

        if not child.get("actionable"):
            return result(
                "SKIP",
                "Child field is unavailable"
            )

        # Identify conditional language.

        intent = detect_conditional_intent(
            child.get("question")
        )

        classification = intent["classification"]

        if classification == "STANDALONE":
            return result(
                "STANDALONE",
                "No recognized conditional dependency"
            )

        if classification != "CONDITIONAL":
            return result(
                "REVIEW",
                intent["reason"]
            )

        # Identify the parent relationship.

        relationship = identify_parent_question(
            child_key,
            fields,
            explicit_parent_key=explicit_parent_key
        )

        if relationship["status"] != "PARENT_IDENTIFIED":
            return result(
                "REVIEW",
                relationship["reason"],
                relationship=relationship
            )

        parent = indexed.get(
            relationship["parent_key"]
        )

        if parent is None:
            return result(
                "REVIEW",
                "Identified parent no longer exists",
                relationship=relationship
            )

        # Read the actual browser selection.

        verification = verify_parent_answer(
            page,
            parent,
            relationship,
            session_guard
        )

        status = verification["status"]

        details = {
            "relationship": relationship,
            "verification": verification
        }

        # Recheck session identity.

        if not session_guard.verify_scope()[
            "processing_allowed"
        ]:
            return result(
                "REVIEW",
                "Session changed during evaluation",
                **details
            )

        if status == "UNANSWERED":
            return result(
                "DEFER",
                "Parent has not been answered",
                **details
            )

        if status == "MISMATCH":
            return result(
                "SKIP",
                "Parent answer does not satisfy condition",
                **details
            )

        if status != "MATCH":
            return result(
                "REVIEW",
                verification["reason"],
                **details
            )

        if verification.get(
            "condition_satisfied"
        ) is not True:
            return result(
                "REVIEW",
                "Condition satisfaction not verified",
                **details
            )

        # The condition is satisfied.
        # The answer engine must still independently
        # determine whether the follow-up is answerable.

        return result(
            "EVALUATE",
            "Parent answer satisfies condition",
            followup=intent["followup_question"],
            **details
        )

    except Exception as error:

        return result(
            "REVIEW",
            "Dependency evaluation failed: "
            + type(error).__name__
        )
