from copy import deepcopy

from radio_group_handler import group_radio_fields

from processing_history import ProcessingHistory

from form_state import (
    compare_form_states,
    get_required_unanswered_fields
)


passed = 0
failed = 0


def check(description, actual, expected):

    global passed, failed

    if actual == expected:
        passed += 1
        status = "PASS"
    else:
        failed += 1
        status = "FAIL"

    print(f"[{status}] {description}")

    if status == "FAIL":
        print(f"  Expected: {expected}")
        print(f"  Actual:   {actual}")


def radio(label, **overrides):

    field = {
        "key": "radio_" + label,
        "id": "radio_" + label,
        "name": "authorization",
        "tag": "input",
        "type": "radio",
        "role": "",
        "question": "Are you authorized to work?",
        "option_label": label,
        "form_index": 0,
        "visible": True,
        "disabled": False,
        "readonly": False,
        "required": True,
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


def state(*fields):
    return {"fields": list(fields)}


def group(*fields):
    return group_radio_fields(
        state(*fields)
    )["fields"][0]


def main():

    print("=" * 60)
    print("RADIO GROUP PROTECTION TESTS")
    print("=" * 60)

    yes = radio("Yes")
    no = radio("No")

    # Basic grouping

    result = group_radio_fields(state(yes, no))
    logical = result["fields"][0]

    check("One logical field", result["field_count"], 1)
    check("One radio group", result["radio_group_count"], 1)
    check("Two members", logical["member_count"], 2)
    check("Radio group role", logical["role"], "radiogroup")
    check("Initially unanswered", logical["answered"], False)
    check("Group actionable", logical["actionable"], True)
    check("Group required", logical["required"], True)
    check("Two options", len(logical["options"]), 2)
    check("No manual review",
          logical["requires_manual_review"], False)

    # Existing selections

    selected_yes = radio("Yes", answered=True)
    selected_no = radio("No", answered=True)

    answered = group(selected_yes, no)

    check("Existing answer detected", answered["answered"], True)
    check("Selected Yes detected", answered["selected_option"], "Yes")
    check("Selected No detected",
          group(yes, selected_no)["selected_option"], "No")

    check("Answered count",
          group_radio_fields(
              state(selected_yes, no)
          )["answered_count"], 1)

    check("Answered group not required-unanswered",
          len(get_required_unanswered_fields(
              group_radio_fields(state(selected_yes, no))
          )), 0)

    check("Unanswered group required once",
          len(get_required_unanswered_fields(result)), 1)

    # Stable identity

    check("Identity survives selection",
          logical["key"], answered["key"])

    check("Identity survives reordered options",
          logical["key"], group(no, yes)["key"])

    check("Identity survives changed element IDs",
          logical["key"],
          group(
              radio("Yes", id="new_yes", key="new_yes"),
              radio("No", id="new_no", key="new_no")
          )["key"])

    check("Options stable after reordering",
          logical["options"], group(no, yes)["options"])

    # Separate groups

    separate = group_radio_fields(state(
        yes,
        no,
        radio("Yes", name="sponsorship"),
        radio("No", name="sponsorship")
    ))

    check("Different names remain separate",
          separate["radio_group_count"], 2)

    separate_forms = group_radio_fields(state(
        yes,
        no,
        radio("Yes", form_index=1),
        radio("No", form_index=1)
    ))

    check("Different forms remain separate",
          separate_forms["radio_group_count"], 2)

    # Ambiguous groups

    conflict = group(
        yes,
        radio("No", question="Do you require sponsorship?")
    )

    check("Conflicting labels require review",
          conflict["requires_manual_review"], True)

    check("Conflicting group blocked",
          conflict["actionable"], False)

    duplicate = group(
        yes,
        radio("Yes", key="duplicate")
    )

    check("Duplicate options require review",
          duplicate["requires_manual_review"], True)

    check("Missing option label requires review",
          group(yes, radio(""))["requires_manual_review"], True)

    check("Multiple selections require review",
          group(selected_yes, selected_no)[
              "requires_manual_review"
          ], True)

    check("Incomplete group requires review",
          group(yes)["requires_manual_review"], True)

    unnamed = group(radio("Yes", name=""))

    check("Unnamed radio blocked",
          unnamed["actionable"], False)

    # Hidden and disabled options

    hidden = group(
        radio("Yes", answered=True, visible=False),
        no
    )

    check("Hidden selection preserved",
          hidden["answered"], True)

    check("Hidden group blocked",
          hidden["actionable"], False)

    disabled = group(
        radio("Yes", answered=True, disabled=True),
        no
    )

    check("Disabled selection preserved",
          disabled["answered"], True)

    check("Disabled option blocks group",
          disabled["actionable"], False)

    check("Readonly option blocks group",
          group(
              radio("Yes", readonly=True), no
          )["actionable"], False)

    # Processing history integration

    history = ProcessingHistory()

    check("Unanswered group eligible",
          history.can_process(logical)["allowed"], True)

    check("Answered group preserved",
          history.can_process(answered)["action"], "PRESERVE")

    check("Group attempt reserved",
          history.reserve_attempt(logical)["allowed"], True)

    check("Duplicate attempt prevented",
          history.reserve_attempt(logical)["allowed"], False)

    history.record_outcome(logical["key"], "FILLED")

    check("Filled group preserved",
          history.can_process(answered)["action"], "PRESERVE")

    check("Cleared group requires review",
          history.can_process(logical)["action"], "REVIEW")

    prefilled_history = ProcessingHistory()

    check("Prefilled group excluded from queue",
          len(prefilled_history.build_queue(
              group_radio_fields(state(selected_yes, no))
          )), 0)

    check("Prefilled group protected after clearing",
          prefilled_history.can_process(logical)["action"],
          "REVIEW")

    # Form state comparison

    before = group_radio_fields(state(yes, no))
    after = group_radio_fields(state(selected_yes, no))

    differences = compare_form_states(before, after)

    check("Selection detected as change",
          differences["has_changed"], True)

    check("Exactly one changed logical field",
          differences["changed_count"], 1)

    check("No new field after selection",
          differences["added_count"], 0)

    check("No removed field after selection",
          differences["removed_count"], 0)

    # Input protection

    original = state(yes, no)
    original_copy = deepcopy(original)

    group_radio_fields(original)

    check("Original state unchanged",
          original, original_copy)

    text_field = radio(
        "",
        key="salary",
        type="number",
        name="salary",
        question="Desired annual salary"
    )

    mixed = group_radio_fields(
        state(yes, no, text_field)
    )

    check("Non-radio field retained",
          mixed["field_count"], 2)

    check("Non-radio metadata unchanged",
          next(
              field for field in mixed["fields"]
              if field["key"] == "salary"
          ), text_field)

    print("\n" + "=" * 60)
    print(f"Tests performed: {passed + failed}")
    print(f"Tests passed:    {passed}")
    print(f"Tests failed:    {failed}")
    print("=" * 60)

    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
