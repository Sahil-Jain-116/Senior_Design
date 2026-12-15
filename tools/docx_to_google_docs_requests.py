#!/usr/bin/env python3
"""Emit Google Docs batchUpdate requests for the revised RFA DOCX."""

import json
import sys
from pathlib import Path
from zipfile import ZipFile
from xml.etree import ElementTree as ET


W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
W = f"{{{W_NS}}}"


def paragraph_style(paragraph: ET.Element, index: int) -> str | None:
    if index == 0:
        return "TITLE"
    if index == 1:
        return "SUBTITLE"
    style_node = paragraph.find(f"{W}pPr/{W}pStyle")
    if style_node is None:
        return None
    value = style_node.get(f"{W}val")
    return {"Heading1": "HEADING_1", "Heading2": "HEADING_2"}.get(value)


def list_preset(paragraph: ET.Element) -> str | None:
    style_node = paragraph.find(f"{W}pPr/{W}pStyle")
    if style_node is None:
        return None
    value = style_node.get(f"{W}val")
    if value == "ListBullet":
        return "BULLET_DISC_CIRCLE_SQUARE"
    if value == "ListNumber":
        return "NUMBERED_DECIMAL_ALPHA_ROMAN"
    return None


def contiguous_ranges(items: list[dict], key: str) -> list[dict]:
    ranges: list[dict] = []
    current = None
    for item in items:
        value = item[key]
        if value is None:
            current = None
            continue
        if current and current["value"] == value and current["end"] == item["start"]:
            current["end"] = item["end"]
        else:
            current = {"value": value, "start": item["start"], "end": item["end"]}
            ranges.append(current)
    return ranges


def main() -> None:
    if len(sys.argv) != 4:
        raise SystemExit("usage: docx_to_google_docs_requests.py DOCX OLD_END_INDEX TAB_ID")

    docx_path = Path(sys.argv[1])
    old_end_index = int(sys.argv[2])
    tab_id = sys.argv[3]
    with ZipFile(docx_path) as archive:
        root = ET.fromstring(archive.read("word/document.xml"))

    paragraphs = []
    cursor = 1
    for index, paragraph in enumerate(root.findall(f"./{W}body/{W}p")):
        text = "".join(node.text or "" for node in paragraph.iter(f"{W}t"))
        if not text:
            continue
        start = cursor
        cursor += len(text) + 1
        paragraphs.append(
            {
                "text": text,
                "start": start,
                "end": cursor,
                "style": paragraph_style(paragraph, index),
                "list": list_preset(paragraph),
            }
        )

    full_text = "\n".join(item["text"] for item in paragraphs) + "\n"
    requests = [
        {
            "deleteContentRange": {
                "range": {"startIndex": 1, "endIndex": old_end_index - 1, "tabId": tab_id}
            }
        },
        {"insertText": {"location": {"index": 1, "tabId": tab_id}, "text": full_text}},
    ]

    for item in paragraphs:
        if item["style"]:
            requests.append(
                {
                    "updateParagraphStyle": {
                        "range": {
                            "startIndex": item["start"],
                            "endIndex": item["end"],
                            "tabId": tab_id,
                        },
                        "paragraphStyle": {"namedStyleType": item["style"]},
                        "fields": "namedStyleType",
                    }
                }
            )

    for item in contiguous_ranges(paragraphs, "list"):
        requests.append(
            {
                "createParagraphBullets": {
                    "range": {
                        "startIndex": item["start"],
                        "endIndex": item["end"],
                        "tabId": tab_id,
                    },
                    "bulletPreset": item["value"],
                }
            }
        )

    team_label = next(item for item in paragraphs if item["text"] == "Team Members")
    requests.append(
        {
            "updateTextStyle": {
                "range": {
                    "startIndex": team_label["start"],
                    "endIndex": team_label["end"] - 1,
                    "tabId": tab_id,
                },
                "textStyle": {"bold": True},
                "fields": "bold",
            }
        }
    )

    print(json.dumps({"requests": requests, "paragraph_count": len(paragraphs)}))


if __name__ == "__main__":
    main()
