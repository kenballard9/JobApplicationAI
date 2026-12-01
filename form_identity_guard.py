from application_scope import detect_application_scope
from session_identity import SessionIdentityGuard


class FormIdentityGuard:

    def __init__(self, page):

        self.page = page
        self.session_guard = None
        self.form_handle = None
        self.form_index = None
        self.invalidated = False
        self.reason = None

        self.initialize()


    def invalidate(self, reason):

        if not self.invalidated:

            self.invalidated = True
            self.reason = reason

        return self.get_status()


    def get_status(self):

        return {
            "valid": (
                not self.invalidated
                and self.form_handle is not None
            ),
            "processing_allowed": (
                not self.invalidated
                and self.form_handle is not None
            ),
            "form_index": self.form_index,
            "reason": self.reason
        }


    def initialize(self):

        try:

            if self.page.is_closed():

                return self.invalidate(
                    "Browser page is closed"
                )

            self.session_guard = SessionIdentityGuard(
                self.page
            )

            if not self.session_guard.verify_scope():

                return self.invalidate(
                    "Document identity verification failed"
                )

            scope = detect_application_scope(self.page)

            if not scope["verified"]:

                return self.invalidate(scope["reason"])

            self.form_index = scope["form_index"]

            self.form_handle = self.page.evaluate_handle(
                """index => document.forms[index] || null""",
                self.form_index
            )

            return self.verify()

        except Exception:

            return self.invalidate(
                "Unable to establish form identity"
            )


    def verify(self):

        if self.invalidated:
            return self.get_status()

        try:

            if self.page.is_closed():

                return self.invalidate(
                    "Browser page is closed"
                )

            if not self.session_guard.verify_scope():

                return self.invalidate(
                    "Document identity changed"
                )

            if self.form_handle is None:

                return self.invalidate(
                    "Original form is unavailable"
                )

            identity_valid = self.form_handle.evaluate(
                """(form, index) => Boolean(
                    form &&
                    form.tagName === "FORM" &&
                    form.isConnected &&
                    form.ownerDocument === document &&
                    document.forms[index] === form
                )""",
                self.form_index
            )

            if not identity_valid:

                return self.invalidate(
                    "Original application form changed"
                )

            if not self.session_guard.verify_scope():

                return self.invalidate(
                    "Document changed during verification"
                )

            self.reason = "Original application form verified"

            return self.get_status()

        except Exception:

            return self.invalidate(
                "Unable to verify original form"
            )


    def verify_control(self, control):

        if not self.verify()["valid"]:
            return self.get_status()

        try:

            belongs_to_form = control.evaluate(
                """(element, form) => Boolean(
                    element &&
                    element.isConnected &&
                    element.ownerDocument === document &&
                    element.form === form
                )""",
                self.form_handle
            )

            if not belongs_to_form:

                return self.invalidate(
                    "Control does not belong to original form"
                )

            return self.verify()

        except Exception:

            return self.invalidate(
                "Unable to verify control ownership"
            )


    def close(self):

        self.invalidate(
            "Form identity monitoring ended"
        )

        if self.form_handle is not None:

            try:
                self.form_handle.dispose()
            except Exception:
                pass

            self.form_handle = None

        return self.get_status()
