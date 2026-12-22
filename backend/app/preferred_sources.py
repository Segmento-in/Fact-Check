"""Preferred sources list and domain verification utilities."""

from typing import List
import re
import unicodedata
from urllib.parse import urlsplit, urlunsplit
import httpx
from app.models import PreferredSource

PREFERRED_SOURCES: List[PreferredSource] = [
    PreferredSource(
        name="Associated Press",
        domain="apnews.com",
        category="Wire Service",
    ),
    PreferredSource(
        name="Reuters",
        domain="reuters.com",
        category="Wire Service",
    ),
    PreferredSource(
        name="Federal Election Commission",
        domain="fec.gov",
        category="Official Record",
    ),
    PreferredSource(
        name="NIST",
        domain="nist.gov",
        category="Official Record",
    ),
    PreferredSource(
        name="arXiv",
        domain="arxiv.org",
        category="Tech and Research",
    ),
    PreferredSource(
        name="GitHub",
        domain="github.com",
        category="Tech and Research",
    ),
    PreferredSource(
        name="Ars Technica",
        domain="arstechnica.com",
        category="Tech and Research",
    ),
    PreferredSource(
        name="FactCheck.org",
        domain="factcheck.org",
        category="Fact-Check Org",
    ),
    # Eligibility approved 2026-11-30; publisher membership is not proof or independence.
    PreferredSource(
        name="The Times of India",
        domain="timesofindia.indiatimes.com",
        category="News Reporting",
    ),
    PreferredSource(
        name="Hindustan Times",
        domain="hindustantimes.com",
        category="News Reporting",
    ),
    # Eligibility approved 2026-12-16 (passed live Gate G1 capture); membership is not proof or independence.
    PreferredSource(
        name="BBC",
        domain="bbc.com",
        category="News Reporting",
    ),
    PreferredSource(
        name="BBC UK",
        domain="bbc.co.uk",
        category="News Reporting",
    ),
    PreferredSource(
        name="The Hindu",
        domain="thehindu.com",
        category="News Reporting",
    ),
]

# ponytail: returns HTTP 401 to our fetcher; remove when a working fetch path exists.
FETCH_BLOCKED_DOMAINS = frozenset({"reuters.com"})

SOCIAL_HOSTS = frozenset({
    "instagram.com",
    "facebook.com",
    "x.com",
    "twitter.com",
    "youtube.com",
    "youtu.be",
    "linkedin.com",
    "tiktok.com",
    "reddit.com",
})  # Social-media hosts excluded from Evidence (AM-7, AM-13).

PUBLIC_HTTPS_MAX_URL_CHARS = 2_000
_PUBLIC_HOST_RE = re.compile(r"(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}")


def extract_host(canon_url: str) -> str:
    host = (urlsplit(canon_url).hostname or "").lower().rstrip(".")
    return host[4:] if host.startswith("www.") else host


def host_matches_domain(host: str, domain: str) -> bool:
    return host == domain or host.endswith("." + domain)


def is_social_host(host: str) -> bool:
    return any(host_matches_domain(host, domain) for domain in SOCIAL_HOSTS)


def is_public_hostname(host: str | None) -> bool:
    if not isinstance(host, str) or not 1 <= len(host) <= 253:
        return False
    return _PUBLIC_HOST_RE.fullmatch(host.lower()) is not None


def public_https_url(value) -> str | None:
    """Validate and normalize a public HTTPS article URL under T4 rules."""
    if not isinstance(value, str) or not 1 <= len(value) <= PUBLIC_HTTPS_MAX_URL_CHARS:
        return None
    if "\\" in value or any(
        c.isspace() or ord(c) < 32 or ord(c) == 127 or unicodedata.category(c) in {"Cc", "Cs"}
        for c in value
    ):
        return None
    try:
        parts = urlsplit(value)
        if (parts.scheme.lower() != "https" or parts.username is not None or parts.password is not None
                or parts.port not in (None, 443) or parts.path in ("", "/")):
            return None
        host = (parts.hostname or "").lower()
        if not is_public_hostname(host):
            return None
        normalized = urlunsplit(("https", host, parts.path, parts.query, ""))
        httpx.URL(normalized)
        return normalized
    except (ValueError, httpx.InvalidURL, UnicodeError):
        return None


def is_fetch_blocked_host(host: str | None) -> bool:
    if not host or not isinstance(host, str):
        return False
    normalized = host.strip().lower()
    return any(host_matches_domain(normalized, domain.lower()) for domain in FETCH_BLOCKED_DOMAINS)


def is_preferred_domain(host: str) -> bool:
    """
    Check if a host matches a preferred source domain or is a valid subdomain of one.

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

    return any(host_matches_domain(host, source.domain.lower()) for source in PREFERRED_SOURCES)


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
        domain = next((source.domain for source in PREFERRED_SOURCES
                       if host_matches_domain(host, source.domain)), None)
        if domain is None:
            return None
        return urlunsplit(("https", host, parts.path, parts.query, "")), domain
    except ValueError:
        return None

