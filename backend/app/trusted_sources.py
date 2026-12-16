"""Trusted sources list and domain verification utilities."""

from typing import List
import re
from urllib.parse import urlsplit, urlunsplit
from app.models import TrustedSource

TRUSTED_SOURCES: List[TrustedSource] = [
    TrustedSource(
        name="Associated Press",
        domain="apnews.com",
        category="Wire Service",
    ),
    TrustedSource(
        name="Reuters",
        domain="reuters.com",
        category="Wire Service",
    ),
    TrustedSource(
        name="Federal Election Commission",
        domain="fec.gov",
        category="Official Record",
    ),
    TrustedSource(
        name="NIST",
        domain="nist.gov",
        category="Official Record",
    ),
    TrustedSource(
        name="arXiv",
        domain="arxiv.org",
        category="Tech and Research",
    ),
    TrustedSource(
        name="GitHub",
        domain="github.com",
        category="Tech and Research",
    ),
    TrustedSource(
        name="Ars Technica",
        domain="arstechnica.com",
        category="Tech and Research",
    ),
    TrustedSource(
        name="FactCheck.org",
        domain="factcheck.org",
        category="Fact-Check Org",
    ),
    # Eligibility approved 2026-11-30; publisher membership is not proof or independence.
    TrustedSource(
        name="The Times of India",
        domain="timesofindia.indiatimes.com",
        category="News Reporting",
    ),
    TrustedSource(
        name="Hindustan Times",
        domain="hindustantimes.com",
        category="News Reporting",
    ),
    # Eligibility approved 2026-12-16 (passed live Gate G1 capture); membership is not proof or independence.
    TrustedSource(
        name="BBC",
        domain="bbc.com",
        category="News Reporting",
    ),
    TrustedSource(
        name="BBC UK",
        domain="bbc.co.uk",
        category="News Reporting",
    ),
    TrustedSource(
        name="The Hindu",
        domain="thehindu.com",
        category="News Reporting",
    ),
]

# ponytail: returns HTTP 401 to our fetcher; remove when a working fetch path exists.
FETCH_BLOCKED_DOMAINS = frozenset({"reuters.com"})


def host_matches_domain(host: str, domain: str) -> bool:
    return host == domain or host.endswith("." + domain)


def is_fetch_blocked_host(host: str | None) -> bool:
    if not host or not isinstance(host, str):
        return False
    normalized = host.strip().lower()
    return any(host_matches_domain(normalized, domain.lower()) for domain in FETCH_BLOCKED_DOMAINS)


def is_trusted_domain(host: str) -> bool:
    """
    Check if a host matches a trusted source domain or is a valid subdomain of one.

    Rejects look-alikes, empty strings, ports, paths, or malformed hosts.
    """
    if not host or not isinstance(host, str):
        return False
    host = host.strip().lower()
    if not host:
        return False

    # Reject if host contains port, path, query, fragment, credentials, or whitespace
    if any(char in host for char in (":", "/", "\\", "@", "?", "#", " ")):
        return False

    # Reject leading dots (malformed hostnames)
    if host.startswith("."):
        return False

    return any(host_matches_domain(host, source.domain.lower()) for source in TRUSTED_SOURCES)



def candidate_url(value):
    if not isinstance(value, str) or any(c.isspace() or ord(c) <= 32 or ord(c) == 127 for c in value) or "\\" in value:
        return None
    try:
        parts = urlsplit(value)
        if (parts.scheme != "https" or parts.username is not None or parts.password is not None
                or parts.port not in (None, 443) or parts.path in ("", "/")):
            return None
        host = parts.hostname or ""
        if len(host) > 253 or not re.fullmatch(r"(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}", host):
            return None
        domain = next((source.domain for source in TRUSTED_SOURCES
                       if host_matches_domain(host, source.domain)), None)
        if domain is None:
            return None
        return urlunsplit(("https", host, parts.path, parts.query, "")), domain
    except ValueError:
        return None

