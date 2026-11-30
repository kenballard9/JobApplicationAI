from copy import deepcopy

from radio_group_safety import RadioGroupSafety

from radio_group_handler import group_radio_fields

from test_radio_group_handler import radio, state

from processing_history import ProcessingHistory


passed = 0
failed = 0


def check(description, actual, expected):

    global passed, failed

    if actual == expected:
        passed += 1
        print(f"[PASS] {description}")
    else:
        failed += 1
        print(f"[FAIL] {description}")
        print(f"  Expected: {expected}")
        print(f"  Actual:   {actual}")


def snapshot(*fields):

    return group_radio_fields(state(*fields))


def main():

    print("=" * 60)
    print("RADIO GROUP SAFETY TESTS")
    print("=" * 60)

    yes = radio("Yes")
    no = radio("No")

    blank = snapshot(yes, no)

    selected_yes = snapshot(
        radio("Yes", answered=True),
        no
    )

    selected_no = snapshot(
        yes,
        radio("No", answered=True)
    )

    key = blank["fields"][0]["key"]

    # Initial unanswered group

    safety = RadioGroupSafety()

    safety.observe(blank)

    check("Unanswered group not protected",
          safety.is_protected(key), False)

    check("Unanswered group remains actionable",
          safety.apply_protection(blank)["fields"][0]
          ["actionable"], True)

    # Existing answer

    safety.observe(selected_yes)

    check("Selected group protected",
          safety.is_protected(key), True)

    protected = safety.apply_protection(selected_yes)

    check("Selected group not actionable",
          protected["fields"][0]["actionable"], False)

    check("Selected answer retained",
          protected["fields"][0]["selected_option"], "Yes")

    # Changed answer

    safety.observe(selected_no)

    check("Changed answer remains protected",
          safety.is_protected(key), True)

    check("Changed selection not overwritten",
          safety.apply_protection(selected_no)["fields"][0]
          ["selected_option"], "No")

    # Cleared answer

    safety.observe(blank)

    check("Cleared answer remains protected",
          safety.is_protected(key), True)

    check("Cleared answer cannot be refilled",
          safety.apply_protection(blank)["fields"][0]
          ["actionable"], False)

    # Initially hidden selection

    hidden = snapshot(
        radio("Yes", answered=True, visible=False),
        no
    )

    hidden_safety = RadioGroupSafety()

    hidden_safety.observe(hidden)

    check("Initially hidden selection protected",
          hidden_safety.is_protected(key), True)

    hidden_safety.observe(blank)

    check("Hidden selection clearing remains blocked",
          hidden_safety.apply_protection(blank)["fields"][0]
          ["actionable"], False)

    # Initially disabled selection

    disabled = snapshot(
        radio("Yes", answered=True, disabled=True),
        no
    )

    disabled_safety = RadioGroupSafety()

    disabled_safety.observe(disabled)

    check("Initially disabled selection protected",
          disabled_safety.is_protected(key), True)

    disabled_safety.observe(blank)

    check("Disabled selection clearing remains blocked",
          disabled_safety.apply_protection(blank)["fields"][0]
          ["actionable"], False)

    # Removed and recreated group

    removed_safety = RadioGroupSafety()

    removed_safety.observe(blank)
    removed_safety.observe(snapshot())

    check("Removed group protected",
          removed_safety.is_protected(key), True)

    removed_safety.observe(blank)

    check("Recreated group blocked",
          removed_safety.apply_protection(blank)["fields"][0]
          ["actionable"], False)

    check("Missing group remembered",
          removed_safety.get_summary()["missing_groups"], 1)

    # Changed question

    changed_question = snapshot(
        radio("Yes", question="New question"),
        radio("No", question="New question")
    )

    question_safety = RadioGroupSafety()

    question_safety.observe(blank)
    question_safety.observe(changed_question)

    check("Changed question protected",
          question_safety.is_protected(key), True)

    # Changed options

    changed_options = snapshot(
        yes,
        no,
        radio("Maybe")
    )

    option_safety = RadioGroupSafety()

    option_safety.observe(blank)
    option_safety.observe(changed_options)

    check("Changed options protected",
          option_safety.is_protected(key), True)

    # Reordered options

    reordered_safety = RadioGroupSafety()

    reordered_safety.observe(blank)
    reordered_safety.observe(snapshot(no, yes))

    check("Reordering alone does not block group",
          reordered_safety.is_protected(key), False)

    # Ambiguous group

    duplicate = snapshot(
        yes,
        radio("Yes", key="duplicate")
    )

    ambiguous_safety = RadioGroupSafety()

    ambiguous_safety.observe(duplicate)

    check("Ambiguous group protected",
          ambiguous_safety.is_protected(key), True)

    ambiguous_safety.observe(blank)

    check("Previously ambiguous group stays blocked",
          ambiguous_safety.is_protected(key), True)

    # Processing history compatibility

    history = ProcessingHistory()

    protected_blank = safety.apply_protection(blank)

    check("Protected group excluded from queue",
          len(history.build_queue(protected_blank)), 0)

    check("Protected group cannot reserve attempt",
          history.reserve_attempt(
              protected_blank["fields"][0]
          )["allowed"], False)

    # Snapshot integrity

    original = deepcopy(blank)

    safety.apply_protection(blank)

    check("Original snapshot unchanged",
          blank, original)

    check("Protected actionable count recalculated",
          protected_blank["actionable_count"], 0)

    check("Protected fingerprint recalculated",
          protected_blank["fingerprint"]
          != blank["fingerprint"], True)

    # Independent application sessions

    fresh = RadioGroupSafety()

    fresh.observe(blank)

    check("New session has independent protection",
          fresh.is_protected(key), False)

    check("New session group actionable",
          fresh.apply_protection(blank)["fields"][0]
          ["actionable"], True)

    # Summary

    check("Observed group count",
          safety.get_summary()["observed_groups"], 1)

    check("Protected group count",
          safety.get_summary()["protected_groups"], 1)

    print("\n" + "=" * 60)
    print(f"Tests performed: {passed + failed}")
    print(f"Tests passed:    {passed}")
    print(f"Tests failed:    {failed}")
    print("=" * 60)

    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
