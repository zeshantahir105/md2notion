"""Tests for md2notion converter."""

from __future__ import annotations

import itertools

import pytest

import json

from md2notion import convert, convert_to_jsonb, to_jsonb


_counter = itertools.count(1)


def stable_id() -> str:
    return f"00000000-0000-0000-0000-{next(_counter):012x}"


def strip_ids(blocks: list[dict]) -> list[dict]:
    """Remove ids for structural comparison."""
    result = []
    for block in blocks:
        cleaned = {k: v for k, v in block.items() if k != "id"}
        if "children" in cleaned and cleaned["children"]:
            cleaned["children"] = strip_ids(cleaned["children"])
        result.append(cleaned)
    return result


@pytest.fixture(autouse=True)
def reset_counter():
    global _counter
    _counter = itertools.count(1)
    yield


def test_heading_levels():
    blocks = convert("# H1\n## H2\n### H3", id_factory=stable_id)
    assert len(blocks) == 3
    assert blocks[0]["type"] == "heading"
    assert blocks[0]["props"]["level"] == 1
    assert blocks[1]["props"]["level"] == 2
    assert blocks[2]["props"]["level"] == 3


def test_paragraph():
    blocks = convert("Hello world", id_factory=stable_id)
    assert blocks[0]["type"] == "paragraph"
    assert blocks[0]["content"] == [{"type": "text", "text": "Hello world"}]


def test_blank_line_creates_nbsp_paragraph():
    blocks = convert("Line one\n\nLine two", id_factory=stable_id)
    assert len(blocks) == 3
    assert blocks[1]["type"] == "paragraph"
    assert blocks[1]["content"] == [{"type": "text", "text": "\u00a0"}]


def test_inline_formatting():
    blocks = convert("**bold** and *italic* and `code` and ~~strike~~", id_factory=stable_id)
    content = blocks[0]["content"]
    assert {"type": "text", "text": "bold", "styles": {"bold": True}} in content
    assert {"type": "text", "text": "italic", "styles": {"italic": True}} in content
    assert {"type": "text", "text": "code", "styles": {"code": True}} in content
    assert {"type": "text", "text": "strike", "styles": {"strike": True}} in content


def test_link():
    blocks = convert("[Example](https://example.com)", id_factory=stable_id)
    content = blocks[0]["content"]
    assert content[0]["type"] == "link"
    assert content[0]["href"] == "https://example.com"
    assert content[0]["content"] == [{"type": "text", "text": "Example"}]


def test_bullet_list():
    blocks = convert("- Item one\n- Item two", id_factory=stable_id)
    assert len(blocks) == 2
    assert blocks[0]["type"] == "bulletListItem"
    assert blocks[0]["content"] == [{"type": "text", "text": "Item one"}]


def test_nested_bullet_list():
    blocks = convert("- Parent\n  - Child", id_factory=stable_id)
    assert len(blocks) == 1
    assert blocks[0]["type"] == "bulletListItem"
    assert len(blocks[0]["children"]) == 1
    assert blocks[0]["children"][0]["type"] == "bulletListItem"
    assert blocks[0]["children"][0]["content"] == [{"type": "text", "text": "Child"}]


def test_numbered_list():
    blocks = convert("1. First\n2. Second", id_factory=stable_id)
    assert len(blocks) == 2
    assert blocks[0]["type"] == "numberedListItem"
    assert blocks[1]["type"] == "numberedListItem"


def test_code_block():
    blocks = convert("```python\nprint('hi')\n```", id_factory=stable_id)
    assert blocks[0]["type"] == "codeBlock"
    assert blocks[0]["props"]["language"] == "python"
    assert blocks[0]["content"] == "print('hi')"


def test_divider():
    blocks = convert("---", id_factory=stable_id)
    assert blocks[0]["type"] == "divider"
    assert "content" not in blocks[0]


def test_blockquote():
    blocks = convert("> Quoted text", id_factory=stable_id)
    assert blocks[0]["type"] == "quote"
    assert blocks[0]["content"] == [{"type": "text", "text": "Quoted text"}]


def test_table():
    md = "| A | B |\n|---|---|\n| 1 | 2 |"
    blocks = convert(md, id_factory=stable_id)
    assert blocks[0]["type"] == "table"
    content = blocks[0]["content"]
    assert content["type"] == "tableContent"
    assert content["headerRows"] == 1
    assert len(content["rows"]) == 2
    assert content["rows"][0]["cells"][0] == [{"type": "text", "text": "A"}]


def test_image():
    blocks = convert("![Alt text](https://example.com/img.png)", id_factory=stable_id)
    assert blocks[0]["type"] == "image"
    assert blocks[0]["props"]["url"] == "https://example.com/img.png"
    assert blocks[0]["props"]["caption"] == "Alt text"


def test_default_props():
    blocks = convert("Hello", id_factory=stable_id)
    props = blocks[0]["props"]
    assert props["textColor"] == "default"
    assert props["textAlignment"] == "left"
    assert props["backgroundColor"] == "default"


def test_empty_input():
    assert convert("") == []
    assert convert("   ") == []


def test_to_jsonb_is_compact():
    blocks = convert("# Title\n\nHello", id_factory=stable_id)
    payload = to_jsonb(blocks)
    assert payload == json.dumps(blocks, ensure_ascii=False, separators=(",", ":"))
    assert "\n" not in payload
    assert json.loads(payload) == blocks


def test_convert_to_jsonb_round_trip():
    markdown = "# Title\n\nHello **world**"
    blocks = convert(markdown, id_factory=stable_id)
    payload = to_jsonb(blocks)
    assert strip_ids(json.loads(payload)) == strip_ids(blocks)
