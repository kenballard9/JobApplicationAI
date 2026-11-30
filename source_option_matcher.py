import re
import unicodedata

from source_intent import KNOWN_JOB_BOARDS


SOURCE_ALIASES = {
    "LinkedIn": {
        "LinkedIn Jobs",
        "LinkedIn.com",
        "LinkedIn Job Board"
    },
    "Indeed": {
        "Indeed.com",
        "Indeed Jobs",
        "Indeed Job Board"
    },
    "Glassdoor": {
        "Glassdoor.com",
        "Glassdoor Jobs"
    },
    "ZipRecruiter": {
        "ZipRecruiter.com",
        "Zip Recruiter"
    },
    "Dice": {
        "Dice.com",
        "Dice Jobs"
    },
    "FlexJobs": {
        "FlexJobs.com",
        "Flex Jobs"
    },
    "Wellfound": {
        "Wellfound.com"
    },
    "Remote.co": {
        "Remote Co"
    },
    "We Work Remotely": {
        "WeWorkRemotely",
        "WeWorkRemotely.com"
    },
    "Built In": {
        "BuiltIn",
        "BuiltIn.com"
    },
    "Monster": {
        "Monster.com",
        "Monster Jobs"
    },
    "CareerBuilder": {
        "CareerBuilder.com",
        "Career Builder"
    },
    "SimplyHired": {
        "SimplyHired.com",
        "Simply Hired"
    },
    "Google": {
        "Google Search",
        "Google.com"
    },
    "Company Website": {
        "Company Careers Page",
        "Company Career Page",
        "Company Careers Website",
        "Corporate Website",
        "Company Career Site",
        "Company Careers Site"
    },
    "Employee Referral": {
        "Referred by an Employee",
        "Internal Employee Referral",
        "Current Employee Referral"
    }
}


CATEGORY_OPTIONS = {
    "job_board": {
        "Job Board",
        "Online Job Board",
        "External Job Board",
        "Job Search Website",
        "Job Boards"
    },
    "search_engine": {
        "Search Engine",
        "Online Search Engine"
    }
}


UNKNOWN_SOURCES = {
    "",
    "unknown",
    "none",
    "n/a",
    "other",
    "unspecified",
    "not applicable",
    "prefer not to answer"
}


def normalize(value):

    if not isinstance(value, str):
        return ""

    text = unicodedata.normalize(
        "NFKC",
        value
    )

    return " ".join(
        text.casefold().strip().split()
    )


def create_result(
    source,
    matched_option=None,
    match_type=None,
    reason=None
):

    return {
        "discovery_source": source,
        "matched_option": matched_option,
        "match_type": match_type,
        "reason": reason,
        "requires_manual_review":
            matched_option is None
    }


def get_canonical_source(source):

    normalized = normalize(source)

    for canonical, aliases in SOURCE_ALIASES.items():

        accepted = {
            normalize(canonical),
            *[normalize(alias) for alias in aliases]
        }

        if normalized in accepted:
            return canonical

    return None


def get_source_category(canonical_source):

    normalized = normalize(canonical_source)

    if normalized in KNOWN_JOB_BOARDS:
        return "job_board"

    if normalized == "google":
        return "search_engine"

    return None


def match_source_option(
    discovery_source,
    options,
    allow_category=True
):

    normalized_source = normalize(
        discovery_source
    )

    if normalized_source in UNKNOWN_SOURCES:

        return create_result(
            discovery_source,
            reason="Discovery source unknown or unspecified"
        )

    if not isinstance(options, (list, tuple)):

        return create_result(
            discovery_source,
            reason="Invalid option collection"
        )

    valid_options = [
        option
        for option in options
        if isinstance(option, str)
        and normalize(option)
        and normalize(option) not in UNKNOWN_SOURCES
    ]

    if not valid_options:

        return create_result(
            discovery_source,
            reason="No usable options available"
        )

    # Priority 1: Exact match.
    exact_matches = [
        option
        for option in valid_options
        if normalize(option) == normalized_source
    ]

    if len(exact_matches) == 1:

        return create_result(
            discovery_source,
            exact_matches[0],
            "exact",
            "Unique exact source match"
        )

    if len(exact_matches) > 1:

        return create_result(
            discovery_source,
            reason="Multiple exact source matches"
        )

    # Priority 2: Approved source aliases.
    canonical = get_canonical_source(
        discovery_source
    )

    if canonical:

        accepted_aliases = {
            normalize(canonical),
            *[
                normalize(alias)
                for alias in SOURCE_ALIASES[canonical]
            ]
        }

        alias_matches = [
            option
            for option in valid_options
            if normalize(option) in accepted_aliases
        ]

        if len(alias_matches) == 1:

            return create_result(
                discovery_source,
                alias_matches[0],
                "alias",
                "Unique approved source alias"
            )

        if len(alias_matches) > 1:

            return create_result(
                discovery_source,
                reason="Multiple approved source aliases"
            )

    # Priority 3: Broader source category.
    if allow_category and canonical:

        category = get_source_category(
            canonical
        )

        if category:

            accepted_categories = {
                normalize(option)
                for option in CATEGORY_OPTIONS.get(
                    category,
                    set()
                )
            }

            category_matches = [
                option
                for option in valid_options
                if normalize(option)
                in accepted_categories
            ]

            if len(category_matches) == 1:

                return create_result(
                    discovery_source,
                    category_matches[0],
                    "category",
                    "Unique compatible source category"
                )

            if len(category_matches) > 1:

                return create_result(
                    discovery_source,
                    reason="Multiple compatible source categories"
                )

    return create_result(
        discovery_source,
        reason="No compatible source option"
    )
