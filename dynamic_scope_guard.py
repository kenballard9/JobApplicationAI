from application_scope import identify_application_scope
from form_identity_guard import FormIdentityGuard
from radio_group_handler import capture_logical_form_state
from form_state import create_fingerprint


class DynamicScopeGuard:

    def __init__(self, page):

        self.page = page
        self.identity_guard = FormIdentityGuard(page)

        self.known_keys = set()
        self.active_keys = set()
        self.removed_keys = set()

        self.invalidated = False
        self.reason = None

        self.refresh()


    def invalidate(self, reason):

        if not self.invalidated:

            self.invalidated = True
            self.reason = reason

        return self.get_status()


    def get_status(self):

        valid = (
            not self.invalidated
            and self.identity_guard.get_status()["valid"]
        )

        return {
            "valid": valid,
            "processing_allowed": valid,
            "form_index": self.identity_guard.form_index,
            "known_field_count": len(self.known_keys),
            "active_field_count": len(self.active_keys),
            "removed_field_count": len(self.removed_keys),
            "reason": self.reason
        }


    def refresh(self):

        if self.invalidated:
            return self.get_status()

        try:

            identity = self.identity_guard.verify()

            if not identity["valid"]:
                return self.invalidate(identity["reason"])

            state = capture_logical_form_state(self.page)

            scope = identify_application_scope(
                state["fields"]
            )

            if not scope["verified"]:
                return self.invalidate(scope["reason"])

            if (
                scope["form_index"]
                != self.identity_guard.form_index
            ):

                return self.invalidate(
                    "Application form scope changed"
                )

            current_keys = set(scope["field_keys"])

            newly_removed = (
                self.active_keys - current_keys
            )

            historical_removed = (
                self.removed_keys | newly_removed
            )

            reappeared = (
                current_keys & historical_removed
            )

            if reappeared:

                return self.invalidate(
                    "Previously removed application field reappeared"
                )

            identity = self.identity_guard.verify()

            if not identity["valid"]:
                return self.invalidate(identity["reason"])

            self.removed_keys = historical_removed
            self.known_keys.update(current_keys)
            self.active_keys = current_keys

            self.reason = "Dynamic application scope verified"

            return self.get_status()

        except Exception:

            return self.invalidate(
                "Unable to refresh application scope"
            )


    def is_field_allowed(self, field):

        if not isinstance(field, dict):
            return False

        if not self.refresh()["valid"]:
            return False

        return (
            type(field.get("form_index")) is int
            and field["form_index"]
                == self.identity_guard.form_index
            and field.get("key") in self.active_keys
        )


    def capture_scoped_state(self):

        if not self.refresh()["valid"]:
            return None

        try:

            state = capture_logical_form_state(self.page)

            scope = identify_application_scope(
                state["fields"]
            )

            if (
                not scope["verified"]
                or scope["form_index"]
                    != self.identity_guard.form_index
                or set(scope["field_keys"])
                    != self.active_keys
            ):

                self.invalidate(
                    "Application scope changed during capture"
                )

                return None

            fields = [
                field
                for field in state["fields"]
                if field.get("form_index")
                    == self.identity_guard.form_index
                and field.get("key") in self.active_keys
            ]

            if not self.identity_guard.verify()["valid"]:

                self.invalidate(
                    "Form identity changed during capture"
                )

                return None

            return {
                **state,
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

        except Exception:

            self.invalidate(
                "Unable to capture scoped form state"
            )

            return None


    def close(self):

        self.identity_guard.close()

        return self.invalidate(
            "Dynamic scope monitoring ended"
        )
