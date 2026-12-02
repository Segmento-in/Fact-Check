"""Explicit publisher metadata only; no URL/date guessing or script execution."""
from datetime import datetime
from html.parser import HTMLParser
import json
from urllib.parse import urljoin

from app.extraction.safe_fetcher import validate_article_url


class PageMetadata(HTMLParser):
    def __init__(self, final_url):
        super().__init__(convert_charrefs=True)
        self.final_url = str(validate_article_url(final_url))
        self.dates = set()
        self.canonicals = set()
        self.json_parts = None
        self.json_size = 0

    def publication(self, value):
        if isinstance(value, str) and len(value) <= 100 and value[:4].isdigit() and value[4:5] == "-":
            try:
                self.dates.add(datetime.fromisoformat(value.strip().replace("Z", "+00:00")).date().isoformat())
            except ValueError:
                pass

    def link(self, value):
        if not isinstance(value, str) or len(value) > 2048 or "\\" in value or any(ord(c) < 32 or ord(c) == 127 for c in value):
            return None
        try:
            return str(validate_article_url(urljoin(self.final_url, value)))
        except ValueError:
            return None

    def handle_starttag(self, tag, attributes):
        attrs = dict(attributes)
        if tag == "meta":
            name = (attrs.get("property") or attrs.get("itemprop") or attrs.get("name") or "").lower()
            if name in {"article:published_time", "datepublished", "pubdate"}:
                self.publication(attrs.get("content"))
        elif tag == "link" and "canonical" in (attrs.get("rel") or "").lower().split():
            value = self.link(attrs.get("href"))
            if value is not None:
                self.canonicals.add(value)
        elif tag == "script" and (attrs.get("type") or "").lower() == "application/ld+json":
            self.json_parts, self.json_size = [], 0

    def handle_data(self, data):
        if self.json_parts is not None:
            self.json_size += len(data)
            if self.json_size <= 65536:
                self.json_parts.append(data)

    def handle_endtag(self, tag):
        if tag != "script" or self.json_parts is None:
            return
        parts, self.json_parts = self.json_parts, None
        if self.json_size > 65536:
            return
        try:
            data = json.loads("".join(parts))
        except (ValueError, TypeError, RecursionError):
            return
        pending = data if isinstance(data, list) else [data]
        objects = []
        # ponytail: 64 KiB/100 JSON-LD objects, explicit current-page publication only; revisit on measured missing publisher dates, never infer from modified dates or URLs.
        while pending and len(objects) <= 100:
            value = pending.pop()
            if isinstance(value, dict):
                objects.append(value)
                graph = value.get("@graph")
                if isinstance(graph, list):
                    pending.extend(graph)
        if pending or len(objects) > 100:
            return
        for value in objects:
            types = value.get("@type", [])
            types = [types] if isinstance(types, str) else types
            if not isinstance(types, list) or not any(t in {"Article", "NewsArticle", "ReportageNewsArticle"} for t in types if isinstance(t, str)):
                continue
            main = value.get("mainEntityOfPage")
            main = main.get("@id") if isinstance(main, dict) else main
            identifiers = [value.get("url"), value.get("@id"), main]
            if any(self.link(identifier) == self.final_url for identifier in identifiers if isinstance(identifier, str)):
                self.publication(value.get("datePublished"))


def read_page_metadata(raw, final_url):
    parser = PageMetadata(final_url)
    try:
        parser.feed(raw.decode("utf-8", errors="replace"))
        parser.close()
    except (ValueError, TypeError, RecursionError, AssertionError):
        return None, None
    return (next(iter(parser.dates)) if len(parser.dates) == 1 else None,
            next(iter(parser.canonicals)) if len(parser.canonicals) == 1 else None)
