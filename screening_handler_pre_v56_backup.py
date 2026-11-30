import re
import json
import unicodedata


def normalize_question(question):
    text = unicodedata.normalize(
        "NFKC", str(question or "")
    ).lower()

    text = text.replace("’", "'")
    text = re.sub(r"\bu\.s\.a\.?", "usa", text)
    text = re.sub(r"\bu\.s\.?", "us", text)
    text = re.sub(r"[^\w\s]", " ", text)

    return " ".join(text.split())


QUESTION_PATTERNS = {
    "work_authorization": [
        "Are you authorized to work in the United States?",
        "Are you legally authorized to work in the United States?",
        "Are you legally eligible to work in the United States?",
        "Are you authorized to work in the US?",
        "Are you legally authorized to work in the US?"
    ],
    "requires_sponsorship": [
        "Will you require visa sponsorship?",
        "Do you require visa sponsorship?",
        "Will you now or in the future require visa sponsorship?",
        "Will you now or in the future require sponsorship?",
        "Do you now or in the future require sponsorship?"
    ],
    "willing_to_relocate": [
        "Are you willing to relocate?",
        "Would you be willing to relocate?",
        "Are you open to relocation?"
    ],
    "willing_to_travel": [
        "Are you willing to travel?",
        "Would you be willing to travel?"
    ],
    "work_arrangement": [
        "Preferred work arrangement",
        "What is your preferred work arrangement?",
        "Preferred work environment"
    ],
    "employment_type": [
        "Preferred employment type",
        "What is your preferred employment type?"
    ],
    "notice_period": [
        "Notice period",
        "What is your notice period?",
        "When can you start?",
        "When are you available to start?"
    ],
    "background_check": [
        "Are you willing to undergo a background check?",
        "Are you willing to submit to a background check?"
    ],
    "drug_screening": [
        "Are you willing to undergo a drug screening?",
        "Are you willing to take a drug test?"
    ],
    "over_18": [
        "Are you at least 18 years old?",
        "Are you 18 years of age or older?"
    ],
    "desired_salary": [
        "What are your annual salary expectations?",
        "What is your desired annual salary?",
        "Desired annual salary",
        "Expected annual salary"
    ],
    "bi_years_of_experience": [
        "How many years of experience do you have in Business Intelligence?",
        "Years of Business Intelligence experience"
    ],
    "time_zone": [
        "What is your time zone?",
        "Time zone",
        "What is the time zone you most commonly operate in?"
    ],
    "based_in_usa": [
        "Please confirm you're based in the USA",
        "Are you currently based in the USA?",
        "Are you based in the United States?",
        "Due to current team needs, we are only considering candidates based in the USA. Please confirm you're based in the USA."
    ]
}


def identify_screening_question(question):
    normalized = normalize_question(question)

    for field, patterns in QUESTION_PATTERNS.items():
        for pattern in patterns:
            if normalize_question(pattern) == normalized:
                return field

    return None


def format_answer(answer):
    if isinstance(answer, bool):
        return "Yes" if answer else "No"

    return answer


def get_profile_answer(question, profile):
    answers = profile.get("screening_answers", {})
    normalized = normalize_question(question)

    # Preserve previously configured custom answers.
    for custom_question, answer in answers.get(
        "custom_answers", {}
    ).items():
        if normalize_question(custom_question) == normalized:
            return format_answer(answer)

    field = identify_screening_question(question)

    if field is None:
        return None

    if field == "based_in_usa":
        country = normalize_question(
            profile.get("country")
        )

        if country in ["united states", "usa", "us"]:
            return "Yes"

        return None

    if field == "work_authorization":
        return format_answer(
            answers.get(
                "work_authorization",
                answers.get("authorized_to_work")
            )
        )

    return format_answer(answers.get(field))


def is_travel_related(question):

    return bool(
        re.search(
            r"\b(?:travel\w*|trips?|overnight|"
            r"domestic|domestically|international|"
            r"internationally|overseas|abroad)\b",
            str(question or ""),
            re.IGNORECASE
        )
    )


def is_source_related(question):

    from source_intent import detect_source_intent

    if detect_source_intent(question)["matched"]:
        return True

    normalized = normalize_question(question)

    return bool(
        re.search(
            r"\b(?:hear about|learn about|"
            r"application source|job discovery source|"
            r"job posting source|source of application|"
            r"job board|referred|referrer|referral|"
            r"find this job|find this position|"
            r"find this opportunity|discover this job)\b",
            normalized
        )
    ) or normalized == "source"


def resolve_screening_answer(
    question,
    profile,
    job_context=None
):

    if is_source_related(question):

        try:

            from source_intent import resolve_source_question

            from source_option_matcher import (
                normalize,
                UNKNOWN_SOURCES
            )

            result = resolve_source_question(
                question,
                job_context
            )

            answer = result.get("answer")

            if (
                result.get("requires_manual_review") is False
                and result.get("source") == "job_context"
                and isinstance(answer, str)
                and normalize(answer) not in UNKNOWN_SOURCES
            ):

                return (
                    answer,
                    "job_context",
                    result["reason"]
                )

            return (
                None,
                None,
                "Source review: " + (
                    result.get("reason")
                    or "Unknown discovery source"
                )
            )

        except Exception as error:

            return (
                None,
                None,
                f"Source lookup failed: {type(error).__name__}"
            )

    return resolve_pre_v55_answer(question, profile)


def resolve_pre_v55_answer(question, profile):

    # Travel questions must not fall back to
    # the original general willingness answer.
    if is_travel_related(question):

        try:

            from travel_intent import resolve_travel_question

            result = resolve_travel_question(
                question,
                profile
            )

            if (
                result.get("requires_manual_review") is False
                and result.get("source") == "travel_preferences"
                and result.get("answer") in ("Yes", "No")
            ):

                return (
                    result["answer"],
                    result["source"],
                    result["reason"]
                )

            return (
                None,
                None,
                "Travel review: " + (
                    result.get("reason")
                    or "Unsupported travel requirement"
                )
            )

        except Exception as error:

            return (
                None,
                None,
                f"Travel lookup failed: {type(error).__name__}"
            )

    # Preserve the complete V5.3 answer engine.
    return resolve_non_travel_answer(
        question,
        profile
    )


def resolve_non_travel_answer(question, profile):
    from compensation_intent import resolve_compensation_question

    # Preserve existing profile, knowledge,
    # and contextual answer retrieval.
    answer, source, reason = resolve_existing_answer(
        question, profile
    )

    if answer is not None:
        return answer, source, reason

    # Evaluate compensation compatibility.
    try:
        result = resolve_compensation_question(
            question, profile
        )

        if (
            result.get("requires_manual_review") is False
            and result.get("source") == "compensation_preferences"
            and result.get("answer") in ("Yes", "No")
        ):
            return (
                result["answer"],
                result["source"],
                result["reason"]
            )

    except Exception as error:
        return (
            None,
            None,
            f"Compensation lookup failed: {type(error).__name__}"
        )

    # Preserve specific existing review reasons.
    # Improve generic reasons for compensation questions.
    if reason == "Unsupported question category":
        import re

        if re.search(
            r"\\b(?:salary|compensation|pay rate|hourly rate|wage)\\b",
            str(question or ""),
            re.IGNORECASE
        ):
            compensation_reason = result.get("reason")

            if compensation_reason:
                return (
                    None,
                    None,
                    f"Compensation review: {compensation_reason}"
                )

    return None, None, reason


def resolve_existing_answer(question, profile):
    from contextual_matcher import match_contextual_question

    # Preserve the existing answer retrieval process.
    answer, source, reason = resolve_standard_answer(
        question, profile
    )

    if answer is not None:
        return answer, source, reason

    # Try contextual matching as a fallback.
    contextual = match_contextual_question(question)

    if contextual["requires_manual_review"]:
        return None, None, reason

    matched = contextual.get("matched_question")

    if not matched:
        return None, None, reason

    # Retrieve an answer using the validated question.
    answer, source, reason = resolve_standard_answer(
        matched, profile
    )

    if answer is not None:
        return (
            answer,
            source,
            f"Contextual match: {matched}; {reason}"
        )

    return None, None, reason


def resolve_standard_answer(question, profile):
    # Restrict legal attestations and sensitive questions even for custom answers.
    from ambiguity_handler import analyze_ambiguity
    ambiguity = analyze_ambiguity(question)
    if "restricted_question" in ambiguity["reasons"]:
        return None, None, "Restricted question"

    answer = get_profile_answer(question, profile)
    if answer is not None and str(answer).strip():
        return answer, "applicant_profile", "Configured profile answer"

    from answer_engine import generate_answer
    try:
        result = generate_answer(question)
        answer = result.get("answer")
        if (result.get("status") == "ANSWER FOUND"
                and result.get("requires_manual_review") is False
                and result.get("source") == "applicant_knowledge"
                and type(answer) in (str, int, float)
                and str(answer).strip()):
            return answer, "applicant_knowledge", result.get("reason")
        return None, None, result.get("reason") or "Manual review"
    except Exception as error:
        return None, None, f"Knowledge lookup failed: {type(error).__name__}"


def get_screening_answer(
    question,
    profile,
    job_context=None
):
    return resolve_screening_answer(
        question,
        profile,
        job_context=job_context
    )[0]


def resolve_option_match(
    question,
    answer,
    answer_source,
    options,
    field=None
):

    if answer is None:
        return None, None, "No verified answer"

    if answer_source == "job_context":

        from source_intent import detect_source_intent
        from source_option_matcher import match_source_option

        intent = detect_source_intent(question)

        if not intent["matched"]:
            return None, None, "Unsupported source question"

        result = match_source_option(
            answer,
            options,
            allow_category=(
                intent["intent"] == "job_discovery_source"
            )
        )

        return (
            result["matched_option"],
            result["match_type"],
            result["reason"]
        )

    matches = [
        option
        for option in options
        if answer_matches(option, answer, field)
    ]

    if len(matches) == 1:
        return matches[0], "standard", "Unique option match"

    return None, None, "No unique compatible option"


def answer_matches(option, answer, field=None):
    option = normalize_question(option)
    answer = normalize_question(answer)

    if not option or not answer:
        return False

    if option == answer:
        return True

    aliases = {
        "full time": [
            "full time employment"
        ],
        "remote": [
            "fully remote",
            "100 remote",
            "remote work"
        ],
        "immediately": [
            "immediate",
            "available immediately",
            "as soon as possible",
            "asap"
        ],
        "eastern time": [
            "eastern",
            "et",
            "eastern time us canada",
            "eastern time us and canada",
            "us eastern time",
            "america new_york"
        ]
    }

    # Match expanded answers only in the correct context.
    if field == "based_in_usa" and answer == "yes":
        return option in [
            "yes i m currently based in the usa",
            "yes i am currently based in the usa",
            "yes i am based in the united states"
        ]

    return option in aliases.get(answer, [])


def get_control_metadata(control):
    return control.evaluate("""
        el => {
            const clean = value =>
                (value || "").replace(/\\s+/g, " ").trim();

            const label = clean(
                Array.from(el.labels || [])
                    .map(node => node.innerText)
                    .join(" ")
            );

            const referencedLabel = node => clean(
                (node.getAttribute("aria-labelledby") || "")
                    .split(/\\s+/)
                    .filter(Boolean)
                    .map(id => document.getElementById(id))
                    .filter(Boolean)
                    .map(node => node.innerText)
                    .join(" ")
            );

            const fieldset = el.closest("fieldset");
            const legend = fieldset
                ? fieldset.querySelector("legend")
                : null;

            const group = el.closest(
                '[role="radiogroup"], [role="group"]'
            );

            const groupLabel = group
                ? referencedLabel(group) ||
                  group.getAttribute("aria-label") || ""
                : "";

            const role = el.getAttribute("role") || "";
            const type = el.type || "";
            const tag = el.tagName.toLowerCase();

            let question =
                referencedLabel(el) ||
                label ||
                el.getAttribute("aria-label") ||
                "";

            if (type === "radio" || type === "checkbox") {
                question =
                    (legend ? clean(legend.innerText) : "") ||
                    groupLabel ||
                    question;
            }

            return {
                id: el.id || "",
                name: el.name || "",
                question: clean(question),
                label: label,
                option_label: label ||
                    el.getAttribute("aria-label") || "",
                tag: tag,
                type: type,
                role: role,
                disabled: el.matches(":disabled") ||
                    el.getAttribute("aria-disabled") === "true",
                readonly: Boolean(el.readOnly),
                connected: el.isConnected,
                form_index: Array.from(document.forms)
                    .indexOf(el.form),
                autocomplete:
                    el.getAttribute("aria-autocomplete") || ""
            };
        }
    """)


def get_stable_locator(frame, control, metadata):
    if metadata["id"]:
        candidate = frame.locator(
            "[id=" + json.dumps(metadata["id"]) + "]"
        )

        if candidate.count() == 1:
            return candidate

    if metadata["name"]:
        candidate = frame.locator(
            metadata["tag"] +
            "[name=" +
            json.dumps(metadata["name"]) +
            "]"
        )

        if candidate.count() == 1:
            return candidate

    if metadata["label"]:
        candidate = frame.get_by_label(
            metadata["label"],
            exact=True
        )

        if candidate.count() == 1:
            return candidate

    return control


def get_custom_listbox(frame, control):
    ids = (
        (control.get_attribute("aria-controls") or "")
        + " " +
        (control.get_attribute("aria-owns") or "")
    ).split()

    for listbox_id in dict.fromkeys(ids):
        candidate = frame.locator(
            "[id=" + json.dumps(listbox_id) + "]"
        )

        if candidate.count() == 1:
            if candidate.is_visible():
                return candidate

    return None


def extract_dropdown_options(page, control):
    metadata = get_control_metadata(control)

    if metadata["tag"] == "select":
        return control.evaluate("""
            el => Array.from(el.options)
                .filter(option =>
                    !option.matches(":disabled") &&
                    option.value !== ""
                )
                .map(option => option.text.trim())
        """)

    if metadata["role"] == "combobox":
        try:
            control.click(timeout=3000)

            for _ in range(12):
                listbox = get_custom_listbox(page, control)

                if listbox is not None:
                    options = listbox.locator(
                        '[role="option"]:visible'
                        ':not([aria-disabled="true"])'
                    ).all_text_contents()

                    if options:
                        return [
                            option.strip()
                            for option in options
                            if option.strip()
                        ]

                page.wait_for_timeout(250)

        finally:
            try:
                control.press("Escape", timeout=1000)
            except Exception:
                pass

    return []


def select_screening_option(page, control, answer):
    metadata = get_control_metadata(control)

    if metadata["tag"] == "select":
        options = control.evaluate("""
            el => Array.from(el.options)
                .filter(option =>
                    !option.matches(":disabled") &&
                    option.value !== ""
                )
                .map(option => ({
                    text: option.text.trim(),
                    value: option.value
                }))
        """)

        matches = [
            option for option in options
            if normalize_question(option["text"])
            == normalize_question(answer)
        ]

        if len(matches) != 1:
            return False

        control.select_option(
            label=matches[0]["text"],
            timeout=3000
        )

        selected = control.evaluate("""
            el => Array.from(el.selectedOptions)
                .map(option => option.text.trim())
        """)

        return (
            len(selected) == 1
            and normalize_question(selected[0])
            == normalize_question(answer)
        )

    if metadata["role"] == "combobox":
        try:
            control.click(timeout=3000)

            for _ in range(12):
                listbox = get_custom_listbox(page, control)

                if listbox is not None:
                    options = listbox.locator(
                        '[role="option"]:visible'
                        ':not([aria-disabled="true"])'
                    ).all()

                    matches = [
                        option for option in options
                        if normalize_question(option.inner_text())
                        == normalize_question(answer)
                    ]

                    if len(matches) > 1:
                        return False

                    if len(matches) == 1:
                        matches[0].click(timeout=3000)

                        page.wait_for_timeout(300)

                        actual = control.evaluate("""
                            el => {
                                const parent = el.closest(
                                    'div[class*="control"]'
                                );

                                const selected = parent
                                    ? parent.querySelector(
                                        '[class*="singleValue"]'
                                    )
                                    : null;

                                return {
                                    value: el.value || "",
                                    text: el.innerText || "",
                                    selected: selected
                                        ? selected.innerText
                                        : "",
                                    expanded: el.getAttribute(
                                        "aria-expanded"
                                    )
                                };
                            }
                        """)

                        return (
                            actual["expanded"] != "true"
                            and any(
                                normalize_question(value)
                                == normalize_question(answer)
                                for value in [
                                    actual["value"],
                                    actual["text"],
                                    actual["selected"]
                                ]
                            )
                        )

                page.wait_for_timeout(250)

        finally:
            try:
                if control.get_attribute("aria-expanded") == "true":
                    control.press("Escape", timeout=1000)
            except Exception:
                pass

    return False


def detect_screening_questions(
    page,
    profile,
    auto_fill=False,
    job_context=None
):
    results = []
    processed_groups = set()

    excluded_fields = {
        "preferred first name",
        "preferred name",
        "legal first name",
        "legal last name",
        "middle name",
        "given name",
        "family name",
        "surname",
        "mobile phone",
        "mobile phone number",
        "telephone number",
        "country code",
        "location",
        "current city",
        "linkedin url",
        "linkedin profile url",
        "github url",
        "github profile url",
        "resume cv",
        "curriculum vitae",
        "first name",
        "last name",
        "email",
        "email address",
        "phone",
        "phone number",
        "country",
        "location city",
        "city",
        "state",
        "zip code",
        "postal code",
        "linkedin profile",
        "github profile",
        "phone country code",
        "address",
        "resume",
        "cover letter"
    }

    if page.is_closed():
        return results

    print("\n" + "=" * 60)
    print("SCREENING QUESTION DETECTION - V5.5")
    print("=" * 60)

    # Process only the main application document.
    frame = page.main_frame

    controls = frame.locator(
        "input, select, textarea, [role='combobox']"
    ).element_handles()

    candidates = []

    for control in controls:
        try:
            if not control.is_visible():
                continue

            metadata = get_control_metadata(control)

            if metadata["disabled"] or metadata["readonly"]:
                continue

            if metadata["type"] in [
                "hidden", "submit", "button",
                "reset", "file", "password"
            ]:
                continue

            question = metadata["question"]

            if not question:
                continue

            if normalize_question(question) in excluded_fields:
                continue

            candidates.append({
                "control": get_stable_locator(
                    frame, control, metadata
                ),
                "metadata": metadata
            })

        except Exception as error:
            print(f"Detection error: {error}")

    for item in candidates:
        control = item["control"]
        metadata = item["metadata"]

        question = metadata["question"]
        field = identify_screening_question(question)
        answer, answer_source, answer_reason = resolve_screening_answer(
            question,
            profile,
            job_context=job_context
        )

        control_type = (
            metadata["role"]
            or metadata["type"]
            or metadata["tag"]
        )

        options = []
        matching_option = None
        option_match_type = None
        option_match_reason = None
        selection_successful = False

        try:
            live = get_control_metadata(control)

            if (
                not live["connected"]
                or live["disabled"]
                or normalize_question(live["question"])
                != normalize_question(question)
            ):
                print(f"SKIPPED: Control changed - {question}")
                continue

            # RADIO BUTTONS
            if metadata["type"] == "radio":
                group_key = (
                    metadata["form_index"],
                    metadata["name"],
                    normalize_question(question)
                )

                if group_key in processed_groups:
                    continue

                processed_groups.add(group_key)

                radio_group = [
                    candidate
                    for candidate in candidates
                    if candidate["metadata"]["type"] == "radio"
                    and candidate["metadata"]["name"]
                    == metadata["name"]
                    and candidate["metadata"]["form_index"]
                    == metadata["form_index"]
                    and normalize_question(
                        candidate["metadata"]["question"]
                    ) == normalize_question(question)
                ]

                options = [
                    candidate["metadata"]["option_label"]
                    for candidate in radio_group
                ]

                selected_option, option_match_type, option_match_reason = (
                    resolve_option_match(
                        question,
                        answer,
                        answer_source,
                        options,
                        field
                    )
                )

                matches = [
                    candidate for candidate in radio_group
                    if selected_option is not None
                    and candidate["metadata"]["option_label"]
                    == selected_option
                ]

                if len(matches) == 1 and metadata["name"]:
                    selected = matches[0]
                    matching_option = selected["metadata"]["option_label"]

                    if auto_fill:
                        radio = selected["control"]
                        current = get_control_metadata(radio)

                        if (
                            normalize_question(current["question"])
                            == normalize_question(question)
                            and current["connected"]
                            and not current["disabled"]
                            and current["option_label"]
                            == matching_option
                        ):
                            radio.check(timeout=3000)
                            selection_successful = radio.is_checked()

            # CHECKBOXES
            elif metadata["type"] == "checkbox":
                allowed = {
                    "over_18",
                    "willing_to_relocate",
                    "willing_to_travel"
                }

                if (
                    field in allowed
                    and normalize_question(answer) == "yes"
                    and normalize_question(metadata["label"])
                    == normalize_question(question)
                ):
                    matching_option = "Yes"

                    if auto_fill:
                        control.check(timeout=3000)
                        selection_successful = control.is_checked()

            # DROPDOWNS
            elif (
                metadata["tag"] == "select"
                or metadata["role"] == "combobox"
            ):
                if answer is not None:
                    options = extract_dropdown_options(
                        frame, control
                    )

                    matching_option, option_match_type, option_match_reason = (
                        resolve_option_match(
                            question,
                            answer,
                            answer_source,
                            options,
                            field
                        )
                    )

                    if matching_option is not None:

                        if auto_fill:
                            selection_successful = (
                                select_screening_option(
                                    frame,
                                    control,
                                    matching_option
                                )
                            )

            # TEXT AND NUMBER FIELDS
            elif (
                metadata["type"] in [
                    "text", "number", "search"
                ]
                or metadata["tag"] == "textarea"
            ):
                if (
                    answer is not None
                    and not (
                        answer_source == "job_context"
                        and metadata["type"] == "number"
                    )
                ):
                    matching_option = str(answer)

                    if answer_source == "job_context":
                        option_match_type = "direct_text"
                        option_match_reason = "Recorded discovery source"

                    if auto_fill:
                        control.fill(
                            str(answer),
                            timeout=3000
                        )

                        selection_successful = (
                            control.input_value()
                            == str(answer)
                        )

        except Exception as error:
            print(f"Screening error: {error}")

        question_data = {
            "question": question,
            "profile_key": field,
            "answer": answer,
            "answer_source": answer_source,
            "answer_reason": answer_reason,
            "options": options,
            "control_type": control_type,
            "matching_option": matching_option,
            "option_match_type": option_match_type,
            "option_match_reason": option_match_reason,
            "selection_successful": selection_successful
        }

        results.append(question_data)

        print(f"\nQuestion: {question}")
        print(f"Control: {control_type}")
        print(f"Answer: {answer}")
        print(f"Source: {answer_source or 'Manual review'}")
        print(f"Reason: {answer_reason}")

        if options:
            print(f"Options: {options}")

        if option_match_type:
            print(f"Match type: {option_match_type}")

        if option_match_reason:
            print(f"Match reason: {option_match_reason}")

        if selection_successful:
            print("Status: SUCCESSFULLY FILLED")

        elif matching_option is not None:
            print(f"Matching option: {matching_option}")

            if auto_fill:
                print("Status: SELECTION NOT VERIFIED")
            else:
                print("Status: READY TO FILL")

        elif answer is not None:
            print("Status: ANSWER FOUND")
            print("Option match requires review")

        else:
            print("Status: MANUAL REVIEW")

    answered = sum(
        item["answer"] is not None
        for item in results
    )

    ready = sum(
        item["matching_option"] is not None
        for item in results
    )

    filled = sum(
        item["selection_successful"]
        for item in results
    )

    print("\n" + "=" * 60)
    print("SCREENING DETECTION SUMMARY")
    print("=" * 60)

    print(f"Questions detected:  {len(results)}")
    print(f"Answers found:       {answered}")
    print(f"Ready to fill:       {ready}")

    if auto_fill:
        print(f"Successfully filled: {filled}")
        print(f"Manual review:       {len(results) - filled}")
    else:
        print(f"Manual review:       {len(results) - ready}")

    print("=" * 60)

    return results


def fill_screening_questions(
    page,
    profile,
    job_context=None
):
    results = detect_screening_questions(
        page,
        profile,
        auto_fill=True,
        job_context=job_context
    )

    filled = sum(
        item["selection_successful"]
        for item in results
    )

    skipped = len(results) - filled

    return filled, skipped
