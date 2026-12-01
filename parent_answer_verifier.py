from conditional_intent import normalize_text


def create_result(status, actual=None, expected=None, reason=None):

    return {
        "status": status,
        "actual_parent_answer": actual,
        "expected_parent_answer": expected,
        "condition_satisfied": status == "MATCH",
        "eligible_for_evaluation": status == "MATCH",
        "requires_manual_review": status == "MANUAL_REVIEW",
        "automatic_fill_allowed": False,
        "reason": reason
    }


def read_parent_selection(page, parent):

    if not isinstance(parent, dict):
        raise ValueError("Invalid parent metadata")

    form_index = parent.get("form_index")

    if type(form_index) is not int or form_index < 0:
        raise ValueError("Invalid parent form identity")

    return page.evaluate("""
        parent => {

            const clean = value =>
                String(value || "")
                    .replace(/\\s+/g, " ")
                    .trim();

            const form = document.forms[parent.form_index];

            if (!form) {
                return {
                    valid: false,
                    reason: "Parent form not found"
                };
            }

            const available = el => {
                const style = getComputedStyle(el);

                return (
                    el.isConnected &&
                    !el.matches(":disabled") &&
                    el.getAttribute("aria-disabled") !== "true" &&
                    el.getAttribute("aria-readonly") !== "true" &&
                    !el.closest('[inert], [aria-disabled="true"]') &&
                    !el.readOnly &&
                    style.visibility === "visible" &&
                    style.display !== "none" &&
                    el.getClientRects().length > 0
                );
            };

            const label = el => clean(
                Array.from(el.labels || [])
                    .map(node => node.innerText)
                    .join(" ")
            );

            const referencedLabel = el => clean(
                (el.getAttribute("aria-labelledby") || "")
                    .split(/\\s+/)
                    .filter(Boolean)
                    .map(id => document.getElementById(id))
                    .filter(Boolean)
                    .map(node => node.innerText)
                    .join(" ")
            );

            const question = el => {

                if (el.type === "radio") {

                    const fieldset = el.closest("fieldset");
                    const legend = fieldset
                        ? fieldset.querySelector("legend")
                        : null;

                    if (legend) {
                        return clean(legend.innerText);
                    }

                    const group = el.closest('[role="radiogroup"]');

                    if (group) {
                        return referencedLabel(group) ||
                            clean(group.getAttribute("aria-label"));
                    }
                }

                return referencedLabel(el) ||
                    label(el) ||
                    clean(el.getAttribute("aria-label"));
            };

            // Native radio groups

            if (
                parent.type === "radio" &&
                parent.is_radio_group === true
            ) {

                if (!parent.name) {
                    return {
                        valid: false,
                        reason: "Missing radio group name"
                    };
                }

                const members = Array.from(form.elements)
                    .filter(el =>
                        el.type === "radio" &&
                        el.name === parent.name
                    );

                if (
                    members.length < 2 ||
                    members.some(el => !available(el))
                ) {
                    return {
                        valid: false,
                        reason: "Radio group unavailable or incomplete"
                    };
                }

                const selected = members.filter(
                    el => el.checked
                );

                if (selected.length > 1) {
                    return {
                        valid: false,
                        reason: "Multiple selected radio options"
                    };
                }

                return {
                    valid: true,
                    questions: members.map(question),
                    options: members.map(label),
                    selected: selected.length === 1
                        ? label(selected[0])
                        : null
                };
            }

            // Native single-selection dropdowns

            if (
                parent.tag === "select" &&
                parent.type === "select-one"
            ) {

                const matches = Array.from(form.elements)
                    .filter(el =>
                        el.tagName === "SELECT" &&
                        (
                            parent.id
                                ? el.id === parent.id
                                : parent.name &&
                                  el.name === parent.name
                        )
                    );

                if (matches.length !== 1) {
                    return {
                        valid: false,
                        reason: "Dropdown identity is ambiguous"
                    };
                }

                const el = matches[0];

                if (!available(el) || el.multiple) {
                    return {
                        valid: false,
                        reason: "Dropdown unavailable or unsupported"
                    };
                }

                const options = Array.from(el.options)
                    .filter(option =>
                        !option.matches(":disabled") &&
                        option.value !== ""
                    );

                const selected = Array.from(el.selectedOptions);

                if (selected.length > 1) {
                    return {
                        valid: false,
                        reason: "Multiple dropdown selections"
                    };
                }

                if (
                    selected.length === 1 &&
                    selected[0].value !== "" &&
                    selected[0].matches(":disabled")
                ) {
                    return {
                        valid: false,
                        reason: "Selected option is disabled"
                    };
                }

                return {
                    valid: true,
                    questions: [question(el)],
                    options: options.map(option =>
                        clean(option.text)
                    ),
                    selected: selected.length === 1 &&
                              selected[0].value !== ""
                        ? clean(selected[0].text)
                        : null
                };
            }

            return {
                valid: false,
                reason: "Unsupported parent control"
            };
        }
    """, parent)


def verify_parent_answer(
    page,
    parent,
    relationship,
    session_guard
):

    expected = None

    def review(reason):

        return create_result(
            "MANUAL_REVIEW",
            expected=expected,
            reason=reason
        )

    try:

        if not isinstance(relationship, dict):
            return review("Invalid parent relationship")

        expected = relationship.get(
            "expected_parent_answer"
        )

        if relationship.get("status") != "PARENT_IDENTIFIED":
            return review("Parent relationship not confirmed")

        if not isinstance(parent, dict):
            return review("Invalid parent metadata")

        if relationship.get("parent_key") != parent.get("key"):
            return review("Parent identity mismatch")

        if not parent.get("key"):
            return review("Missing parent identity")

        if expected not in ("Yes", "No", "Other"):
            return review("Unsupported parent condition")

        if session_guard.page is not page:
            return review("Session belongs to another page")

        if not session_guard.verify_scope()["processing_allowed"]:
            return review("Application session invalidated")

        live = read_parent_selection(page, parent)

        if not live.get("valid"):
            return review(
                live.get("reason") or "Parent inspection failed"
            )

        if not session_guard.verify_scope()["processing_allowed"]:
            return review("Session changed during verification")

        expected_question = normalize_text(
            parent.get("question")
        )

        live_questions = live.get("questions", [])

        if not expected_question or not live_questions:
            return review("Missing parent question")

        if any(
            normalize_text(question) != expected_question
            for question in live_questions
        ):
            return review("Parent question changed")

        original_options = []

        for option in parent.get("options", []):

            if isinstance(option, dict):

                if option.get("disabled") or option.get("placeholder"):
                    continue

                option = option.get("label")

            original_options.append(
                normalize_text(option)
            )

        live_options = [
            normalize_text(option)
            for option in live.get("options", [])
        ]

        if (
            not live_options
            or any(not option for option in live_options)
            or len(live_options) != len(set(live_options))
        ):
            return review("Invalid or ambiguous live options")

        if sorted(original_options) != sorted(live_options):
            return review("Parent options changed")

        if normalize_text(expected) not in live_options:
            return review("Required condition option unavailable")

        actual = live.get("selected")

        if actual is None:

            return create_result(
                "UNANSWERED",
                expected=expected,
                reason="Parent question has no selected answer"
            )

        normalized_actual = normalize_text(actual)

        if normalized_actual not in live_options:
            return review("Selected answer could not be verified")

        if normalized_actual == normalize_text(expected):

            return create_result(
                "MATCH",
                actual=actual,
                expected=expected,
                reason="Actual browser answer satisfies condition"
            )

        return create_result(
            "MISMATCH",
            actual=actual,
            expected=expected,
            reason="Actual browser answer does not satisfy condition"
        )

    except Exception as error:

        return review(
            "Parent verification failed: "
            + type(error).__name__
        )
