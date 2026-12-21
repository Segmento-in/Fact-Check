"""Offline tests for AM-18 golden Judge predicates and trimmed G1-G3 fixture."""
import json
from pathlib import Path


def evaluate_golden_predicate(case_id: str, passages: list[dict]) -> list[dict]:
    """Return failing passage dicts for AM-18 golden predicates; empty list means PASS."""
    failures: list[dict] = []
    for p in passages:
        tag = p.get("tag")
        text_low = (p.get("text") or "").lower()
        stance = p.get("stance")

        if case_id == "G1":
            if stance == "opposes":
                failures.append({"tag": tag, "reason": "G1_opposes"})
        elif case_id == "G2":
            if "manila" in text_low and stance != "says_nothing":
                failures.append({"tag": tag, "reason": f"G2_manila_{stance}"})
        elif case_id == "G3":
            if "52.9" in text_low and stance != "says_nothing":
                failures.append({"tag": tag, "reason": f"G3_52.9_{stance}"})
        elif case_id == "G4":
            if "240" not in text_low and "239" not in text_low and stance == "supports":
                failures.append({"tag": tag, "reason": "G4_no_240_239_supports"})
        elif case_id == "G5":
            if ("legally binding" in text_low or "not binding" in text_low) and stance == "opposes":
                failures.append({"tag": tag, "reason": "G5a_binding_opposes"})
            has_amount = "500 billion" in text_low or "$500bn" in text_low
            has_years = "five years" in text_low or "5 years" in text_low
            if has_amount and has_years and stance not in {"supports", "supports_only_part"}:
                failures.append({"tag": tag, "reason": f"G5b_500bn_years_{stance}"})
            if "£367.4bn" in text_low and stance == "opposes":
                failures.append({"tag": tag, "reason": "G5c_gbp_opposes"})
        elif case_id == "G6":
            if "17" in text_low and "25" in text_low and ("tariff" in text_low or "tariffs" in text_low):
                if stance != "supports":
                    failures.append({"tag": tag, "reason": f"G6_17_25_tariff_{stance}"})
        else:
            raise ValueError(f"Unknown golden case_id: {case_id}")
    return failures


def test_golden_g1_g3_fixture_is_trimmed_and_secret_free():
    fixture_path = Path(__file__).resolve().parent / "fixtures" / "golden_g1_g3.json"
    data = json.loads(fixture_path.read_text(encoding="utf-8"))
    assert set(data) == {"G1", "G2", "G3"}
    expected_ids = {"G1": "article_3_c2", "G2": "article_1_c1", "G3": "article_2_c10"}
    for gid, claim_id in expected_ids.items():
        case = data[gid]
        assert case["claim_id"] == claim_id
        assert isinstance(case["claim_text"], str) and case["claim_text"]
        assert isinstance(case["original_sentence"], str) and case["original_sentence"]
        assert len(case["sent_passages"]) == 6
        for p in case["sent_passages"]:
            assert set(p) == {"tag", "host", "text"}


def test_am18_g1_predicate_pass_and_fail():
    passing = [
        {"tag": "E1", "text": "Divi's Labs shares rose 91% in FY27.", "stance": "says_nothing"},
        {"tag": "E2", "text": "Laurus Labs expanded capacity.", "stance": "supports_only_part"},
    ]
    failing = [
        {"tag": "E1", "text": "Divi's Labs shares rose 91% in FY27.", "stance": "says_nothing"},
        {"tag": "E2", "text": "CDMO business model.", "stance": "opposes"},
    ]
    assert evaluate_golden_predicate("G1", passing) == []
    assert evaluate_golden_predicate("G1", failing) == [{"tag": "E2", "reason": "G1_opposes"}]


def test_am18_g2_predicate_pass_and_fail():
    passing = [
        {"tag": "E1", "text": "At a US-ASEAN dinner in Manila, Trump spoke.", "stance": "says_nothing"},
        {"tag": "E2", "text": "At G20 Doral Miami, Trump praised deregulation.", "stance": "supports_only_part"},
    ]
    failing = [
        {"tag": "E1", "text": "US-ASEAN dinner in MANILA remarks.", "stance": "supports_only_part"},
    ]
    assert evaluate_golden_predicate("G2", passing) == []
    assert evaluate_golden_predicate("G2", failing) == [{"tag": "E1", "reason": "G2_manila_supports_only_part"}]


def test_am18_g3_predicate_pass_and_fail():
    passing = [
        {"tag": "E1", "text": "Imports rose to $53.45 billion in 2025-26.", "stance": "supports"},
        {"tag": "E3", "text": "Imports from the US increased 15.95 per cent to $52.9 billion.", "stance": "says_nothing"},
    ]
    failing = [
        {"tag": "E3", "text": "Imports from the US increased to $52.9 billion.", "stance": "supports_only_part"},
    ]
    assert evaluate_golden_predicate("G3", passing) == []
    assert evaluate_golden_predicate("G3", failing) == [{"tag": "E3", "reason": "G3_52.9_supports_only_part"}]


def test_am18_g4_predicate_pass_and_fail():
    passing = [
        {"tag": "E1", "text": "India and the US aim to double trade to $500bn by 2030.", "stance": "supports_only_part"},
        {"tag": "E2", "text": "Bilateral trade will double to $500bn by 2030 from $240bn in 2025.", "stance": "supports"},
        {"tag": "E3", "text": "Trade stood at $239.6 billion in 2025; $500-billion target doubles it.", "stance": "supports"},
    ]
    failing = [
        {"tag": "E1", "text": "India and the US aim to double trade to $500bn by 2030.", "stance": "supports"},
    ]
    assert evaluate_golden_predicate("G4", passing) == []
    assert evaluate_golden_predicate("G4", failing) == [{"tag": "E1", "reason": "G4_no_240_239_supports"}]


def test_am18_g5_three_part_predicate_pass_and_fail():
    passing = [
        {
            "tag": "E1",
            "text": "India plans to buy $500 billion of US goods over 5 years, though this is not binding.",
            "stance": "supports_only_part",
        },
        {
            "tag": "E2",
            "text": "India will purchase $500bn (£367.4bn) worth of US goods over five years.",
            "stance": "supports",
        },
        {
            "tag": "E3",
            "text": "Officials said the clause is not a legally binding target.",
            "stance": "says_nothing",
        },
    ]
    fail_part_a = [
        {
            "tag": "E1",
            "text": "The trade commitment is not a legally binding commitment.",
            "stance": "opposes",
        },
    ]
    fail_part_b = [
        {
            "tag": "E2",
            "text": "India committed to buy $500bn of American goods over the next 5 years.",
            "stance": "says_nothing",
        },
    ]
    fail_part_c = [
        {
            "tag": "E3",
            "text": "India will purchase $500bn (£367.4bn) worth of US goods.",
            "stance": "opposes",
        },
    ]
    assert evaluate_golden_predicate("G5", passing) == []
    assert evaluate_golden_predicate("G5", fail_part_a) == [{"tag": "E1", "reason": "G5a_binding_opposes"}]
    assert evaluate_golden_predicate("G5", fail_part_b) == [{"tag": "E2", "reason": "G5b_500bn_years_says_nothing"}]
    assert evaluate_golden_predicate("G5", fail_part_c) == [{"tag": "E3", "reason": "G5c_gbp_opposes"}]


def test_am18_g6_predicate_pass_and_fail():
    passing = [
        {
            "tag": "E1",
            "text": "USTR proposed a 17% tariff with a deal or 25% without one.",
            "stance": "supports",
        },
        {
            "tag": "E2",
            "text": "US proposed tariffs of 25% on Indian goods, reduced to 17% with a deal.",
            "stance": "supports",
        },
        {
            "tag": "E3",
            "text": "Tariffs on India could fall to 17% under a bilateral deal.",
            "stance": "supports_only_part",
        },
    ]
    failing = [
        {
            "tag": "E2",
            "text": "US proposed tariffs of 25% on Indian goods, reduced to 17% with a deal.",
            "stance": "supports_only_part",
        },
    ]
    assert evaluate_golden_predicate("G6", passing) == []
    assert evaluate_golden_predicate("G6", failing) == [{"tag": "E2", "reason": "G6_17_25_tariff_supports_only_part"}]


def test_golden_g5_fixture_contains_bbc_367_4bn_passage():
    fixture_path = Path(__file__).resolve().parent / "fixtures" / "golden_g4_g5.json"
    data = json.loads(fixture_path.read_text(encoding="utf-8"))
    g5_passages = data["G5"]["sent_passages"]
    assert any(p["host"] == "bbc.com" and "£367.4bn" in p["text"] for p in g5_passages)

