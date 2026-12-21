"""Unit tests for grounded passage selection and copy-group detection."""
from app.evidence_passages import CapturedPage, group_copies, select_passages
from test_evidence_capture import PAGE_URL


def _page_obj(text: str, *, requested_url: str = PAGE_URL, final_url: str = PAGE_URL, page_index: int = 0) -> CapturedPage:
    return CapturedPage(
        status="ok",
        reason=None,
        message="Captured",
        requested_url=requested_url,
        final_url=final_url,
        source_domain="apnews.com",
        fetched_at="2026-12-20T00:00:00Z",
        text=text,
        page_index=page_index,
    )


def test_select_passages_returns_exact_source_offsets_and_copy_groups():
    text = "Lead note. Delhi is in India. Its administration runs local services."
    page0 = _page_obj(text, final_url="https://apnews.com/article/a", page_index=0)
    page1 = _page_obj(text, requested_url="https://apnews.com/article/b", final_url="https://apnews.com/article/b", page_index=1)
    problems = []
    selected, copy_groups = select_passages("Delhi is in India.", [page0], problems)
    assert problems == []
    assert len(copy_groups) == 1
    assert 1 <= len(selected) <= 3
    for p in selected:
        assert page0.text[p.start:p.end] == p.text
        assert "Delhi is in India." in p.text
    groups = group_copies([page0, page1])
    assert len(groups) == 1
    assert groups[0].page_indexes == [0, 1]
    assert groups[0].independence == "not_established"


def test_select_passages_returns_empty_for_unrelated_page():
    page = _page_obj("Oranges grow best in sunny citrus orchards across warm coastal valleys.")
    problems = []
    selected, copy_groups = select_passages("Delhi is in India.", [page], problems)
    assert problems == []
    assert len(copy_groups) == 1
    assert selected == []


def test_select_passages_reports_selection_limit_over_400_sentences():
    text = "Delhi India reported a measurement. " * 405
    page = _page_obj(text)
    problems = []
    selected, copy_groups = select_passages("Delhi is in India.", [page], problems)
    assert len(copy_groups) == 1
    assert selected == []
    assert [p.reason for p in problems] == ["selection_limit"]


def test_select_passages_bounded_non_overlapping_with_negation_numbers_dates():
    quotes = [f"Delhi did not open {n} labs on 30 November 2026." for n in [20, 21, 22, 23]]
    page = _page_obj(" ".join(quotes))
    problems = []
    selected, copy_groups = select_passages("Delhi did not open 20 labs on 30 November 2026.", [page], problems)
    assert problems == []
    assert len(copy_groups) == 1
    assert len(selected) == 3
    for idx, p in enumerate(selected):
        assert p.text in quotes
        assert p.tag == f"[E{idx + 1}]"
        assert len(p.text) <= 1200
        assert all(p.end <= o.start or p.start >= o.end for o in selected if o != p)
