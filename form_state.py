import json
import hashlib

from collections import Counter


CONTROL_SELECTOR = (
    "input, select, textarea, "
    "[role='combobox']"
)


EXCLUDED_TYPES = {
    "hidden",
    "submit",
    "button",
    "reset",
    "password",
    "file",
    "image"
}


def capture_form_state(page):

    if page.is_closed():
        raise RuntimeError("Browser page is closed")

    controls = page.main_frame.locator(
        CONTROL_SELECTOR
    ).evaluate_all("""
        elements => {

            const clean = value =>
                String(value || "")
                    .replace(/\\s+/g, " ")
                    .trim();

            const referencedLabel = element =>
                clean(
                    (element.getAttribute(
                        "aria-labelledby"
                    ) || "")
                    .split(/\\s+/)
                    .filter(Boolean)
                    .map(id => document.getElementById(id))
                    .filter(Boolean)
                    .map(node => node.innerText)
                    .join(" ")
                );

            return elements.map(element => {

                const tag = element.tagName.toLowerCase();
                const type = element.type || "";
                const role = element.getAttribute("role") || "";

                const labels = clean(
                    Array.from(element.labels || [])
                        .map(label => label.innerText)
                        .join(" ")
                );

                const fieldset = element.closest("fieldset");

                const legend = fieldset
                    ? fieldset.querySelector("legend")
                    : null;

                const group = element.closest(
                    '[role="radiogroup"], [role="group"]'
                );

                let question =
                    referencedLabel(element) ||
                    labels ||
                    element.getAttribute("aria-label") ||
                    "";

                if (type === "radio" || type === "checkbox") {

                    question =
                        (legend ? clean(legend.innerText) : "") ||
                        (group
                            ? referencedLabel(group) ||
                              group.getAttribute("aria-label")
                            : "") ||
                        question;
                }

                const style = window.getComputedStyle(element);

                const visible =
                    element.isConnected &&
                    element.getClientRects().length > 0 &&
                    style.visibility !== "hidden" &&
                    style.visibility !== "collapse" &&
                    style.display !== "none";

                const disabled =
                    element.matches(":disabled") ||
                    element.getAttribute("aria-disabled") === "true";

                const readonly =
                    Boolean(element.readOnly) ||
                    element.getAttribute("aria-readonly") === "true";

                const required =
                    Boolean(element.required) ||
                    element.getAttribute("aria-required") === "true";

                let answered = false;

                if (type === "radio" || type === "checkbox") {

                    answered = Boolean(element.checked);

                } else if (tag === "select") {

                    answered = Array.from(
                        element.selectedOptions
                    ).some(option =>
                        option.value !== "" &&
                        !option.matches(":disabled")
                    );

                } else if (role === "combobox") {

                    const parent = element.closest(
                        'div[class*="control"]'
                    );

                    const dropdownSelections = parent
                        ? Array.from(parent.querySelectorAll(
                            '[class*="singleValue"], [class*="multiValue"]'
                        )).filter(node =>
                            node.getClientRects().length > 0 &&
                            getComputedStyle(node).visibility === "visible"
                        ).map(node => clean(node.innerText))
                        : [];

                    answered = Boolean(
                        clean(element.value) ||
                        clean(element.innerText) ||
                        dropdownSelections.some(Boolean)
                    );

                } else {

                    answered = Boolean(
                        clean(element.value)
                    );
                }

                const options = tag === "select"
                    ? Array.from(element.options).map(option => ({
                        label: clean(option.text),
                        disabled: option.matches(":disabled"),
                        placeholder: option.value === ""
                    }))
                    : [];

                return {

                    id: element.id || "",
                    name: element.name || "",
                    tag: tag,
                    type: type,
                    role: role,

                    question: clean(question),

                    label: labels,

                    aria_label: clean(
                        element.getAttribute("aria-label")
                    ),

                    placeholder: clean(
                        element.getAttribute("placeholder")
                    ),

                    autocomplete: clean(
                        element.getAttribute("autocomplete")
                    ),

                    option_label:
                        type === "radio" ||
                        type === "checkbox"
                            ? labels
                            : "",

                    form_index: Array.from(
                        document.forms
                    ).indexOf(element.form),

                    visible: visible,
                    disabled: disabled,
                    readonly: readonly,
                    required: required,
                    answered: answered,
                    options: options
                };
            });
        }
    """)

    controls = [
        control
        for control in controls
        if control["type"] not in EXCLUDED_TYPES
    ]

    identities = Counter()
    fields = []

    for control in controls:

        identity = create_field_identity(control)

        identities[identity] += 1

        field = dict(control)

        field["key"] = (
            identity + ":" +
            str(identities[identity])
        )

        field["actionable"] = (
            field["visible"]
            and not field["disabled"]
            and not field["readonly"]
        )

        fields.append(field)

    return {
        "fields": fields,
        "field_count": len(fields),
        "visible_count": sum(
            field["visible"] for field in fields
        ),
        "actionable_count": sum(
            field["actionable"] for field in fields
        ),
        "answered_count": sum(
            field["answered"] for field in fields
        ),
        "fingerprint": create_fingerprint(fields)
    }


def create_field_identity(field):

    identity = {
        "form_index": field["form_index"],
        "tag": field["tag"],
        "type": field["type"]
    }

    if field["id"]:

        identity["id"] = field["id"]

    elif field["name"]:

        identity["name"] = field["name"]

    else:

        identity["question"] = field["question"]

    if field["type"] in ("radio", "checkbox"):

        identity["option_label"] = field["option_label"]

    return create_fingerprint(identity)


def create_fingerprint(data):

    serialized = json.dumps(
        data,
        sort_keys=True,
        ensure_ascii=False,
        separators=(",", ":")
    )

    return hashlib.sha256(
        serialized.encode("utf-8")
    ).hexdigest()


def compare_form_states(previous, current):

    previous_fields = {
        field["key"]: field
        for field in previous["fields"]
    }

    current_fields = {
        field["key"]: field
        for field in current["fields"]
    }

    added = [
        field
        for key, field in current_fields.items()
        if key not in previous_fields
    ]

    removed = [
        field
        for key, field in previous_fields.items()
        if key not in current_fields
    ]

    changed = []

    tracked_properties = (
        "question",
        "role",
        "visible",
        "disabled",
        "readonly",
        "required",
        "answered",
        "options",
        "actionable"
    )

    for key, current_field in current_fields.items():

        previous_field = previous_fields.get(key)

        if previous_field is None:
            continue

        differences = {}

        for property_name in tracked_properties:

            old_value = previous_field[property_name]
            new_value = current_field[property_name]

            if old_value != new_value:

                differences[property_name] = {
                    "before": old_value,
                    "after": new_value
                }

        if differences:

            changed.append({
                "key": key,
                "question": current_field["question"],
                "changes": differences
            })

    return {
        "has_changed": bool(
            added or removed or changed
        ),
        "added": added,
        "removed": removed,
        "changed": changed,
        "added_count": len(added),
        "removed_count": len(removed),
        "changed_count": len(changed)
    }


def get_actionable_fields(state):

    return [
        field
        for field in state["fields"]
        if field["actionable"]
    ]


def get_unanswered_fields(state):

    return [
        field
        for field in state["fields"]
        if field["actionable"]
        and not field["answered"]
    ]


def get_required_unanswered_fields(state):

    return [
        field
        for field in get_unanswered_fields(state)
        if field["required"]
    ]
