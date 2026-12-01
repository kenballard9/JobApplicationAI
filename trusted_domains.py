from urllib.parse import urlsplit


TRUSTED_DOMAINS = {
    "job-boards.greenhouse.io": "Greenhouse",
    "boards.greenhouse.io": "Greenhouse",
    "jobs.lever.co": "Lever",
    "jobs.ashbyhq.com": "Ashby"
}


def create_result(trusted, hostname, platform, reason):

    return {
        "trusted": trusted,
        "hostname": hostname,
        "platform": platform,
        "reason": reason
    }


def validate_application_url(url):

    if not isinstance(url, str) or not url:

        return create_result(
            False, None, None,
            "Missing or invalid URL"
        )

    if any(
        character.isspace()
        or ord(character) < 32
        or ord(character) == 127
        for character in url
    ) or "\\" in url:

        return create_result(
            False, None, None,
            "URL contains prohibited characters"
        )

    try:

        parsed = urlsplit(url)
        hostname = parsed.hostname
        port = parsed.port

    except (ValueError, TypeError):

        return create_result(
            False, None, None,
            "Malformed URL"
        )

    if parsed.scheme.lower() != "https":

        return create_result(
            False, hostname, None,
            "HTTPS is required"
        )

    if parsed.username is not None or parsed.password is not None:

        return create_result(
            False, hostname, None,
            "Embedded credentials are prohibited"
        )

    if port not in (None, 443):

        return create_result(
            False, hostname, None,
            "Nonstandard port is prohibited"
        )

    if hostname not in TRUSTED_DOMAINS:

        return create_result(
            False, hostname, None,
            "Domain is not explicitly trusted"
        )

    return create_result(
        True,
        hostname,
        TRUSTED_DOMAINS[hostname],
        "Trusted application domain"
    )


def is_trusted_application_url(url):

    return validate_application_url(url)["trusted"]


def get_application_platform(url):

    return validate_application_url(url)["platform"]


def validate_page_domain(page):

    try:

        if page.is_closed():

            return create_result(
                False, None, None,
                "Browser page is closed"
            )

        return validate_application_url(page.url)

    except Exception:

        return create_result(
            False, None, None,
            "Unable to verify browser page"
        )


def get_trusted_domains():

    return dict(TRUSTED_DOMAINS)
