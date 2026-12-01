from application_scope import (
    identify_application_scope,
    is_field_in_scope
)


passed = 0
failed = 0


def check(description, actual, expected):

    global passed, failed

    if actual == expected:

        passed += 1
        print(f"PASS: {description}")

    else:

        failed += 1
        print(f"FAIL: {description}")
        print(f"  Expected: {expected}")
        print(f"  Actual:   {actual}")


def field(key, question, index=0,
          visible=True, disabled=False):

    return {
        "key": key,
        "id": key,
        "name": key,
        "question": question,
        "label": question,
        "tag": "input",
        "type": "text",
        "form_index": index,
        "visible": visible,
        "disabled": disabled,
        "readonly": False,
        "answered": False,
        "actionable": visible and not disabled
    }


def application(index=0):

    return [
        field(f"first_{index}", "First Name", index),
        field(f"last_{index}", "Last Name", index),
        field(f"email_{index}", "Email Address", index),
        field(f"phone_{index}", "Phone Number", index),
        field(
            f"salary_{index}",
            "What is your desired annual salary?",
            index
        )
    ]


def main():

    print("=" * 65)
    print("APPLICATION FORM SCOPE TESTS")
    print("=" * 65)

    print("\nSCENARIO 1: Valid application")

    fields = application()
    scope = identify_application_scope(fields)

    check("Application identified",
          scope["verified"], True)

    check("Correct form index",
          scope["form_index"], 0)

    check("One application candidate",
          scope["candidate_count"], 1)

    check("Five scoped fields",
          len(scope["field_keys"]), 5)

    check("Screening field included",
          is_field_in_scope(fields[-1], scope), True)


    print("\nSCENARIO 2: Unrelated forms")

    fields = application(1)

    search = field("search", "Search", 0)
    newsletter = field("newsletter", "Email Address", 2)

    fields.extend([search, newsletter])

    scope = identify_application_scope(fields)

    check("Application identified",
          scope["verified"], True)

    check("Correct application selected",
          scope["form_index"], 1)

    check("Search excluded",
          is_field_in_scope(search, scope), False)

    check("Newsletter excluded",
          is_field_in_scope(newsletter, scope), False)

    check("Only application fields included",
          len(scope["field_keys"]), 5)


    print("\nSCENARIO 3: Multiple applications")

    scope = identify_application_scope(
        application(0) + application(1)
    )

    check("Ambiguous forms rejected",
          scope["verified"], False)

    check("Two candidates detected",
          scope["candidate_count"], 2)

    check("No form selected",
          scope["form_index"], None)

    check("No scoped fields",
          scope["field_keys"], [])


    print("\nSCENARIO 4: Incomplete application")

    fields = application()
    fields.pop(1)

    scope = identify_application_scope(fields)

    check("Missing last name rejected",
          scope["verified"], False)

    check("No candidate identified",
          scope["candidate_count"], 0)


    print("\nSCENARIO 5: Hidden primary fields")

    fields = application()
    fields[0]["visible"] = False

    scope = identify_application_scope(fields)

    check("Hidden first name rejected",
          scope["verified"], False)


    print("\nSCENARIO 6: Disabled primary fields")

    fields = application()
    fields[2]["disabled"] = True

    scope = identify_application_scope(fields)

    check("Disabled email rejected",
          scope["verified"], False)


    print("\nSCENARIO 7: Invalid form ownership")

    scope = identify_application_scope(
        application(-1)
    )

    check("Unowned fields rejected",
          scope["verified"], False)

    scope = identify_application_scope(
        application(True)
    )

    check("Boolean form index rejected",
          scope["verified"], False)


    print("\nSCENARIO 8: Duplicate identities")

    fields = application()
    fields[1]["key"] = fields[0]["key"]

    scope = identify_application_scope(fields)

    check("Duplicate identities rejected",
          scope["verified"], False)


    print("\nSCENARIO 9: Invalid metadata")

    check("Missing fields rejected",
          identify_application_scope(None)["verified"],
          False)

    check("Invalid collection rejected",
          identify_application_scope({})["verified"],
          False)

    check("Invalid field rejected",
          identify_application_scope([None])["verified"],
          False)

    check("Empty collection rejected",
          identify_application_scope([])["verified"],
          False)


    print("\nSCENARIO 10: Scope membership")

    fields = application()
    scope = identify_application_scope(fields)

    check("Known field accepted",
          is_field_in_scope(fields[0], scope), True)

    check("Unknown field rejected",
          is_field_in_scope(
              field("unknown", "Unknown"), scope
          ), False)

    changed = dict(fields[0])
    changed["form_index"] = 2

    check("Changed form ownership rejected",
          is_field_in_scope(changed, scope), False)

    check("Missing scope rejected",
          is_field_in_scope(fields[0], None), False)

    check("Missing field rejected",
          is_field_in_scope(None, scope), False)


    print("\n" + "=" * 65)
    print("APPLICATION SCOPE TEST SUMMARY")
    print("=" * 65)
    print(f"Tests performed: {passed + failed}")
    print(f"Tests passed:    {passed}")
    print(f"Tests failed:    {failed}")
    print("=" * 65)

    raise SystemExit(1 if failed else 0)


if __name__ == "__main__":
    main()
