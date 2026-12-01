from copy import deepcopy

from form_state import create_fingerprint


DEFAULT_MAX_ATTEMPTS = 100

VALID_OUTCOMES = {
    "ANSWER_FOUND",
    "PRESERVED",
    "SKIPPED",
    "FILLED",
    "FAILED",
    "MANUAL_REVIEW",
    "NO_ANSWER"
}


def field_signature(field):

    return create_fingerprint({
        "question": field.get("question", ""),
        "tag": field.get("tag", ""),
        "type": field.get("type", ""),
        "role": field.get("role", ""),
        "options": field.get("options", []),
        "option_label": field.get("option_label", "")
    })


class ProcessingHistory:

    def __init__(
        self,
        max_attempts=DEFAULT_MAX_ATTEMPTS
    ):

        if (
            type(max_attempts) is not int
            or max_attempts < 1
        ):

            raise ValueError(
                "max_attempts must be a positive integer"
            )

        self.max_attempts = max_attempts
        self.total_attempts = 0

        self._records = {}
        self._blocked = {}

    def decision(self, action, reason):

        return {
            "action": action,
            "allowed": action == "PROCESS",
            "reason": reason
        }

    def block_field(self, key, reason):

        self._blocked[key] = reason

    def can_process(self, field):

        key = field.get("key")

        if not isinstance(key, str) or not key.strip():

            return self.decision(
                "REVIEW",
                "Missing field identity"
            )

        if not field.get("actionable"):

            return self.decision(
                "SKIP",
                "Field is not actionable"
            )

        if key in self._blocked:

            return self.decision(
                "REVIEW",
                self._blocked[key]
            )

        record = self._records.get(key)

        if record is not None:

            if (
                record["signature"]
                != field_signature(field)
            ):

                return self.decision(
                    "REVIEW",
                    "Previously processed field changed"
                )

            if record["status"] == "IN_PROGRESS":

                return self.decision(
                    "SKIP",
                    "Processing already reserved"
                )

            if (
                record["status"] == "FILLED"
                and not field.get("answered")
            ):

                return self.decision(
                    "REVIEW",
                    "Previously filled answer was cleared"
                )

            if field.get("answered"):

                return self.decision(
                    "PRESERVE",
                    "Field already contains an answer"
                )

            return self.decision(
                "SKIP",
                "Automatic attempt already completed"
            )

        if field.get("answered"):

            return self.decision(
                "PRESERVE",
                "Field already contains an answer"
            )

        if self.total_attempts >= self.max_attempts:

            return self.decision(
                "LIMIT_REACHED",
                "Application processing limit reached"
            )

        return self.decision(
            "PROCESS",
            "New unanswered actionable field"
        )

    def reserve_attempt(self, field):

        result = self.can_process(field)

        if not result["allowed"]:
            return result

        key = field["key"]

        self._records[key] = {
            "key": key,
            "signature": field_signature(field),
            "status": "IN_PROGRESS",
            "attempts": 1
        }

        self.total_attempts += 1

        return result

    def record_outcome(self, key, outcome):

        if outcome not in VALID_OUTCOMES:

            raise ValueError(
                "Invalid processing outcome"
            )

        record = self._records.get(key)

        if record is None:

            raise ValueError(
                "Field has no reserved attempt"
            )

        if record["status"] != "IN_PROGRESS":

            raise ValueError(
                "Processing attempt already completed"
            )

        record["status"] = outcome

    def apply_events(self, events):

        for event in events:

            key = event.get("key")

            if not key:
                continue

            if event.get("action") == "REVIEW":

                self.block_field(
                    key,
                    event.get("reason")
                    or "Conditional review required"
                )

            elif event.get("action") == "PRESERVE":

                # Remember existing answers so they
                # cannot be automatically replaced later.

                if key not in self._records:

                    self.block_field(
                        key,
                        "Previously answered field"
                    )

    def build_queue(self, state):

        queue = []
        seen = set()

        for field in state["fields"]:

            key = field.get("key")

            if key in seen:
                continue

            seen.add(key)

            result = self.can_process(field)

            if result["allowed"]:

                queue.append(
                    deepcopy(field)
                )

            elif result["action"] == "PRESERVE":

                if key not in self._records:

                    self.block_field(
                        key,
                        "Previously answered field"
                    )

            elif result["action"] == "REVIEW":

                if key:

                    self.block_field(
                        key,
                        result["reason"]
                    )

        remaining = max(
            0,
            self.max_attempts - self.total_attempts
        )

        return queue[:remaining]

    def get_record(self, key):

        return deepcopy(
            self._records.get(key)
        )

    def get_summary(self):

        counts = {
            "IN_PROGRESS": 0,
            "ANSWER_FOUND": 0,
            "PRESERVED": 0,
            "SKIPPED": 0,
            "FILLED": 0,
            "FAILED": 0,
            "MANUAL_REVIEW": 0,
            "NO_ANSWER": 0
        }

        for record in self._records.values():

            counts[record["status"]] += 1

        return {
            "total_attempts": self.total_attempts,
            "maximum_attempts": self.max_attempts,
            "remaining_attempts": max(
                0,
                self.max_attempts - self.total_attempts
            ),
            "tracked_fields": len(self._records),
            "blocked_fields": len(self._blocked),
            "outcomes": counts,
            "limit_reached": (
                self.total_attempts >= self.max_attempts
            )
        }
