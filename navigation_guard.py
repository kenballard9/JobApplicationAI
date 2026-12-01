from browser_domain_guard import BrowserDomainGuard
from trusted_domains import validate_application_url


class NavigationGuard:

    def __init__(self, page):

        self.page = page
        self.domain_guard = BrowserDomainGuard(page)

        self.initial_url = page.url
        self.navigation_count = 0
        self.blocked_navigation_count = 0

        self.monitoring = False
        self.closed = False

        self._navigation_callback = self.on_navigation
        self._close_callback = self.on_close

        if self.domain_guard.get_status()["valid"]:
            self.start_monitoring()


    def start_monitoring(self):

        if self.closed:
            return False

        if self.monitoring:
            return True

        if not self.domain_guard.verify_page()["valid"]:
            return False

        try:

            self.page.on(
                "framenavigated",
                self._navigation_callback
            )

            self.page.on(
                "close",
                self._close_callback
            )

            self.monitoring = True

            return True

        except Exception:

            self.stop_monitoring()

            self.domain_guard.invalidate(
                "Unable to initialize navigation monitoring"
            )

            return False


    def on_navigation(self, frame):

        if not self.monitoring:
            return

        try:

            # Screening currently operates in the main frame.
            # Child-frame controls require separate verification.

            if frame != self.page.main_frame:
                return

            self.navigation_count += 1

            validation = validate_application_url(
                frame.url
            )

            if not validation["trusted"]:

                self.blocked_navigation_count += 1

                self.domain_guard.invalidate(
                    "Navigation to untrusted domain detected"
                )

                return

            if (
                validation["hostname"]
                != self.domain_guard.initial_hostname
            ):

                self.blocked_navigation_count += 1

                self.domain_guard.invalidate(
                    "Navigation to different application domain"
                )

                return

            # Even a trusted same-domain navigation may
            # replace the original application document.

            self.blocked_navigation_count += 1

            self.domain_guard.invalidate(
                "Application document navigation detected"
            )

        except Exception:

            self.domain_guard.invalidate(
                "Unable to verify navigation event"
            )


    def on_close(self, *args):

        self.closed = True

        self.domain_guard.invalidate(
            "Browser page closed during monitoring"
        )

        self.stop_monitoring()


    def verify(self):

        if not self.monitoring:

            self.domain_guard.invalidate(
                "Navigation monitoring is inactive"
            )

        status = self.domain_guard.verify_page()

        if status["valid"]:

            if self.page.url != self.initial_url:

                self.domain_guard.invalidate(
                    "Application URL changed"
                )

        return self.get_status()


    def verify_control(self, control):

        if not self.verify()["valid"]:
            return self.get_status()

        self.domain_guard.verify_control(control)

        return self.verify()


    def get_status(self):

        status = self.domain_guard.get_status()

        return {
            **status,
            "valid": (
                status["valid"]
                and self.monitoring
                and not self.closed
            ),
            "processing_allowed": (
                status["processing_allowed"]
                and self.monitoring
                and not self.closed
            ),
            "monitoring": self.monitoring,
            "navigation_count": self.navigation_count,
            "blocked_navigation_count":
                self.blocked_navigation_count
        }


    def stop_monitoring(self):

        self.monitoring = False

        for event, callback in [
            ("framenavigated", self._navigation_callback),
            ("close", self._close_callback)
        ]:

            try:

                self.page.remove_listener(
                    event,
                    callback
                )

            except Exception:
                pass

        self.domain_guard.invalidate(
            "Navigation monitoring stopped"
        )

        return self.get_status()
