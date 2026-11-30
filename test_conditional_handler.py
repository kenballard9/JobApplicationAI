from copy import deepcopy

from conditional_handler import (
    analyze_conditional_changes
)


def make_field(**overrides):

    field = {
        "key": "field_1",
        "id": "field_1",
        "name": "field_1",
        "tag": "input",
        "type": "text",
        "role": "",
        "question": "Additional experience",
        "option_label": "",
        "form_index": 0,
        "visible": True,
        "disabled": False,
        "readonly": False,
        "required": False,
        "answered": False,
        "options": []
    }

    field.update(overrides)

    field["actionable"] = (
        field["visible"]
        and not field["disabled"]
        and not field["readonly"]
    )

    return field


def make_state(*fields):

    return {
        "fields": list(fields)
    }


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

    def check_transition(
        name,
        previous,
        current,
        expected_action
    ):

        result = analyze_conditional_changes(
            make_state(previous),
            make_state(current)
        )

        actions = [
            event["action"]
            for event in result["events"]
        ]

        check(
            name,
            actions,
            [expected_action]
        )

    print("=" * 65)
    print("CONDITIONAL HANDLER TEST")
    print("=" * 65)

    base = make_field()

    # New fields.

    new_cases = [
        (
            "New actionable field",
            make_field(),
            "EVALUATE"
        ),
        (
            "New hidden field",
            make_field(visible=False),
            "SKIP"
        ),
        (
            "New disabled field",
            make_field(disabled=True),
            "SKIP"
        ),
        (
            "New readonly field",
            make_field(readonly=True),
            "SKIP"
        ),
        (
            "New answered field",
            make_field(answered=True),
            "PRESERVE"
        ),
        (
            "New required field",
            make_field(required=True),
            "EVALUATE"
        ),
        (
            "New hidden answered field",
            make_field(
                visible=False,
                answered=True
            ),
            "SKIP"
        )
    ]

    for name, field, expected in new_cases:

        result = analyze_conditional_changes(
            make_state(),
            make_state(field)
        )

        check(
            name,
            result["events"][0]["action"],
            expected
        )

    # Field transitions.

    transition_cases = [
        (
            "Hidden field revealed",
            make_field(visible=False),
            base,
            "EVALUATE"
        ),
        (
            "Disabled field enabled",
            make_field(disabled=True),
            base,
            "EVALUATE"
        ),
        (
            "Readonly field editable",
            make_field(readonly=True),
            base,
            "EVALUATE"
        ),
        (
            "Visible field hidden",
            base,
            make_field(visible=False),
            "SKIP"
        ),
        (
            "Enabled field disabled",
            base,
            make_field(disabled=True),
            "SKIP"
        ),
        (
            "Editable field readonly",
            base,
            make_field(readonly=True),
            "SKIP"
        ),
        (
            "Unanswered field becomes required",
            base,
            make_field(required=True),
            "EVALUATE"
        ),
        (
            "Required field becomes optional",
            make_field(required=True),
            base,
            "NO_ACTION"
        ),
        (
            "Question label changed",
            base,
            make_field(question="New question"),
            "REEVALUATE"
        ),
        (
            "Dropdown options changed",
            base,
            make_field(options=["Yes", "No"]),
            "REEVALUATE"
        ),
        (
            "Control role changed",
            base,
            make_field(role="combobox"),
            "REEVALUATE"
        ),
        (
            "Field answered",
            base,
            make_field(answered=True),
            "PRESERVE"
        ),
        (
            "Existing answer cleared",
            make_field(answered=True),
            base,
            "REVIEW"
        ),
        (
            "Answered question wording changed",
            make_field(answered=True),
            make_field(
                answered=True,
                question="Different question"
            ),
            "REVIEW"
        ),
        (
            "Answered field options changed",
            make_field(answered=True),
            make_field(
                answered=True,
                options=["Yes", "No"]
            ),
            "REVIEW"
        ),
        (
            "Answered field becomes required",
            make_field(answered=True),
            make_field(
                answered=True,
                required=True
            ),
            "PRESERVE"
        ),
        (
            "Answered hidden field revealed",
            make_field(
                visible=False,
                answered=True
            ),
            make_field(answered=True),
            "PRESERVE"
        ),
        (
            "Field remains unavailable",
            make_field(
                visible=False,
                disabled=True
            ),
            make_field(
                visible=True,
                disabled=True
            ),
            "SKIP"
        ),
        (
            "Hidden question changes",
            make_field(visible=False),
            make_field(
                visible=False,
                question="New wording"
            ),
            "SKIP"
        ),
        (
            "Hidden required field",
            make_field(visible=False),
            make_field(
                visible=False,
                required=True
            ),
            "SKIP"
        )
    ]

    for case in transition_cases:

        check_transition(*case)

    # Removed fields.

    removed = analyze_conditional_changes(
        make_state(base),
        make_state()
    )

    check(
        "Removed field action",
        removed["events"][0]["action"],
        "REMOVE"
    )

    check(
        "Removed field count",
        removed["removed_count"],
        1
    )

    check(
        "Removed field excluded from queue",
        removed["evaluation_count"],
        0
    )

    # Unchanged states.

    unchanged = analyze_conditional_changes(
        make_state(base),
        make_state(deepcopy(base))
    )

    check(
        "Unchanged form detected",
        unchanged["has_changed"],
        False
    )

    check(
        "Unchanged form has no events",
        unchanged["event_count"],
        0
    )

    check(
        "Unchanged form has no pending work",
        unchanged["evaluation_count"],
        0
    )

    # Multiple simultaneous changes.

    previous = make_state(
        make_field(key="a", visible=False),
        make_field(key="b"),
        make_field(key="c", answered=True),
        make_field(key="d"),
        make_field(key="e")
    )

    current = make_state(
        make_field(key="a"),
        make_field(key="b", answered=True),
        make_field(
            key="c",
            answered=True,
            question="Updated question"
        ),
        make_field(key="d", disabled=True),
        make_field(key="f")
    )

    original_previous = deepcopy(previous)
    original_current = deepcopy(current)

    result = analyze_conditional_changes(
        previous,
        current
    )

    check(
        "Multiple changes detected",
        result["has_changed"],
        True
    )

    check(
        "Total simultaneous events",
        result["event_count"],
        6
    )

    check(
        "Evaluation queue count",
        result["evaluation_count"],
        2
    )

    check(
        "Manual review count",
        result["manual_review_count"],
        1
    )

    check(
        "Preserved answer count",
        result["preserved_count"],
        1
    )

    check(
        "Skipped field count",
        result["skipped_count"],
        1
    )

    check(
        "Removed field count",
        result["removed_count"],
        1
    )

    check(
        "Correct evaluation queue identities",
        sorted(
            event["key"]
            for event in result["evaluation_queue"]
        ),
        ["a", "f"]
    )

    check(
        "Correct manual review identity",
        [
            event["key"]
            for event in result["manual_review"]
        ],
        ["c"]
    )

    check(
        "Previous state not modified",
        previous,
        original_previous
    )

    check(
        "Current state not modified",
        current,
        original_current
    )

    print("\n" + "=" * 65)
    print("CONDITIONAL HANDLER TEST SUMMARY")
    print("=" * 65)

    print(f"Tests performed: {passed + failed}")
    print(f"Tests passed:    {passed}")
    print(f"Tests failed:    {failed}")

    print("=" * 65)

    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
