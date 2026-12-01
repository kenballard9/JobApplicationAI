from trusted_domains import validate_application_url


class BrowserDomainGuard:

    def __init__(self, page):

        self.page = page
        self.initial_hostname = None
        self.invalidated = False
        self.reason = None

        self.verify_page()


    def invalidate(self, reason):

        self.invalidated = True
        self.reason = reason

        return self.get_status()


    def get_status(self):

        return {
            "valid": not self.invalidated,
            "processing_allowed": not self.invalidated,
            "hostname": self.initial_hostname,
            "reason": self.reason
        }


    def verify_page(self):

        if self.invalidated:
            return self.get_status()

        try:

            if self.page.is_closed():

                return self.invalidate(
                    "Browser page is closed"
                )

            validation = validate_application_url(
                self.page.url
            )

            if not validation["trusted"]:

                return self.invalidate(
                    validation["reason"]
                )

            hostname = validation["hostname"]

            if self.initial_hostname is None:

                self.initial_hostname = hostname

            elif hostname != self.initial_hostname:

                return self.invalidate(
                    "Application domain changed"
                )

            self.reason = "Browser domain verified"

            return self.get_status()

        except Exception:

            return self.invalidate(
                "Unable to verify browser domain"
            )


    def verify_document_url(self, document_url):

        status = self.verify_page()

        if not status["valid"]:
            return status

        validation = validate_application_url(
            document_url
        )

        if not validation["trusted"]:

            return self.invalidate(
                "Untrusted application document"
            )

        if validation["hostname"] != self.initial_hostname:

            return self.invalidate(
                "Application document domain mismatch"
            )

        return self.verify_page()


    def verify_control(self, control):

        status = self.verify_page()

        if not status["valid"]:
            return status

        try:

            document = control.evaluate(
                """element => ({
                    connected: element.isConnected,
                    url: element.ownerDocument.location.href
                })"""
            )

            if not document["connected"]:

                return self.invalidate(
                    "Application control is disconnected"
                )

            return self.verify_document_url(
                document["url"]
            )

        except Exception:

            return self.invalidate(
                "Unable to verify application control"
            )
