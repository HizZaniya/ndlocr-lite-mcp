import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path


def run(
    source_path: Path,
    output_dir: Path,
    *,
    viz: bool = False,
    enable_tcy: bool = False,
) -> None:
    cmd = ["ndlocr-lite", "--sourceimg", str(source_path), "--output", str(output_dir)]
    if viz:
        cmd += ["--viz", "True"]
    if enable_tcy:
        cmd += ["--enable-tcy"]
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"ndlocr-lite failed:\n{result.stderr}")


def parse_xml_to_json(xml_path: Path, page_num: int = 1) -> dict:
    tree = ET.parse(xml_path)
    root = tree.getroot()
    page_el = root.find("PAGE")
    if page_el is None:
        return {"page": page_num, "text": "", "regions": []}

    lines: list[dict] = []
    for textblock in page_el.findall("TEXTBLOCK"):
        for line in textblock.findall("LINE"):
            conf_str = line.get("CONF")
            lines.append(
                {
                    "order": int(line.get("ORDER", 0)),
                    "type": line.get("TYPE", ""),
                    "text": line.get("STRING", ""),
                    "bbox": [
                        int(line.get("X", 0)),
                        int(line.get("Y", 0)),
                        int(line.get("WIDTH", 0)),
                        int(line.get("HEIGHT", 0)),
                    ],
                    "conf": float(conf_str) if conf_str else None,
                }
            )

    lines.sort(key=lambda x: x["order"])
    text = "\n".join(line["text"] for line in lines)
    return {"page": page_num, "text": text, "regions": lines}
