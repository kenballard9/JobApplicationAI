from live_control_verifier import verify_live_control

from screening_handler import (
    resolve_option_match,
    identify_screening_question
)


def fill_native_control(
    page,
    field,
    answer,
    answer_source,
    session_guard
):

    def result(filled, reason):
        return {
            "filled": filled,
            "reason": reason
        }

    try:
        if type(answer) not in (str, int, float):
            return result(False, "Invalid answer type")

        value = str(answer).strip()

        if not value:
            return result(False, "Empty answer")

        verification = verify_live_control(
            page,
            field,
            session_guard
        )

        if not verification["valid"]:
            return result(
                False,
                verification["reason"]
            )

        control = verification["control"]
        control_type = field["type"]

        if control_type == "select-one":

            options = [
                option["label"]
                for option in field["options"]
                if not option["disabled"]
                and not option["placeholder"]
            ]

            matched, match_type, reason = resolve_option_match(
                field["question"],
                answer,
                answer_source,
                options,
                field=identify_screening_question(
                    field["question"]
                )
            )

            if matched is None:
                return result(False, reason)

            operation = "select"
            value = matched

        elif control_type in (
            "text", "number", "textarea"
        ):
            operation = "fill"

        else:
            return result(False, "Unsupported control type")

        if not session_guard.verify_scope()["processing_allowed"]:
            return result(False, "Session changed")

        outcome = control.evaluate("""
            (el, args) => {
                const style = getComputedStyle(el);

                if (
                    !el.isConnected ||
                    el.matches(":disabled") ||
                    el.readOnly ||
                    el.closest('[inert], [aria-disabled="true"]') ||
                    el.getAttribute("aria-readonly") === "true" ||
                    el.getClientRects().length === 0 ||
                    style.visibility !== "visible" ||
                    style.display === "none" ||
                    el.value !== ""
                ) {
                    return false;
                }

                if (args.operation === "select") {
                    const matches = Array.from(el.options)
                        .filter(option =>
                            !option.matches(":disabled") &&
                            option.value !== "" &&
                            option.text.trim() === args.value
                        );

                    if (matches.length !== 1) {
                        return false;
                    }

                    el.selectedIndex = matches[0].index;

                } else {
                    const prototype = el.tagName === "TEXTAREA"
                        ? HTMLTextAreaElement.prototype
                        : HTMLInputElement.prototype;

                    const setter = Object.getOwnPropertyDescriptor(
                        prototype, "value"
                    ).set;

                    setter.call(el, args.value);

                    if (el.value !== args.value) {
                        setter.call(el, "");
                        return false;
                    }
                }

                el.dispatchEvent(
                    new Event("input", {bubbles: true})
                );

                el.dispatchEvent(
                    new Event("change", {bubbles: true})
                );

                return true;
            }
        """, {
            "operation": operation,
            "value": value
        })

        if not outcome:
            return result(
                False,
                "Control changed or rejected the answer"
            )

        if not session_guard.verify_scope()["processing_allowed"]:
            return result(False, "Session changed after filling")

        actual = control.evaluate("""
            el => el.tagName === "SELECT"
                ? el.selectedOptions[0]?.text.trim()
                : el.value
        """)

        if actual != value:
            return result(False, "Answer verification failed")

        return result(True, "Answer filled and verified")

    except Exception as error:
        return result(
            False,
            f"Autofill failed: {type(error).__name__}"
        )
