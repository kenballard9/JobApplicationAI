from copy import deepcopy

from processing_history import (
    ProcessingHistory,
    field_signature
)

from test_conditional_handler import (
    make_field,
    make_state
)


def main():

    passed = 0
    failed = 0

    def check(name, actual, expected):

        nonlocal passed, failed

        success = actual == expected

        if success:
            passed += 1
            status = "PASS"
        else:
            failed += 1
            status = "FAIL"

        print(f"\n{status}: {name}")
        print(f"Expected: {expected}")
        print(f"Actual:   {actual}")

    def action(history, field):

        return history.can_process(field)["action"]

    def rejected(function, *args):

        try:
            function(*args)
        except ValueError:
            return True

        return False

    print("=" * 65)
    print("PROCESSING HISTORY TEST")
    print("=" * 65)

    base = make_field(key="a")

    # INITIAL ELIGIBILITY: 8 checks

    history = ProcessingHistory()

    cases = [
        ("New field", base, "PROCESS"),
        (
            "Hidden field",
            make_field(visible=False),
            "SKIP"
        ),
        (
            "Disabled field",
            make_field(disabled=True),
            "SKIP"
        ),
        (
            "Readonly field",
            make_field(readonly=True),
            "SKIP"
        ),
        (
            "Answered field",
            make_field(answered=True),
            "PRESERVE"
        ),
        (
            "Missing identity",
            make_field(key=""),
            "REVIEW"
        ),
        (
            "Invalid identity",
            make_field(key=None),
            "REVIEW"
        ),
        (
            "Required unanswered field",
            make_field(required=True),
            "PROCESS"
        )
    ]

    for name, field, expected in cases:

        check(
            name,
            action(history, field),
            expected
        )

    # RESERVATION: 6 checks

    history = ProcessingHistory()

    result = history.reserve_attempt(base)

    check(
        "First attempt allowed",
        result["allowed"], True
    )

    check(
        "Attempt counter",
        history.total_attempts, 1
    )

    check(
        "Reserved status",
        history.get_record("a")["status"],
        "IN_PROGRESS"
    )

    check(
        "Duplicate reservation blocked",
        history.reserve_attempt(base)["allowed"],
        False
    )

    check(
        "Duplicate does not increase count",
        history.total_attempts, 1
    )

    check(
        "Second field eligible",
        action(history, make_field(key="b")),
        "PROCESS"
    )

    # SUCCESSFUL FILL: 5 checks

    history.record_outcome("a", "FILLED")

    check(
        "Successful outcome recorded",
        history.get_record("a")["status"],
        "FILLED"
    )

    check(
        "Filled answer preserved",
        action(
            history,
            make_field(key="a", answered=True)
        ),
        "PRESERVE"
    )

    check(
        "Cleared answer requires review",
        action(history, base),
        "REVIEW"
    )

    check(
        "Cleared answer cannot be refilled",
        history.reserve_attempt(base)["allowed"],
        False
    )

    check(
        "Successful fill count",
        history.get_summary()["outcomes"]["FILLED"],
        1
    )

    # COMPLETED OUTCOMES: 18 checks

    for outcome in (
        "FAILED",
        "MANUAL_REVIEW",
        "NO_ANSWER",
        "ANSWER_FOUND",
        "PRESERVED",
        "SKIPPED"
    ):

        history = ProcessingHistory()

        history.reserve_attempt(base)
        history.record_outcome("a", outcome)

        check(
            f"{outcome} recorded",
            history.get_record("a")["status"],
            outcome
        )

        check(
            f"{outcome} prevents retry",
            history.reserve_attempt(base)["allowed"],
            False
        )

        check(
            f"{outcome} counter",
            history.get_summary()["outcomes"][outcome],
            1
        )

    # FIELD DEFINITION CHANGES: 5 checks

    history = ProcessingHistory()

    history.reserve_attempt(base)
    history.record_outcome("a", "FILLED")

    changes = [
        {"question": "Different question"},
        {"options": ["Yes", "No"]},
        {"role": "combobox"},
        {"type": "number"},
        {"option_label": "Different option"}
    ]

    for change in changes:

        field = make_field(
            key="a",
            answered=True,
            **change
        )

        check(
            f"Changed definition: {change}",
            action(history, field),
            "REVIEW"
        )

    # SIGNATURE STABILITY: 4 checks

    for change in [
        {"required": True},
        {"visible": False},
        {"disabled": True},
        {"answered": True}
    ]:

        check(
            f"State-only change: {change}",
            field_signature(
                make_field(key="a", **change)
            ),
            field_signature(base)
        )

    # CONDITIONAL EVENTS: 5 checks

    history = ProcessingHistory()

    history.apply_events([
        {
            "key": "a",
            "action": "REVIEW",
            "reason": "Answer was cleared"
        }
    ])

    check(
        "Review event blocks processing",
        action(history, base),
        "REVIEW"
    )

    check(
        "Review reason retained",
        history.can_process(base)["reason"],
        "Answer was cleared"
    )

    history.apply_events([
        {
            "key": "b",
            "action": "PRESERVE"
        }
    ])

    check(
        "Existing answer remembered",
        action(history, make_field(key="b")),
        "REVIEW"
    )

    history.apply_events([
        {
            "key": "a",
            "action": "REMOVE"
        }
    ])

    check(
        "Removed field history retained",
        action(history, base),
        "REVIEW"
    )

    check(
        "Blocked field count",
        history.get_summary()["blocked_fields"],
        2
    )

    # PROCESSING LIMITS: 6 checks

    history = ProcessingHistory(max_attempts=2)

    history.reserve_attempt(base)
    history.record_outcome("a", "FILLED")

    history.reserve_attempt(make_field(key="b"))
    history.record_outcome("b", "FAILED")

    check(
        "Maximum attempts reached",
        history.total_attempts, 2
    )

    check(
        "New field blocked by limit",
        action(history, make_field(key="c")),
        "LIMIT_REACHED"
    )

    check(
        "Limit flag",
        history.get_summary()["limit_reached"],
        True
    )

    check(
        "Remaining attempts",
        history.get_summary()["remaining_attempts"],
        0
    )

    check(
        "Queue empty at limit",
        history.build_queue(
            make_state(make_field(key="c"))
        ),
        []
    )

    check(
        "Limit does not prevent preserving answers",
        action(
            history,
            make_field(key="d", answered=True)
        ),
        "PRESERVE"
    )

    # QUEUE MANAGEMENT: 6 checks

    history = ProcessingHistory(max_attempts=3)

    history.reserve_attempt(base)
    history.record_outcome("a", "FAILED")

    state = make_state(
        base,
        make_field(key="b"),
        make_field(key="b"),
        make_field(key="c", answered=True),
        make_field(key="d", visible=False),
        make_field(key="e"),
        make_field(key="f")
    )

    original = deepcopy(state)

    queue = history.build_queue(state)

    check(
        "Queue contains eligible unique fields",
        [field["key"] for field in queue],
        ["b", "e"]
    )

    check(
        "Queue respects remaining budget",
        len(queue), 2
    )

    check(
        "Queue creation does not reserve attempts",
        history.total_attempts, 1
    )

    check(
        "Original form state unchanged",
        state, original
    )

    check(
        "Prefilled field remembered",
        action(history, make_field(key="c")),
        "REVIEW"
    )

    queue[0]["question"] = "Modified copy"

    check(
        "Queue contains independent copies",
        state, original
    )

    # INVALID SETTINGS: 5 checks

    for value in (0, -1, True, 1.5, "10"):

        check(
            f"Invalid limit rejected: {value}",
            rejected(ProcessingHistory, value),
            True
        )

    # INVALID OUTCOMES: 3 checks

    history = ProcessingHistory()

    check(
        "Unreserved outcome rejected",
        rejected(
            history.record_outcome,
            "a",
            "FILLED"
        ),
        True
    )

    history.reserve_attempt(base)

    check(
        "Invalid outcome rejected",
        rejected(
            history.record_outcome,
            "a",
            "UNKNOWN"
        ),
        True
    )

    history.record_outcome("a", "FILLED")

    check(
        "Completed outcome cannot be replaced",
        rejected(
            history.record_outcome,
            "a",
            "FAILED"
        ),
        True
    )

    # SESSION ISOLATION: 4 checks

    new_history = ProcessingHistory()

    check(
        "New session starts empty",
        new_history.total_attempts, 0
    )

    check(
        "Same field allowed in new session",
        action(new_history, base),
        "PROCESS"
    )

    check(
        "Previous session remains unchanged",
        history.total_attempts, 1
    )

    record = history.get_record("a")
    record["status"] = "FAILED"

    check(
        "Returned record cannot modify history",
        history.get_record("a")["status"],
        "FILLED"
    )

    print("\n" + "=" * 65)
    print("PROCESSING HISTORY TEST SUMMARY")
    print("=" * 65)

    print(f"Tests performed: {passed + failed}")
    print(f"Tests passed:    {passed}")
    print(f"Tests failed:    {failed}")

    print("=" * 65)

    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
