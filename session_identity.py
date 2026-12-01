from collections import Counter
from copy import deepcopy
from uuid import uuid4


class SessionIdentityGuard:

    def __init__(self, page):

        self.page = page
        self.session_id = uuid4().hex

        self._document_key = (
            "__job_application_document_" + self.session_id
        )

        self._invalidated = False
        self._reason = None
        self._previous_fields = {}
        self._known_radio_keys = set()

        self._initial_scope = self.capture_scope()

        if not self._initial_scope["valid"]:
            self.invalidate(
                self._initial_scope["reason"]
            )

    def invalidate(self, reason):

        if not self._invalidated:
            self._invalidated = True
            self._reason = reason

    def capture_scope(self):

        if self.page.is_closed():
            return {
                "valid": False,
                "reason": "Browser page closed"
            }

        try:

            scope = self.page.evaluate("""
                ({key, token}) => {

                    if (!document[key]) {

                        Object.defineProperty(
                            document,
                            key,
                            {
                                value: {
                                    token: token,
                                    forms: new WeakMap(),
                                    nextFormId: 1
                                },
                                configurable: false
                            }
                        );
                    }

                    const registry = document[key];

                    const forms = Array.from(
                        document.forms
                    ).map(form => {

                        if (!registry.forms.has(form)) {

                            registry.forms.set(
                                form,
                                registry.nextFormId++
                            );
                        }

                        return {
                            identity: registry.forms.get(form),
                            id: form.id || "",
                            name: form.name || "",
                            action: form.action || "",
                            method: form.method || ""
                        };
                    });

                    return {
                        document_token: registry.token,
                        url: document.location.href,
                        forms: forms
                    };
                }
            """, {
                "key": self._document_key,
                "token": uuid4().hex
            })

            return {
                "valid": True,
                **scope
            }

        except Exception as error:

            return {
                "valid": False,
                "reason": (
                    "Document inspection failed: "
                    + type(error).__name__
                )
            }

    def verify_scope(self):

        if self._invalidated:
            return self.get_status()

        current = self.capture_scope()

        if not current["valid"]:

            self.invalidate(current["reason"])

        elif (
            current["document_token"]
            != self._initial_scope["document_token"]
        ):

            self.invalidate(
                "Application document was replaced or reloaded"
            )

        elif (
            current["url"]
            != self._initial_scope["url"]
        ):

            self.invalidate(
                "Application URL changed"
            )

        elif (
            current["forms"]
            != self._initial_scope["forms"]
        ):

            self.invalidate(
                "Application form structure changed"
            )

        return self.get_status()

    def inspect_state(self, state):

        self.verify_scope()

        if self._invalidated:
            return self.get_status()

        fields = state.get("fields")

        if not isinstance(fields, list):

            self.invalidate("Invalid form snapshot")
            return self.get_status()

        keys = [
            field.get("key")
            for field in fields
        ]

        if any(
            not isinstance(key, str)
            or not key.strip()
            for key in keys
        ):

            self.invalidate(
                "Missing logical field identity"
            )

            return self.get_status()

        duplicates = [
            key
            for key, count in Counter(keys).items()
            if count > 1
        ]

        if duplicates:

            self.invalidate(
                "Duplicate logical field identities"
            )

            return self.get_status()

        current_fields = {
            field["key"]: field
            for field in fields
        }

        current_radio_keys = {
            field["key"]
            for field in fields
            if field.get("is_radio_group")
        }

        missing_radio_keys = (
            self._known_radio_keys
            - current_radio_keys
        )

        if missing_radio_keys:

            self.invalidate(
                "Previously observed radio group disappeared"
            )

            return self.get_status()

        # Detect changes to identity-related metadata.

        for key, field in current_fields.items():

            previous = self._previous_fields.get(key)

            if previous is None:
                continue

            properties = (
                "name",
                "id",
                "form_index",
                "tag",
                "type"
            )

            if any(
                previous.get(prop) != field.get(prop)
                for prop in properties
            ):

                self.invalidate(
                    "Existing field identity changed"
                )

                return self.get_status()

        self._known_radio_keys.update(
            current_radio_keys
        )

        self._previous_fields = deepcopy(
            current_fields
        )

        return self.get_status()

    def get_status(self):

        return {
            "session_id": self.session_id,
            "valid": not self._invalidated,
            "processing_allowed": not self._invalidated,
            "reason": self._reason
        }
