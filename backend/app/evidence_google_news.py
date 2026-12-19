"""Bounded experimental Google discovery; publisher pages remain the Evidence boundary."""
import json
import re
import unicodedata
from urllib.parse import urlsplit

import httpx
from lxml import etree, html
from pydantic import Field
from typing import Literal

from app.claim_extraction import StrictModel, unique_object
from app.trusted_sources import (
    PUBLIC_HTTPS_MAX_URL_CHARS,
    candidate_url,
    is_fetch_blocked_host,
    is_public_hostname,
    is_social_host,
    is_trusted_domain,
    public_https_url,
)

GOOGLE = "https://news.google.com"
RSS = GOOGLE + "/rss/search"
RESOLVE = GOOGLE + "/_/DotsSplashUi/data/batchexecute"
MAX_GOOGLE_LINKS = 5
# ponytail: experimental wire format, one RSS/five page reads/one batch per query, up to two queries when first retains zero, no cache/retry; revisit on format/rate changes or before production access.
CONTEXT = [["X", "X", ["X", "X"], None, None, 1, 1, "US:en", None, 1, None, None, None, None, None, 0, 1],
           "X", "X", 1, [1, 1, 1], 1, 1, None, 0, 0, None, 0]


class GoogleProviderIssue(StrictModel):
    provider: Literal["google_news"] = "google_news"
    stage: Literal["feed", "link_page", "resolution", "discovery"]
    request_index: int | None = Field(default=None, ge=0, le=6)
    http_status: int | None = Field(default=None, ge=100, le=599)
    failure_kind: Literal["http_error", "timeout", "transport_error", "invalid_response", "challenge"]


class GoogleDiscoveryError(Exception):
    def __init__(self, stage, index, kind="invalid_response", status=200):
        self.issue = GoogleProviderIssue(stage=stage, request_index=index, failure_kind=kind,
                                         http_status=status if status is None or 100 <= status <= 599 else None)
        self.reason, self.status_code = (
            ("provider_timeout", 504) if kind == "timeout" else
            ("provider_challenged", 503) if kind == "challenge" else
            ("provider_invalid_response", 502) if kind == "invalid_response" else
            ("provider_rate_limited", 503) if status == 429 else
            ("provider_denied", 503) if status in (401, 403) else
            ("provider_unavailable", 503))


async def google_bytes(client, method, url, stage, index, *, params=None, data=None):
    limit = 1_048_576 if stage == "link_page" else 524_288
    try:
        async with client.stream(method, url, params=params, data=data,
                                 headers={"Accept-Encoding": "identity"}, follow_redirects=False) as reply:
            reply.raise_for_status()
            if reply.status_code != 200:
                raise GoogleDiscoveryError(stage, index, "http_error", reply.status_code)
            if reply.headers.get("content-encoding", "identity").lower() != "identity":
                raise GoogleDiscoveryError(stage, index)
            raw = bytearray()
            if reply.is_stream_consumed:
                if len(reply.content) > limit:
                    raise GoogleDiscoveryError(stage, index)
                raw.extend(reply.content)
            else:
                async for block in reply.aiter_raw():
                    if len(raw) + len(block) > limit:
                        raise GoogleDiscoveryError(stage, index)
                    raw.extend(block)
            return bytes(raw)
    except httpx.HTTPStatusError as error:
        raise GoogleDiscoveryError(stage, index, "http_error", error.response.status_code) from None
    except httpx.TimeoutException:
        raise GoogleDiscoveryError(stage, index, "timeout", None) from None
    except httpx.HTTPError:
        raise GoogleDiscoveryError(stage, index, "transport_error", None) from None


def wrapper_id(value):
    if not isinstance(value, str) or len(value) > 2048 or "\\" in value or any(c.isspace() or ord(c) <= 32 or ord(c) == 127 for c in value):
        return None
    try:
        parts = urlsplit(value)
        match = re.fullmatch(r"/(?:rss/articles|articles|read)/([A-Za-z0-9_-]{1,1536})", parts.path)
        if (parts.scheme == "https" and parts.hostname == "news.google.com" and parts.port in (None, 443)
                and parts.username is None and parts.password is None and match):
            return match[1]
    except ValueError:
        pass
    return None


def publisher_hint(value, *, public=False):
    max_len = PUBLIC_HTTPS_MAX_URL_CHARS if public else 2048
    if not isinstance(value, str) or not 1 <= len(value) <= max_len or "\\" in value or any(
        c.isspace() or ord(c) <= 32 or ord(c) == 127 or unicodedata.category(c) in {"Cc", "Cs"} for c in value
    ):
        return False
    try:
        parts = urlsplit(value)
        host = (parts.hostname or "").lower()
        host_ok = (is_public_hostname(host) and host != "news.google.com") if public else is_trusted_domain(host)
        return (parts.scheme.lower() == "https" and parts.port in (None, 443) and parts.username is None
                and parts.password is None and parts.path in ("", "/") and not parts.query and not parts.fragment
                and host_ok)
    except ValueError:
        return False


def signature(raw, token, index):
    try:
        tree = html.fromstring(raw, parser=html.HTMLParser(no_network=True))
        if tree.xpath('//form[contains(@action,"sorry") or contains(@action,"consent")] | //*[contains(concat(" ",normalize-space(@class)," ")," g-recaptcha ")]'):
            raise GoogleDiscoveryError("link_page", index, "challenge")
        nodes = [node for node in tree.xpath('//*[@data-n-a-sg and @data-n-a-ts]') if node.get("data-n-a-id") == token]
        if len(nodes) != 1:
            raise ValueError()
        sg, ts = nodes[0].get("data-n-a-sg"), nodes[0].get("data-n-a-ts")
        if not re.fullmatch(r"[A-Za-z0-9_-]{1,512}", sg) or not re.fullmatch(r"[0-9]{1,16}", ts):
            raise ValueError()
        return sg, int(ts)
    except (ValueError, TypeError, etree.ParserError):
        raise GoogleDiscoveryError("link_page", index) from None


def resolved_pairs(raw, expected):
    try:
        text = raw.decode("utf-8")
        if text.startswith(")]}'"):
            text = text[4:].lstrip()
        rows = json.loads(text, object_pairs_hook=unique_object)
        if not isinstance(rows, list) or not 1 <= len(rows) <= 32:
            raise ValueError()
        pairs = {}
        for row in rows:
            if not isinstance(row, list) or len(row) < 3 or row[:2] != ["wrb.fr", "Fbv4je"]:
                continue
            payload = json.loads(row[2], object_pairs_hook=unique_object)
            request_id = next((str(cell) for cell in reversed(row[3:]) if cell is not None), None)
            if (request_id not in expected or request_id in pairs or not isinstance(payload, list)
                    or len(payload) < 2 or payload[0] != "garturlres" or not isinstance(payload[1], str)
                    or not 1 <= len(payload[1]) <= 2048):
                raise ValueError()
            pairs[request_id] = payload[1]
        if set(pairs) != expected:
            raise ValueError()
        return pairs
    except (ValueError, TypeError, KeyError, IndexError, RecursionError):
        raise GoogleDiscoveryError("resolution", len(expected) + 1) from None


async def google_candidates(client, query, config, query_index=0, *, public_fallback=False):
    locale = {"hl": config.GOOGLE_NEWS_LANGUAGE, "gl": config.GOOGLE_NEWS_COUNTRY, "ceid": config.GOOGLE_NEWS_EDITION}
    raw = await google_bytes(client, "GET", RSS, "feed", 0, params={"q": query, **locale})
    try:
        tree = etree.fromstring(raw, parser=etree.XMLParser(resolve_entities=False, no_network=True, load_dtd=False))
        if tree.tag != "rss" or len(tree.findall("./channel")) != 1 or tree.getroottree().docinfo.doctype:
            raise ValueError()
        items = tree.findall("./channel/item")
        if len(items) > 100:
            raise ValueError()
    except (ValueError, etree.XMLSyntaxError):
        raise GoogleDiscoveryError("feed", 0) from None
    stats = dict(query_index=query_index, provider_matches=len(items), discovery_pages_examined=0, urls_examined=0,
                 filtered_urls=0, duplicate_urls=0, retained_urls=0)
    if public_fallback:
        stats["social_skipped"] = 0
    candidates, pending, seen = {}, [], set()

    def _norm_host(url_str: str) -> str:
        host = (urlsplit(url_str).hostname or "").lower().rstrip(".")
        return host[4:] if host.startswith("www.") else host

    def retain(value, title, discovery_url=None):
        if public_fallback:
            checked_url = public_https_url(value)
            if checked_url is None:
                stats["filtered_urls"] += 1
                return
            raw_host = (urlsplit(checked_url).hostname or "").lower()
            if raw_host == "news.google.com" or is_fetch_blocked_host(raw_host):
                stats["filtered_urls"] += 1
                return
            domain = _norm_host(checked_url)
            if is_social_host(domain):
                stats["social_skipped"] += 1
                return
            url = checked_url
        else:
            checked = candidate_url(value)
            if checked is None or is_fetch_blocked_host(urlsplit(checked[0]).hostname):
                stats["filtered_urls"] += 1
                return
            url, domain = checked
        if url in candidates:
            stats["duplicate_urls"] += 1
        else:
            candidates[url] = dict(url=url, title=title, source_domain=domain, query_indexes=[query_index], discovery_url=discovery_url)
            stats["retained_urls"] += 1

    for item in items[:40]:
        stats["urls_examined"] += 1
        link, title = item.findtext("link") or "", item.findtext("title") or ""
        if not title.strip() or len(title) > 2000:
            stats["filtered_urls"] += 1
            continue
        token = wrapper_id(link)
        source = item.find("source")
        if public_fallback:
            # AM-10: wrapper_id first; news.google.com is never a direct candidate.
            if token is not None:
                hint_url = source.get("url") if source is not None else None
                if not publisher_hint(hint_url, public=True):
                    stats["filtered_urls"] += 1
                    continue
                direct_url, slot_key, block_host = None, token, urlsplit(hint_url).hostname
            else:
                try:
                    raw_link_host = (urlsplit(link).hostname or "").lower()
                except ValueError:
                    stats["filtered_urls"] += 1
                    continue
                direct_url = None if raw_link_host == "news.google.com" else public_https_url(link)
                if direct_url is None:
                    stats["filtered_urls"] += 1
                    continue
                slot_key, block_host = direct_url, urlsplit(direct_url).hostname
            if is_fetch_blocked_host(block_host):
                stats["filtered_urls"] += 1
            elif slot_key in seen:
                stats["duplicate_urls"] += 1
            elif len(candidates) + len(pending) >= MAX_GOOGLE_LINKS:
                stats["filtered_urls"] += 1
            else:
                seen.add(slot_key)
                if direct_url:
                    retain(direct_url, title.strip())
                else:
                    pending.append((token, title.strip()))
        else:
            direct = candidate_url(link)
            if direct is None and (token is None or source is None or not publisher_hint(source.get("url"))):
                stats["filtered_urls"] += 1
            elif is_fetch_blocked_host(urlsplit(direct[0] if direct else source.get("url")).hostname):
                stats["filtered_urls"] += 1
            elif (token or link) in seen:
                stats["duplicate_urls"] += 1
            elif len(candidates) + len(pending) >= MAX_GOOGLE_LINKS:
                stats["filtered_urls"] += 1
            else:
                seen.add(token or link)
                if direct:
                    retain(link, title)
                else:
                    pending.append((token, title))
    envelopes = []
    pages = []
    for index, (token, title) in enumerate(pending):
        url = str(httpx.URL(GOOGLE + "/rss/articles/" + token, params=locale))
        raw = await google_bytes(client, "GET", url, "link_page", index + 1)
        stats["discovery_pages_examined"] += 1
        sg, ts = signature(raw, token, index + 1)
        inner = ["garturlreq", CONTEXT, token, ts, sg]
        envelopes.append(["Fbv4je", json.dumps(inner, separators=(",", ":")), None, str(index)])
        pages.append((title, url))
    if envelopes:
        raw = await google_bytes(client, "POST", RESOLVE, "resolution", len(envelopes) + 1,
                                 data={"f.req": json.dumps([envelopes], separators=(",", ":"))})
        pairs = resolved_pairs(raw, {str(index) for index in range(len(envelopes))})
        for index, (title, url) in enumerate(pages):
            retain(pairs[str(index)], title, url)
    return candidates, stats
