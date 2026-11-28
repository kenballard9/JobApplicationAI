
import time
import json
import re
import unicodedata


def normalize_question(question):
    """
    Normalize question text to improve matching.
    """
    if not question:
        return ""

    question = unicodedata.normalize("NFKC", question)
    question = question.lower().strip()

    # Normalize abbreviations
    question = re.sub(r"\bu\.s\.a\.?", "usa", question)
    question = re.sub(r"\bu\.s\.?", "us", question)

    # Remove punctuation and required-field markers
    question = re.sub(r"[^\w\s]", " ", question)

    # Remove unnecessary whitespace
    question = re.sub(r"\s+", " ", question)

    return question.strip()


QUESTION_PATTERNS = {

    "authorized_to_work": [
        "are you authorized to work in the united states",
        "are you legally authorized to work in the united states",
        "are you legally eligible to work in the united states",
        "are you authorized to work in the us",
        "are you legally authorized to work in the us",
        "do you have authorization to work in the united states"
    ],

    "requires_sponsorship": [
        "will you require visa sponsorship",
        "do you require visa sponsorship",
        "will you now or in the future require sponsorship",
        "do you now or in the future require sponsorship",
        "will you now or in the future require visa sponsorship",
        "do you now or in the future require visa sponsorship",
        "will you require sponsorship for employment"
    ],

    "willing_to_relocate": [
        "are you willing to relocate",
        "would you be willing to relocate"
    ],

    "willing_to_travel": [
        "are you willing to travel",
        "would you be willing to travel"
    ]
}


def identify_screening_question(question):
    """
    Identify the applicant profile property associated
    with a screening question.
    """
    normalized = normalize_question(question)

    if not normalized:
        return None

    for field, patterns in QUESTION_PATTERNS.items():

        for pattern in patterns:

            if normalize_question(pattern) == normalized:
                return field

    return None


def format_answer(answer):
    """
    Convert Boolean values into application-friendly answers.
    """
    if isinstance(answer, bool):
        return "Yes" if answer else "No"

    return answer


def get_screening_answer(question, profile):
    """
    Retrieve a verified screening answer from the profile.
    """
    screening_answers = profile.get("screening_answers", {})

    normalized = normalize_question(question)

    # Check custom answers first
    custom_answers = screening_answers.get(
        "custom_answers", {}
    )

    for custom_question, answer in custom_answers.items():

        if normalize_question(custom_question) == normalized:
            return format_answer(answer)

    # Check standard screening questions
    field = identify_screening_question(question)

    if field is None:
        return None

    answer = screening_answers.get(field)

    return format_answer(answer)


detected_questions = []


def extract_dropdown_options(page, control):
    """
    Extract options from native and custom dropdowns.
    """

    try:

        tag_name = control.evaluate(
            "element => element.tagName.toLowerCase()"
        )

        role = control.get_attribute("role")

        # Native HTML dropdown
        if tag_name == "select":

            return control.locator("option").all_text_contents()

        # Custom dropdown
        if role == "combobox":

            control.click(timeout=3000)

            try:

                listbox_id = control.get_attribute(
                    "aria-controls"
                )

                if listbox_id:

                    listbox = page.locator(
                        f'[id="{listbox_id}"]'
                    )

                else:

                    listbox = page.locator(
                        '[role="listbox"]:visible'
                    )

                listbox.first.wait_for(
                    state="visible",
                    timeout=3000
                )

                options = listbox.locator(
                    '[role="option"]:visible'
                ).all_text_contents()

                return [
                    option.strip()
                    for option in options
                    if option.strip()
                ]

            finally:

                # Close dropdown without selecting an answer
                page.keyboard.press("Escape")

        return []

    except Exception as error:

        print(f"Option extraction error: {error}")

        return []


def detect_screening_questions(page, profile, auto_fill=False):
    """
    Detect screening questions, retrieve verified answers,
    extract dropdown options, and optionally select answers.
    """

    if page.is_closed():
        print("ERROR: Application page is closed.")
        return []

    detected_questions = []
    seen_questions = set()

    excluded_fields = {
        "country",
        "location city",
        "city",
        "state",
        "zip code",
        "postal code",
        "phone country code"
    }

    controls = page.locator(
        'select, [role="combobox"], '
        'input[type="radio"], input[type="checkbox"]'
    )

    print("\n" + "=" * 60)
    print("SCREENING QUESTION DETECTION - V3")
    print("=" * 60)

    for index in range(controls.count()):

        control = controls.nth(index)

        try:

            if not control.is_visible():
                continue

            question = control.evaluate("""
                element => {

                    const labelledBy =
                        element.getAttribute('aria-labelledby');

                    if (labelledBy) {

                        const text = labelledBy
                            .split(/\\s+/)
                            .map(id => document.getElementById(id))
                            .filter(Boolean)
                            .map(label => label.textContent.trim())
                            .join(' ');

                        if (text) return text;
                    }

                    const fieldset =
                        element.closest('fieldset');

                    if (fieldset) {

                        const legend =
                            fieldset.querySelector('legend');

                        if (legend) {
                            return legend.textContent.trim();
                        }
                    }

                    if (
                        element.labels &&
                        element.labels.length
                    ) {

                        return Array.from(element.labels)
                            .map(label => label.textContent.trim())
                            .join(' ');
                    }

                    const ariaLabel =
                        element.getAttribute('aria-label');

                    return ariaLabel || '';
                }
            """)

            if not question:
                continue

            normalized = normalize_question(question)

            # Exclude contact information
            if normalized in excluded_fields:
                continue

            # Prevent duplicate questions
            if normalized in seen_questions:
                continue

            seen_questions.add(normalized)

            # Retrieve verified applicant answer
            answer = get_screening_answer(
                question,
                profile
            )

            # Determine control type
            control_type = (
                control.get_attribute("role")
                or control.get_attribute("type")
                or control.evaluate(
                    "element => element.tagName.toLowerCase()"
                )
            )

            options = []

            # Extract available dropdown options
            if (
                answer is not None
                and control_type in ["combobox", "select"]
            ):

                options = extract_dropdown_options(
                    page,
                    control
                )

            # Identify exact matching option
            matching_option = None

            if answer is not None:

                matching_options = [
                    option for option in options
                    if option.strip().casefold()
                    == str(answer).strip().casefold()
                ]

                if len(matching_options) == 1:
                    matching_option = matching_options[0]

            # Automatically select verified answer
            selection_successful = False

            if auto_fill and matching_option is not None:

                selection_successful = select_screening_option(
                    page,
                    control,
                    matching_option
                )

            # Store question results
            question_data = {
                "question": question,
                "answer": answer,
                "options": options,
                "control_type": control_type,
                "matching_option": matching_option,
                "selection_successful": selection_successful
            }

            detected_questions.append(question_data)

            # Display question information
            print(f"\nQuestion: {question}")
            print(f"Control: {control_type}")
            print(f"Answer: {answer}")

            if options:
                print(f"Options: {options}")

            if matching_option is not None:

                print(f"Matching option: {matching_option}")

                if auto_fill:

                    if selection_successful:
                        print("Status: SUCCESSFULLY FILLED")

                    else:
                        print("Status: SELECTION NOT VERIFIED")

                else:
                    print("Status: READY TO FILL")

            elif answer is not None:

                print("Status: ANSWER FOUND")
                print("Option match requires review")

            else:

                print("Status: MANUAL REVIEW")

        except Exception as error:

            print(f"Detection error: {error}")

    # Calculate summary statistics
    answered = sum(
        question["answer"] is not None
        for question in detected_questions
    )

    ready = sum(
        question["matching_option"] is not None
        for question in detected_questions
    )

    filled = sum(
        question["selection_successful"]
        for question in detected_questions
    )

    # Display summary
    print("\n" + "=" * 60)
    print("SCREENING DETECTION SUMMARY")
    print("=" * 60)

    print(f"Questions detected:  {len(detected_questions)}")
    print(f"Answers found:       {answered}")
    print(f"Ready to fill:       {ready}")

    if auto_fill:

        print(f"Successfully filled: {filled}")
        print(f"Unverified selections: {ready - filled}")
        print(f"Total requiring review: {len(detected_questions) - filled}")

    else:

        print(f"Manual review:       {len(detected_questions) - ready}")

    print("=" * 60)

    return detected_questions


def select_screening_option(page, control, answer):
    """
    Select an exact matching screening dropdown option
    and verify that the selection was successful.
    """

    if answer is None:
        return False

    expected = str(answer).strip().casefold()

    try:

        tag_name = control.evaluate(
            "element => element.tagName.toLowerCase()"
        )

        role = control.get_attribute("role")

        # Native HTML dropdown
        if tag_name == "select":

            options = control.locator("option").all()

            matches = [
                option for option in options
                if option.inner_text().strip().casefold()
                == expected
                and option.is_enabled()
            ]

            if len(matches) != 1:
                return False

            label = matches[0].inner_text()

            control.select_option(label=label)

            selected = control.locator(
                "option:checked"
            ).inner_text()

            return selected.strip().casefold() == expected

        # Custom dropdown
        if role == "combobox":

            control.click(timeout=3000)

            listbox_id = control.get_attribute(
                "aria-controls"
            )

            if listbox_id:

                listbox = page.locator(
                    f'[id="{listbox_id}"]'
                )

            else:

                listbox = page.locator(
                    '[role="listbox"]:visible'
                )

            listbox.wait_for(
                state="visible",
                timeout=3000
            )

            options = listbox.locator(
                '[role="option"]:visible'
            ).all()

            matches = [
                option for option in options
                if option.inner_text().strip().casefold()
                == expected
                and option.get_attribute("aria-disabled")
                != "true"
            ]

            # Never select an ambiguous answer
            if len(matches) != 1:

                page.keyboard.press("Escape")
                return False

            matches[0].click(timeout=3000)

            # Verify selected value
            try:

                selected_value = control.input_value(
                    timeout=1000
                )

                if selected_value.strip().casefold() == expected:
                    return True

            except Exception:
                pass

            # Check React-style custom dropdown display
            selected_labels = control.locator(
                "xpath=ancestor::div["
                "contains(@class, 'control')][1]"
            ).locator(
                '[class*="singleValue"]'
            )

            if selected_labels.count() == 1:

                selected_text = selected_labels.inner_text(
                    timeout=3000
                )

                return (
                    selected_text.strip().casefold()
                    == expected
                )

            print("Selection made but could not be verified.")

            return False

        return False

    except Exception as error:

        print(f"Screening selection error: {error}")

        try:
            page.keyboard.press("Escape")
        except Exception:
            pass

        return False

    import re


# ==============================================
# SCREENING QUESTION PATTERNS
# ==============================================
QUESTION_PATTERNS = {

    "work_authorization": [
        r"authorized to work",
        r"authorised to work",
        r"legally eligible to work",
        r"legally permitted to work"
    ],

    "requires_sponsorship": [
        r"require.*sponsorship",
        r"need.*sponsorship",
        r"require.*work visa",
        r"need.*work visa"
    ],

    "willing_to_relocate": [
        r"willing to relocate",
        r"open to relocation",
        r"willing to consider relocation"
    ],

    "willing_to_travel": [
        r"willing to travel",
        r"open to travel",
        r"able to travel"
    ],

    "work_arrangement": [
        r"preferred work arrangement",
        r"preferred work environment",
        r"work location preference",
        r"preferred work model"
    ],

    "employment_type": [
        r"preferred employment type",
        r"type of employment.*seeking",
        r"employment preference"
    ],

    "notice_period": [
        r"notice period",
        r"when can you start",
        r"available to start",
        r"earliest start date"
    ],

    "background_check": [
        r"willing.*background check",
        r"willing.*background screening"
    ],

    "drug_screening": [
        r"willing.*drug test",
        r"willing.*drug screening",
        r"willing.*drug screen"
    ],

    "over_18": [
        r"at least 18",
        r"18 years of age or older",
        r"18 years old or older",
        r"over the age of 18"
    ],

    "desired_salary": [
        r"salary expectations",
        r"desired salary",
        r"expected salary",
        r"annual salary expectation",
        r"desired annual compensation"
    ],

    "bi_years_of_experience": [
        r"years.*experience.*business intelligence",
        r"years.*business intelligence.*experience",
        r"years.*experience.*\bbi\b"
    ],

    "time_zone": [
        r"time zone",
        r"timezone"
    ]
}


# ==============================================
# QUESTIONS REQUIRING MANUAL REVIEW
# ==============================================

REVIEW_PATTERNS = [
    r"race",
    r"ethnicity",
    r"gender",
    r"disability",
    r"veteran",
    r"sexual orientation",
    r"criminal history",
    r"citizenship",
    r"security clearance",
    r"certify",
    r"attest",
    r"privacy policy",
    r"terms and conditions",
    r"consent",
    r"signature",
    r"acknowledge",
    r"i agree"
]


# ==============================================
# NORMALIZE TEXT
# ==============================================

def normalize_text(value):

    value = str(value or "").lower()

    value = value.replace("’", "'")
    value = value.replace("–", "-")
    value = value.replace("—", "-")

    value = re.sub(r"\s+", " ", value)

    return value.strip(" *?:")


# ==============================================
# IDENTIFY SCREENING QUESTIONS
# ==============================================

def identify_question(question):

    question = normalize_text(question)

    if not question:
        return None

    for pattern in REVIEW_PATTERNS:

        if re.search(pattern, question):
            return None

    # Avoid questions containing multiple conditions,
    # numerical thresholds or negative wording.

    if re.search(
        r"\b(not|never|unless|except)\b",
        question
    ):
        return None

    matches = []

    for profile_key, patterns in QUESTION_PATTERNS.items():

        for pattern in patterns:

            if re.search(pattern, question):

                matches.append(profile_key)
                break

    if len(matches) != 1:
        return None

    profile_key = matches[0]

    # Work authorization must refer to the USA.

    if profile_key == "work_authorization":

        if not re.search(
            r"united states|\bu\.?s\.?a?\.?\b",
            question
        ):
            return None

    # Do not answer specific travel requirements
    # using a general willingness-to-travel answer.

    if profile_key == "willing_to_travel":

        if re.search(
            r"\d|international|overnight",
            question
        ):
            return None

    # Do not interpret hourly salary as annual salary.

    if profile_key == "desired_salary":

        if re.search(
            r"hourly|per hour|monthly|weekly",
            question
        ):
            return None

    # Avoid converting years of experience into
    # an answer to a threshold-based question.

    if profile_key == "bi_years_of_experience":

        if re.search(
            r"\d|at least|minimum|more than",
            question
        ):
            return None

    return profile_key


# ==============================================
# EXTRACT CONTROL METADATA
# ==============================================

def get_control_metadata(element):

    return element.evaluate("""
        el => {

            const clean = value =>
                (value || "")
                    .replace(/\\s+/g, " ")
                    .trim();

            const associatedLabel = clean(
                Array.from(el.labels || [])
                    .map(label => label.innerText)
                    .join(" ")
            );

            const labelledBy = clean(
                (el.getAttribute("aria-labelledby") || "")
                    .split(/\\s+/)
                    .filter(Boolean)
                    .map(id => {
                        const node =
                            document.getElementById(id);

                        return node ? node.innerText : "";
                    })
                    .join(" ")
            );

            const ariaLabel = clean(
                el.getAttribute("aria-label")
            );

            const fieldset = el.closest("fieldset");

            const legend = fieldset
                ? fieldset.querySelector("legend")
                : null;

            const group = el.closest(
                '[role="radiogroup"], [role="group"]'
            );

            let groupLabel = "";

            if (group) {

                groupLabel = clean(
                    group.getAttribute("aria-label")
                );

                if (!groupLabel) {

                    groupLabel = clean(
                        (group.getAttribute(
                            "aria-labelledby"
                        ) || "")
                        .split(/\\s+/)
                        .filter(Boolean)
                        .map(id => {
                            const node =
                                document.getElementById(id);

                            return node
                                ? node.innerText
                                : "";
                        })
                        .join(" ")
                    );
                }
            }

            const tag = el.tagName.toLowerCase();
            const type = el.type || "";
            const role = el.getAttribute("role") || "";

            let question = (
                associatedLabel ||
                labelledBy ||
                ariaLabel
            );

            if (type === "radio" || type === "checkbox") {

                question = (
                    (legend ? clean(legend.innerText) : "") ||
                    groupLabel ||
                    question
                );
            }

            return {
                id: el.id || "",
                name: el.name || "",
                tag: tag,
                type: type,
                role: role,
                label: associatedLabel,
                question: question,
                option_label: associatedLabel || ariaLabel,
                value: el.value || "",
                disabled: Boolean(el.disabled),
                readonly: Boolean(el.readOnly),
                connected: el.isConnected,
                checked: Boolean(el.checked),
                required: Boolean(el.required),
                aria_controls:
                    el.getAttribute("aria-controls") || "",
                aria_owns:
                    el.getAttribute("aria-owns") || "",
                aria_autocomplete:
                    el.getAttribute("aria-autocomplete") || ""
            };
        }
    """)


# ==============================================
# BUILD STABLE LOCATOR
# ==============================================

def get_stable_locator(frame, element, metadata):

    if metadata["id"]:

        candidate = frame.locator(
            "[id=" +
            json.dumps(metadata["id"]) +
            "]"
        )

        if candidate.count() == 1:
            return candidate

    if metadata["name"]:

        selector = (
            metadata["tag"] +
            "[name=" +
            json.dumps(metadata["name"]) +
            "]"
        )

        candidate = frame.locator(selector)

        if candidate.count() == 1:
            return candidate

    if metadata["label"]:

        candidate = frame.get_by_label(
            metadata["label"],
            exact=True
        )

        if candidate.count() == 1:
            return candidate

    return element


# ==============================================
# MATCH ANSWERS TO AVAILABLE OPTIONS
# ==============================================

def answer_matches(option, answer):

    option = normalize_text(option)
    answer = normalize_text(answer)

    if option == answer:
        return True

    aliases = {

        "full-time": [
            "full time",
            "full-time employment"
        ],

        "remote": [
            "fully remote",
            "100% remote",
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
            "eastern time (us & canada)",
            "eastern time (us and canada)",
            "us eastern time",
            "america/new_york",
            "et"
        ]
    }

    return option in aliases.get(answer, [])


# ==============================================
# EXTRACT STANDARD DROPDOWN OPTIONS
# ==============================================

def extract_dropdown_options(element):

    return element.evaluate("""
        el => Array.from(el.options || [])
            .filter(option =>
                !option.disabled &&
                option.value !== ""
            )
            .map(option => ({
                text: option.text.trim(),
                value: option.value
            }))
    """)


# ==============================================
# FILL STANDARD DROPDOWN
# ==============================================

def fill_standard_dropdown(element, answer):

    options = extract_dropdown_options(element)

    matches = [
        option for option in options
        if answer_matches(
            option["text"],
            answer
        )
    ]

    if len(matches) != 1:
        return False

    selected = matches[0]

    element.select_option(
        value=selected["value"],
        timeout=5000
    )

    actual_value = element.input_value()

    return actual_value == selected["value"]


# ==============================================
# EXTRACT CUSTOM DROPDOWN OPTIONS
# ==============================================

def extract_custom_options(element):

    return element.evaluate("""
        el => {

            const ids = [
                el.getAttribute("aria-controls"),
                el.getAttribute("aria-owns")
            ]
            .filter(Boolean)
            .join(" ")
            .split(/\\s+/)
            .filter(Boolean);

            const results = [];

            for (const id of ids) {

                const container =
                    document.getElementById(id);

                if (!container) continue;

                for (const option of
                    container.querySelectorAll(
                        '[role="option"]'
                    )) {

                    if (
                        option.id &&
                        option.getClientRects().length &&
                        option.getAttribute(
                            "aria-disabled"
                        ) !== "true"
                    ) {

                        results.push({
                            id: option.id,
                            text: option.innerText.trim()
                        });
                    }
                }
            }

            return results;
        }
    """)


# ==============================================
# FILL CUSTOM DROPDOWN
# ==============================================

def fill_screening_dropdown(
    frame,
    element,
    answer
):

    element.scroll_into_view_if_needed(
        timeout=5000
    )

    element.click(timeout=5000)

    editable = element.evaluate("""
        el => (
            el.tagName === "INPUT" &&
            !el.readOnly &&
            !el.disabled
        )
    """)

    if editable:

        element.fill(
            str(answer),
            timeout=5000
        )

    deadline = time.monotonic() + 5

    while time.monotonic() < deadline:

        options = extract_custom_options(element)

        matches = [
            option for option in options
            if answer_matches(
                option["text"],
                answer
            )
        ]

        if len(matches) == 1:

            selected = matches[0]

            candidate = frame.locator(
                "[id=" +
                json.dumps(selected["id"]) +
                "]"
            )

            if candidate.count() != 1:
                return False

            if not candidate.is_visible():
                return False

            candidate.click(timeout=5000)

            time.sleep(0.3)

            # Verify the selected value where the
            # component exposes it.

            actual = element.evaluate("""
                el => ({
                    value: el.value || "",
                    text: el.innerText || "",
                    aria_value:
                        el.getAttribute("aria-valuetext") || "",
                    expanded:
                        el.getAttribute("aria-expanded") || ""
                })
            """)

            displayed_values = [
                actual["value"],
                actual["text"],
                actual["aria_value"]
            ]

            if any(
                answer_matches(value, answer)
                for value in displayed_values
            ) and actual["expanded"] != "true":

                return True

            print(
                "OPTION CLICKED BUT SELECTION "
                "COULD NOT BE VERIFIED"
            )

            return False

        time.sleep(0.25)

    element.press("Escape", timeout=2000)

    return False


# ==============================================
# DETECT SCREENING QUESTIONS
# ==============================================

def detect_screening_questions(page, profile):

    answers = profile.get(
        "screening_answers",
        {}
    )

    detected_questions = []

    for frame in page.frames:

        controls = frame.locator(
            "input, select, textarea, "
            "[role='combobox']"
        ).element_handles()

        for element in controls:

            try:

                if not element.is_visible():
                    continue

                metadata = get_control_metadata(
                    element
                )

                if metadata["disabled"]:
                    continue

                if metadata["readonly"]:
                    continue

                if metadata["type"] in [
                    "hidden",
                    "submit",
                    "button",
                    "reset",
                    "file",
                    "password"
                ]:
                    continue

                question = metadata["question"]

                if not question:
                    continue

                profile_key = identify_question(
                    question
                )

                answer = answers.get(profile_key)

                stable_element = get_stable_locator(
                    frame,
                    element,
                    metadata
                )

                detected_questions.append({

                    "frame": frame,
                    "element": stable_element,
                    "metadata": metadata,
                    "question": question,
                    "profile_key": profile_key,
                    "answer": answer
                })

            except Exception as error:

                print(
                    "SCREENING DETECTION ERROR: "
                    f"{error}"
                )

    return detected_questions


# ==============================================
# FILL SCREENING QUESTIONS
# ==============================================

def fill_screening_questions(page, profile):

    questions = detect_screening_questions(
        page,
        profile
    )

    filled = 0
    skipped = 0

    processed_radio_groups = set()

    print("\n" + "=" * 60)
    print("SCREENING QUESTION PROCESSING")
    print("=" * 60)

    for item in questions:

        element = item["element"]
        frame = item["frame"]
        metadata = item["metadata"]

        question = item["question"]
        profile_key = item["profile_key"]
        answer = item["answer"]

        if not profile_key or answer is None:
            continue

        print(f"\nQuestion: {question}")
        print(f"Profile key: {profile_key}")
        print(f"Answer: {answer}")

        try:

            live_metadata = get_control_metadata(
                element
            )

            if not live_metadata["connected"]:

                print("SKIPPED: Detached element")
                skipped += 1
                continue

            if identify_question(
                live_metadata["question"]
            ) != profile_key:

                print("SKIPPED: Question changed")
                skipped += 1
                continue

            success = False

            # ==================================
            # RADIO BUTTONS
            # ==================================

            if metadata["type"] == "radio":

                group_name = metadata["name"]

                if not group_name:

                    print("MANUAL REVIEW: Unnamed radio group")
                    skipped += 1
                    continue

                group_key = (
                    id(frame),
                    group_name
                )

                if group_key in processed_radio_groups:
                    continue

                processed_radio_groups.add(group_key)

                radio_group = [
                    candidate
                    for candidate in questions
                    if candidate["frame"] == frame
                    and candidate["metadata"]["type"] == "radio"
                    and candidate["metadata"]["name"] == group_name
                    and candidate["profile_key"] == profile_key
                ]

                matches = [
                    candidate
                    for candidate in radio_group
                    if answer_matches(
                        candidate["metadata"]["option_label"],
                        answer
                    )
                ]

                if len(matches) == 1:

                    radio = matches[0]["element"]

                    current_radio = get_control_metadata(
                        radio
                    )

                    if (
                        identify_question(
                            current_radio["question"]
                        ) == profile_key
                        and answer_matches(
                            current_radio["option_label"],
                            answer
                        )
                    ):

                        radio.check(timeout=5000)
                        success = radio.is_checked()

            # ==================================
            # CHECKBOXES
            # ==================================

            elif metadata["type"] == "checkbox":

                # Only process explicit, individual
                # willingness questions.

                allowed_checkbox_keys = [
                    "willing_to_relocate",
                    "willing_to_travel",
                    "work_authorization",
                    "over_18"
                ]

                if (
                    profile_key in allowed_checkbox_keys
                    and normalize_text(
                        metadata["label"]
                    ) == normalize_text(question)
                    and normalize_text(answer) == "yes"
                ):

                    element.check(timeout=5000)
                    success = element.is_checked()

                else:

                    print("MANUAL REVIEW: Checkbox")
                    skipped += 1
                    continue

            # ==================================
            # STANDARD DROPDOWNS
            # ==================================

            elif metadata["tag"] == "select":

                success = fill_standard_dropdown(
                    element,
                    answer
                )

            # ==================================
            # CUSTOM DROPDOWNS
            # ==================================

            elif (
                metadata["role"] == "combobox"
                or metadata["aria_autocomplete"]
                in ["list", "both"]
            ):

                success = fill_screening_dropdown(
                    frame,
                    element,
                    answer
                )

            # ==================================
            # TEXT BOXES
            # ==================================

            elif (
                metadata["type"] in [
                    "text",
                    "number",
                    "search"
                ]
                or metadata["tag"] == "textarea"
            ):

                element.fill(
                    str(answer),
                    timeout=5000
                )

                actual_value = element.input_value()

                success = (
                    normalize_text(actual_value)
                    == normalize_text(answer)
                )

            # ==================================
            # RECORD RESULT
            # ==================================

            if success:

                print("SCREENING ANSWER FILLED")
                filled += 1

            else:

                print(
                    "MANUAL REVIEW: "
                    "Unable to verify answer"
                )

                skipped += 1

        except Exception as error:

            print(
                f"SCREENING ERROR: "
                f"{question} - {error}"
            )

            skipped += 1

    print("\n" + "=" * 60)
    print("SCREENING SUMMARY")
    print("=" * 60)

    print(f"Answers filled:  {filled}")
    print(f"Answers skipped: {skipped}")

    return filled, skipped
