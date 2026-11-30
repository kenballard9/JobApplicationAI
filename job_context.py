from datetime import datetime, timezone
from urllib.parse import urlparse


SOURCE_DOMAINS = {
    "linkedin.com": "LinkedIn",
    "indeed.com": "Indeed",
    "glassdoor.com": "Glassdoor",
    "ziprecruiter.com": "ZipRecruiter",
    "dice.com": "Dice",
    "flexjobs.com": "FlexJobs",
    "wellfound.com": "Wellfound",
    "remote.co": "Remote.co",
    "weworkremotely.com": "We Work Remotely",
    "builtin.com": "Built In",
    "monster.com": "Monster",
    "careerbuilder.com": "CareerBuilder",
    "simplyhired.com": "SimplyHired",
    "google.com": "Google"
}


APPLICATION_PLATFORMS = {
    "greenhouse.io": "Greenhouse",
    "lever.co": "Lever",
    "ashbyhq.com": "Ashby",
    "myworkdayjobs.com": "Workday",
    "workdayjobs.com": "Workday",
    "icims.com": "iCIMS",
    "smartrecruiters.com": "SmartRecruiters",
    "jobvite.com": "Jobvite",
    "bamboohr.com": "BambooHR",
    "taleo.net": "Taleo",
    "workable.com": "Workable"
}


def extract_hostname(url):

    try:

        parsed = urlparse(str(url or "").strip())

        if parsed.scheme not in ("http", "https"):
            return None

        if parsed.username or parsed.password:
            return None

        hostname = parsed.hostname

        if not hostname:
            return None

        return hostname.lower().rstrip(".")

    except ValueError:

        return None


def match_domain(hostname, domain_mapping):

    if not hostname:
        return None

    for domain, name in domain_mapping.items():

        if (
            hostname == domain
            or hostname.endswith("." + domain)
        ):
            return name

    return None


def detect_discovery_source(url):

    hostname = extract_hostname(url)

    return match_domain(
        hostname,
        SOURCE_DOMAINS
    )


def detect_application_platform(url):

    hostname = extract_hostname(url)

    return match_domain(
        hostname,
        APPLICATION_PLATFORMS
    )


def create_job_context(
    discovery_url=None,
    application_url=None,
    discovery_source=None,
    job_title=None,
    company_name=None
):

    explicit_source = str(
        discovery_source or ""
    ).strip()

    detected_source = detect_discovery_source(
        discovery_url
    )

    if explicit_source:

        source = explicit_source
        source_method = "explicit"

    elif detected_source:

        source = detected_source
        source_method = "discovery_url"

    else:

        source = None
        source_method = "unknown"

    return {

        "job_title": job_title,

        "company_name": company_name,

        "discovery_url": discovery_url,

        "discovery_source": source,

        "discovery_source_method": source_method,

        "application_url": application_url,

        "application_platform":
            detect_application_platform(
                application_url
            ),

        "discovered_at":
            datetime.now(timezone.utc).isoformat()

    }


def update_application_url(context, application_url):

    updated = dict(context)

    updated["application_url"] = application_url

    updated["application_platform"] = (
        detect_application_platform(
            application_url
        )
    )

    return updated


def get_discovery_source(context):

    if not isinstance(context, dict):
        return None

    return context.get("discovery_source")


def has_known_discovery_source(context):

    source = get_discovery_source(context)

    return (
        isinstance(source, str)
        and bool(source.strip())
    )
