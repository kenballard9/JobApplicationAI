from copy import deepcopy

from form_state import create_fingerprint


def radio_signature(field):

    return create_fingerprint({
        "name": field.get("name"),
        "question": field.get("question"),
        "options": sorted(
            option.get("label", "")
            for option in field.get("options", [])
        )
    })


class RadioGroupSafety:

    def __init__(self):

        self._observed = {}
        self._blocked = {}
        self._missing = set()

    def block(self, key, reason):

        if key not in self._blocked:
            self._blocked[key] = reason

    def observe(self, state):

        groups = [
            field for field in state["fields"]
            if field.get("is_radio_group")
        ]

        current_keys = {
            field["key"] for field in groups
        }

        events = []

        # Remember groups that disappear.

        for key in self._observed:

            if key not in current_keys:

                self._missing.add(key)

                self.block(
                    key,
                    "Previously observed group disappeared"
                )

        for field in groups:

            key = field["key"]
            signature = radio_signature(field)

            answered = bool(field.get("answered"))
            selection = field.get("selected_option")

            previous = self._observed.get(key)

            if key in self._missing:

                self.block(
                    key,
                    "Previously removed group reappeared"
                )

            if field.get("requires_manual_review"):

                self.block(
                    key,
                    "Ambiguous or unavailable radio group"
                )

            if answered and not selection:

                self.block(
                    key,
                    "Existing selection could not be identified"
                )

            if previous is not None:

                if previous["signature"] != signature:

                    self.block(
                        key,
                        "Radio group definition changed"
                    )

                if previous["answered"] and not answered:

                    self.block(
                        key,
                        "Previously selected answer was cleared"
                    )

                if (
                    previous["answered"]
                    and answered
                    and previous["selection"] != selection
                ):

                    self.block(
                        key,
                        "Previously selected answer changed"
                    )

            # Preserve every observed answer,
            # including hidden or disabled selections.

            if answered:

                self.block(
                    key,
                    "Existing radio answer is protected"
                )

            self._observed[key] = {
                "signature": signature,
                "answered": answered,
                "selection": selection
            }

            if key in self._blocked:

                events.append({
                    "key": key,
                    "question": field.get("question"),
                    "action": "REVIEW",
                    "reason": self._blocked[key]
                })

        return events

    def is_protected(self, key):

        return key in self._blocked

    def get_reason(self, key):

        return self._blocked.get(key)

    def apply_protection(self, state):

        protected_state = deepcopy(state)

        for field in protected_state["fields"]:

            if not field.get("is_radio_group"):
                continue

            key = field["key"]

            if self.is_protected(key):

                field["actionable"] = False
                field["requires_manual_review"] = True

                reasons = field.setdefault(
                    "review_reasons", []
                )

                reason = self.get_reason(key)

                if reason not in reasons:
                    reasons.append(reason)

        fields = protected_state["fields"]

        protected_state["actionable_count"] = sum(
            field["actionable"] for field in fields
        )

        protected_state["fingerprint"] = (
            create_fingerprint(fields)
        )

        return protected_state

    def get_summary(self):

        return {
            "observed_groups": len(self._observed),
            "protected_groups": len(self._blocked),
            "missing_groups": len(self._missing)
        }
