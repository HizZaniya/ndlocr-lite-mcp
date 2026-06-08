from pathlib import Path

from ndlocr_lite_mcp.ndlocr_lite import parse_xml_to_json

FIXTURES_DIR = Path(__file__).parent / "fixtures"


def test_parse_xml_returns_correct_structure():
    result = parse_xml_to_json(FIXTURES_DIR / "sample.xml", page_num=1)

    assert result["page"] == 1
    assert isinstance(result["text"], str)
    assert isinstance(result["regions"], list)


def test_parse_xml_regions_sorted_by_order():
    result = parse_xml_to_json(FIXTURES_DIR / "sample.xml", page_num=1)

    orders = [r["order"] for r in result["regions"]]
    assert orders == sorted(orders)


def test_parse_xml_text_is_lines_joined():
    result = parse_xml_to_json(FIXTURES_DIR / "sample.xml", page_num=1)

    assert result["text"] == "テスト行その一\nテスト行その二\nテスト行その三"


def test_parse_xml_region_fields():
    result = parse_xml_to_json(FIXTURES_DIR / "sample.xml", page_num=1)
    region = result["regions"][0]  # ORDER=0

    assert region["order"] == 0
    assert region["type"] == "本文"
    assert region["text"] == "テスト行その一"
    assert region["bbox"] == [100, 100, 400, 30]
    assert abs(region["conf"] - 0.920) < 1e-9


def test_parse_xml_page_num_is_passed_through():
    result = parse_xml_to_json(FIXTURES_DIR / "sample.xml", page_num=3)

    assert result["page"] == 3


def test_parse_xml_ignores_non_text_blocks():
    result = parse_xml_to_json(FIXTURES_DIR / "sample.xml", page_num=1)

    assert all(r.get("text") is not None for r in result["regions"])
    assert len(result["regions"]) == 3
