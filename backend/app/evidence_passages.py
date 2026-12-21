"""Bounded lexical passage selection, exact grounding and conservative copy groups."""
from typing import Literal

from pydantic import Field

from app.claim_extraction import ClaimRecord, StrictModel, sentences
from app.evidence_capture import CaptureResponse
from app.evidence_search import SearchResponse
from app.evidence_shared import TOKEN_PATTERN
import re


class CapturedPage(CaptureResponse):
    page_index: int
    source_domain: str
    copy_group_id: str | None = None


class Passage(StrictModel):
    tag: str
    text: str
    start: int
    end: int
    page_index: int
    requested_url: str
    final_url: str
    canonical_url: str | None
    source_domain: str
    page_date: str | None
    fetched_at: str
    copy_group_id: str


class CopyGroup(StrictModel):
    id: str
    page_indexes: list[int]
    basis: Literal["single_page", "identical_text_or_final_url"]
    independence: Literal["not_established"] = "not_established"


class PageProblem(StrictModel):
    url: str | None
    reason: str
    message: str


class RetrievalResponse(StrictModel):
    status: Literal["ok", "could_not_finish"]
    outcome: Literal["passages_found", "no_usable_passages", "partial"] | None
    reason: str | None = None
    message: str
    content_id: str | None = None
    claim: ClaimRecord | None = None
    review_warnings_acknowledged: bool = False
    origin_status: Literal["known", "unknown"] = "unknown"
    discovery: SearchResponse | None = None
    pages: list[CapturedPage] = Field(default_factory=list)
    passages: list[Passage] = Field(default_factory=list)
    copy_groups: list[CopyGroup] = Field(default_factory=list)
    problems: list[PageProblem] = Field(default_factory=list)
    excluded_pages: list[PageProblem] = Field(default_factory=list)
    attempted_pages: int = 0
    candidate_limit_reached: bool = False
    selection_method: Literal["lexical_exact_overlap"] = "lexical_exact_overlap"
    selection_limit: str = "English lexical overlap can miss useful passages. Copy Groups do not establish independence. No truth judgment."


FUNCTION_WORDS = frozenset("a an the is are was were be been being of to in on at by for with as and or but that this it its has have had do does did from into than then there their they he she we you i which who whom whose these those".split())


def tokens(text):
    return {word.casefold() for word in re.findall(TOKEN_PATTERN, text) if word.casefold() not in FUNCTION_WORDS}


def ranked_windows(claim_text, page):
    chunks = sentences(page.text)
    if len(chunks) > 400:
        raise ValueError("selection_limit")
    claim_tokens = tokens(claim_text)
    if not claim_tokens:
        return []
    windows = []
    # ponytail: English exact-token overlap, 400 sentences and 1200-character windows; revisit with held-out relevance/recall results before unattended retrieval.
    for index, first in enumerate(chunks):
        for last in chunks[index:index + 2]:
            start, end = first["start"], last["end"]
            quote = page.text[start:end]
            overlap = len(claim_tokens & tokens(quote))
            if len(quote) <= 1200 and overlap >= min(2, len(claim_tokens)):
                windows.append((overlap, end - start, page.page_index, start, end))
    return windows


def group_copies(pages):
    """Connected components, bounded by three pages; canonical metadata is not proof."""
    remaining = set(range(len(pages)))
    groups = []
    while remaining:
        members = {min(remaining)}
        while True:
            linked = {i for i in remaining - members if any(
                pages[i].final_url == pages[j].final_url or pages[i].text == pages[j].text for j in members)}
            if not linked:
                break
            members.update(linked)
        remaining.difference_update(members)
        group_id = "G" + str(len(groups) + 1)
        for index in members:
            pages[index].copy_group_id = group_id
        groups.append(CopyGroup(id=group_id, page_indexes=sorted(members),
                               basis="single_page" if len(members) == 1 else "identical_text_or_final_url"))
    return groups


def select_passages(claim_text, pages, problems):
    groups = group_copies(pages)
    windows = []
    for page in pages:
        try:
            windows.extend(ranked_windows(claim_text, page))
        except ValueError:
            problems.append(PageProblem(url=page.requested_url, reason="selection_limit",
                                        message="Page exceeds the bounded sentence-selection limit; no truncated selection was made."))
    windows.sort(key=lambda value: (-value[0], *value[1:]))
    selected = []
    for _, _, page_index, start, end in windows:
        if any(p.page_index == page_index and start < p.end and end > p.start for p in selected):
            continue
        page = pages[page_index]
        selected.append(Passage(tag="[E" + str(len(selected) + 1) + "]", text=page.text[start:end],
            start=start, end=end, page_index=page_index, requested_url=page.requested_url, final_url=page.final_url,
            canonical_url=page.canonical_url, source_domain=page.source_domain, page_date=page.page_date,
            fetched_at=page.fetched_at, copy_group_id=page.copy_group_id))
        if len(selected) == 3:
            break
    return selected, groups
