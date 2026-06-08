import subprocess
from pathlib import Path

import pytest

from ndlocr_lite_mcp.ndlocr_lite import parse_xml_to_json, run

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


def test_run_calls_correct_command(mocker, tmp_path):
    mock_run = mocker.patch("subprocess.run")
    mock_run.return_value = subprocess.CompletedProcess(args=[], returncode=0, stdout="", stderr="")
    source = tmp_path / "image.png"
    output_dir = tmp_path / "out"

    run(source, output_dir)

    mock_run.assert_called_once_with(
        ["ndlocr-lite", "--sourceimg", str(source), "--output", str(output_dir)],
        capture_output=True,
        text=True,
    )


def test_run_adds_viz_flag_when_requested(mocker, tmp_path):
    mock_run = mocker.patch("subprocess.run")
    mock_run.return_value = subprocess.CompletedProcess(args=[], returncode=0, stdout="", stderr="")

    run(tmp_path / "image.png", tmp_path / "out", viz=True)

    call_args = mock_run.call_args[0][0]
    assert "--viz" in call_args
    assert "True" in call_args


def test_run_adds_enable_tcy_flag_when_requested(mocker, tmp_path):
    mock_run = mocker.patch("subprocess.run")
    mock_run.return_value = subprocess.CompletedProcess(args=[], returncode=0, stdout="", stderr="")

    run(tmp_path / "image.png", tmp_path / "out", enable_tcy=True)

    call_args = mock_run.call_args[0][0]
    assert "--enable-tcy" in call_args


def test_run_raises_on_nonzero_exit(mocker, tmp_path):
    mock_run = mocker.patch("subprocess.run")
    mock_run.return_value = subprocess.CompletedProcess(
        args=[], returncode=1, stdout="", stderr="model error"
    )

    with pytest.raises(RuntimeError, match="ndlocr-lite failed"):
        run(tmp_path / "image.png", tmp_path / "out")
