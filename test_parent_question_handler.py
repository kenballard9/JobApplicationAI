from copy import deepcopy

from parent_question_handler import (
    identify_parent_question
)


def parent(**overrides):

    field = {
        "key": "parent",
        "question": "Do you have Power BI experience?",
        "form_index": 0,
        "document_order": 1,
        "type": "radio",
        "tag": "input",
        "is_radio_group": True,
        "actionable": True,
        "answered": False,
        "options": ["Yes", "No"]
    }

    field.update(overrides)

    return field


def child(**overrides):

    field = {
        "key": "child",
        "question": "If yes, how many years of experience?",
        "form_index": 0,
        "document_order": 2,
        "type": "number",
        "tag": "input",
        "actionable": True,
        "answered": False,
        "options": []
    }

    field.update(overrides)

    return field


def main():

    passed = 0
    failed = 0

    def check(description, actual, expected):

        nonlocal passed, failed

        if actual == expected:
            passed += 1
            print(f"[PASS] {description}")
        else:
            failed += 1
            print(f"[FAIL] {description}")
            print(f"  Expected: {expected}")
            print(f"  Actual:   {actual}")

    def resolve(fields, explicit=None):

        return identify_parent_question(
            "child",
            fields,
            explicit_parent_key=explicit
        )

    print("=" * 60)
    print("PARENT QUESTION IDENTIFICATION TESTS")
    print("=" * 60)

    fields = [parent(), child()]

    # Compatible candidate

    result = resolve(fields)

    check("Single candidate detected",
          result["status"], "CANDIDATE_FOUND")

    check("Correct candidate identity",
          result["candidate_keys"], ["parent"])

    check("Candidate is not a verified parent",
          result["parent_key"], None)

    check("Expected parent answer",
          result["expected_parent_answer"], "Yes")

    check("Candidate cannot authorize filling",
          result["automatic_fill_allowed"], False)

    # Explicit relationship

    result = resolve(fields, "parent")

    check("Explicit compatible parent identified",
          result["status"], "PARENT_IDENTIFIED")

    check("Correct parent identity",
          result["parent_key"], "parent")

    check("Parent answer verification required",
          result["requires_parent_verification"], True)

    check("Identified parent cannot authorize filling",
          result["automatic_fill_allowed"], False)

    # Question order

    check("Parent after child rejected",
          resolve([
              parent(document_order=3),
              child()
          ])["status"], "AMBIGUOUS")

    check("Same document order rejected",
          resolve([
              parent(document_order=2),
              child()
          ])["status"], "AMBIGUOUS")

    check("List order does not replace document order",
          resolve([
              child(),
              parent()
          ])["status"], "CANDIDATE_FOUND")

    check("Missing child order rejected",
          resolve([
              parent(),
              child(document_order=None)
          ])["status"], "AMBIGUOUS")

    check("Missing parent order rejected",
          resolve([
              parent(document_order=None),
              child()
          ])["status"], "AMBIGUOUS")

    # Form boundaries

    check("Different form rejected",
          resolve([
              parent(form_index=1),
              child()
          ])["status"], "AMBIGUOUS")

    check("Unowned controls rejected",
          resolve([
              parent(form_index=-1),
              child(form_index=-1)
          ])["status"], "AMBIGUOUS")

    # Multiple parents

    multiple = [
        parent(),
        parent(
            key="parent2",
            document_order=0
        ),
        child()
    ]

    result = resolve(multiple)

    check("Multiple parents require review",
          result["status"], "AMBIGUOUS")

    check("Both candidates retained",
          set(result["candidate_keys"]),
          {"parent", "parent2"})

    check("Explicit parent resolves ambiguity",
          resolve(
              multiple,
              "parent2"
          )["parent_key"], "parent2")

    # Invalid explicit references

    check("Unknown explicit parent rejected",
          resolve(fields, "missing")["status"],
          "AMBIGUOUS")

    check("Self-reference rejected",
          resolve(fields, "child")["status"],
          "AMBIGUOUS")

    # Compatible options

    check("Missing expected option rejected",
          resolve([
              parent(options=["No", "Other"]),
              child()
          ])["status"], "AMBIGUOUS")

    check("Duplicate options rejected",
          resolve([
              parent(options=["Yes", "Yes", "No"]),
              child()
          ])["status"], "AMBIGUOUS")

    check("Single option rejected",
          resolve([
              parent(options=["Yes"]),
              child()
          ])["status"], "AMBIGUOUS")

    check("Case-insensitive options supported",
          resolve([
              parent(options=["YES", "NO"]),
              child()
          ])["status"], "CANDIDATE_FOUND")

    check("No condition supported",
          resolve([
              parent(),
              child(question="If no, explain.")
          ])["expected_parent_answer"], "No")

    check("Other condition supported",
          resolve([
              parent(options=["Yes", "No", "Other"]),
              child(question="If other, specify.")
          ])["status"], "CANDIDATE_FOUND")

    check("Missing Other option rejected",
          resolve([
              parent(),
              child(question="If other, specify.")
          ])["status"], "AMBIGUOUS")

    check("Disabled option rejected",
          resolve([
              parent(options=[
                  {"label": "Yes", "disabled": True},
                  {"label": "No", "disabled": False}
              ]),
              child()
          ])["status"], "AMBIGUOUS")

    # Control types

    check("Native dropdown supported",
          resolve([
              parent(
                  type="select-one",
                  tag="select",
                  is_radio_group=False
              ),
              child()
          ])["status"], "CANDIDATE_FOUND")

    check("Multiple selection rejected",
          resolve([
              parent(
                  type="select-multiple",
                  tag="select"
              ),
              child()
          ])["status"], "AMBIGUOUS")

    check("Text field cannot be parent",
          resolve([
              parent(type="text"),
              child()
          ])["status"], "AMBIGUOUS")

    check("Individual radio member rejected",
          resolve([
              parent(is_radio_group=False),
              child()
          ])["status"], "AMBIGUOUS")

    # Safety restrictions

    check("Unavailable parent rejected",
          resolve([
              parent(actionable=False),
              child()
          ])["status"], "AMBIGUOUS")

    check("Unavailable child rejected",
          resolve([
              parent(),
              child(actionable=False)
          ])["status"], "AMBIGUOUS")

    check("Restricted parent rejected",
          resolve([
              parent(question="Do you consent?"),
              child()
          ])["status"], "AMBIGUOUS")

    check("Conditional parent rejected",
          resolve([
              parent(question="If yes, explain."),
              child()
          ])["status"], "AMBIGUOUS")

    check("Parent marked for review rejected",
          resolve([
              parent(requires_manual_review=True),
              child()
          ])["status"], "AMBIGUOUS")

    check("Restricted child rejected",
          resolve([
              parent(),
              child(question="If yes, provide consent.")
          ])["status"], "RESTRICTED")

    check("Ambiguous child rejected",
          resolve([
              parent(),
              child(question="If applicable, explain.")
          ])["status"], "AMBIGUOUS")

    check("Standalone child classified correctly",
          resolve([
              parent(),
              child(question="What is your salary?")
          ])["status"], "STANDALONE")

    # Invalid metadata

    check("Duplicate field keys rejected",
          resolve([
              parent(),
              parent(),
              child()
          ])["status"], "INVALID")

    check("Missing field key rejected",
          resolve([
              parent(key=""),
              child()
          ])["status"], "INVALID")

    check("Missing child rejected",
          resolve([parent()])["status"], "INVALID")

    check("Invalid collection rejected",
          resolve(None)["status"], "INVALID")

    check("Invalid field metadata rejected",
          resolve([None, child()])["status"],
          "INVALID")

    # Answer verification separation

    result = resolve([
        parent(
            answered=True,
            selected_option="Yes"
        ),
        child()
    ], "parent")

    check("Existing answer still requires verification",
          result["requires_parent_verification"], True)

    check("Existing answer cannot authorize filling",
          result["automatic_fill_allowed"], False)

    # Input integrity

    original = deepcopy(fields)

    resolve(fields, "parent")

    check("Original fields unchanged",
          fields, original)

    print("\n" + "=" * 60)
    print(f"Tests performed: {passed + failed}")
    print(f"Tests passed:    {passed}")
    print(f"Tests failed:    {failed}")
    print("=" * 60)

    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
