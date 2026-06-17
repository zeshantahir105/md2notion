"""Convert Markdown to BlockNote-compatible JSON blocks."""

from __future__ import annotations

from typing import Any, Optional

from markdown_it import MarkdownIt
from markdown_it.token import Token
from mdit_py_plugins.gfm import gfm_plugin

from md2notion.blocks import (
    IdFactory,
    make_bullet_item,
    make_code_block,
    make_divider,
    make_empty_paragraph,
    make_heading,
    make_image,
    make_numbered_item,
    make_paragraph,
    make_quote,
    make_table,
)
from md2notion.inline import parse_inline


def _create_parser() -> MarkdownIt:
    return (
        MarkdownIt("commonmark", {"breaks": True, "html": False})
        .enable("table")
        .use(gfm_plugin)
    )


def _collect_inline_tokens(tokens: list[Token], start: int) -> tuple[list[Token], int]:
    inline_tokens: list[Token] = []
    i = start
    while i < len(tokens):
        if tokens[i].type == "inline":
            inline_tokens.extend(tokens[i].children or [])
            return inline_tokens, i + 1
        i += 1
    return inline_tokens, i


def _find_matching_close(tokens: list[Token], start: int, open_type: str, close_type: str) -> int:
    depth = 0
    for i in range(start, len(tokens)):
        if tokens[i].type == open_type:
            depth += 1
        elif tokens[i].type == close_type:
            depth -= 1
            if depth == 0:
                return i
    return len(tokens) - 1


def _parse_table(
    tokens: list[Token],
    start: int,
    *,
    id_factory: Optional[IdFactory] = None,
) -> tuple[dict, int]:
    end = _find_matching_close(tokens, start, "table_open", "table_close")
    rows: list[dict[str, list[list[dict]]]] = []
    num_cols = 0
    header_rows = 0
    in_header = False

    i = start + 1
    while i < end:
        token = tokens[i]
        if token.type == "thead_open":
            in_header = True
            if header_rows == 0:
                header_rows = 1
        elif token.type == "thead_close":
            in_header = False
        elif token.type == "tr_open":
            cells: list[list[dict]] = []
            i += 1
            while i < end and tokens[i].type != "tr_close":
                if tokens[i].type in ("th_open", "td_open"):
                    inline_tokens, i = _collect_inline_tokens(tokens, i + 1)
                    cells.append(parse_inline(inline_tokens, id_factory=id_factory))
                i += 1
            rows.append({"cells": cells})
            num_cols = max(num_cols, len(cells))
        i += 1

    table_content = {
        "type": "tableContent",
        "columnWidths": [None] * num_cols,
        "rows": rows,
    }
    if header_rows:
        table_content["headerRows"] = header_rows

    return make_table(table_content, id_factory=id_factory), end + 1


def _process_blocks(
    tokens: list[Token],
    *,
    id_factory: Optional[IdFactory] = None,
) -> list[dict]:
    blocks: list[dict] = []
    i = 0

    while i < len(tokens):
        token = tokens[i]

        if token.type == "heading_open":
            level = int(token.tag[1])
            inline_tokens, i = _collect_inline_tokens(tokens, i + 1)
            content = parse_inline(inline_tokens, id_factory=id_factory)
            blocks.append(make_heading(content, level, id_factory=id_factory))
            i += 1  # skip heading_close
            continue

        if token.type == "paragraph_open":
            inline_tokens, next_i = _collect_inline_tokens(tokens, i + 1)
            i = next_i + 1  # skip paragraph_close

            # Standalone image paragraph
            if (
                len(inline_tokens) == 1
                and inline_tokens[0].type == "image"
            ):
                img = inline_tokens[0]
                blocks.append(
                    make_image(
                        img.attrGet("src") or "",
                        caption=img.attrGet("alt") or img.content or "",
                        name=img.attrGet("alt") or img.content or "",
                        id_factory=id_factory,
                    )
                )
                continue

            content = parse_inline(inline_tokens, id_factory=id_factory)
            blocks.append(make_paragraph(content, id_factory=id_factory))
            continue

        if token.type == "bullet_list_open":
            end = _find_matching_close(tokens, i, "bullet_list_open", "bullet_list_close")
            list_blocks, _ = _process_list(tokens, i + 1, end, list_type="bullet", id_factory=id_factory)
            blocks.extend(list_blocks)
            i = end + 1
            continue

        if token.type == "ordered_list_open":
            end = _find_matching_close(tokens, i, "ordered_list_open", "ordered_list_close")
            list_blocks, _ = _process_list(tokens, i + 1, end, list_type="ordered", id_factory=id_factory)
            blocks.extend(list_blocks)
            i = end + 1
            continue

        if token.type == "blockquote_open":
            end = _find_matching_close(tokens, i, "blockquote_open", "blockquote_close")
            inner_tokens = tokens[i + 1 : end]
            inner_blocks = _process_blocks(inner_tokens, id_factory=id_factory)
            for inner in inner_blocks:
                if inner["type"] == "paragraph":
                    blocks.append(
                        make_quote(inner.get("content", []), id_factory=id_factory)
                    )
                else:
                    blocks.append(inner)
            i = end + 1
            continue

        if token.type == "fence":
            language = token.info.strip() if token.info else ""
            blocks.append(
                make_code_block(token.content.rstrip("\n"), language=language, id_factory=id_factory)
            )
            i += 1
            continue

        if token.type == "hr":
            blocks.append(make_divider(id_factory=id_factory))
            i += 1
            continue

        if token.type == "table_open":
            table_block, i = _parse_table(tokens, i, id_factory=id_factory)
            blocks.append(table_block)
            continue

        i += 1

    return blocks


def _process_list(
    tokens: list[Token],
    start: int,
    end: int,
    *,
    list_type: str,
    id_factory: Optional[IdFactory] = None,
) -> tuple[list[dict], int]:
    items: list[dict] = []
    i = start

    while i < end:
        token = tokens[i]
        if token.type != "list_item_open":
            i += 1
            continue

        item_end = _find_matching_close(tokens, i, "list_item_open", "list_item_close")
        item_tokens = tokens[i + 1 : item_end]

        content: list[dict] = []
        children: list[dict] = []
        j = 0
        while j < len(item_tokens):
            t = item_tokens[j]
            if t.type == "paragraph_open":
                inline_tokens, j = _collect_inline_tokens(item_tokens, j + 1)
                content = parse_inline(inline_tokens, id_factory=id_factory)
                j += 1
            elif t.type in ("bullet_list_open", "ordered_list_open"):
                open_type = t.type
                close_type = open_type.replace("_open", "_close")
                nested_end = _find_matching_close(item_tokens, j, open_type, close_type)
                nested_type = "bullet" if open_type == "bullet_list_open" else "ordered"
                nested_items, _ = _process_list(
                    item_tokens, j + 1, nested_end, list_type=nested_type, id_factory=id_factory
                )
                children.extend(nested_items)
                j = nested_end + 1
            else:
                j += 1

        if list_type == "bullet":
            items.append(
                make_bullet_item(content, children=children or None, id_factory=id_factory)
            )
        else:
            items.append(
                make_numbered_item(content, children=children or None, id_factory=id_factory)
            )
        i = item_end + 1

    return items, end


def convert(
    markdown: str,
    *,
    id_factory: Optional[IdFactory] = None,
) -> list[dict[str, Any]]:
    """Parse markdown and return a BlockNote block array."""
    if not markdown.strip():
        return []

    # Handle blank lines by splitting on them
    lines = markdown.split("\n")
    blocks: list[dict] = []
    chunk_lines: list[str] = []

    def flush_chunk() -> None:
        nonlocal chunk_lines
        if not chunk_lines:
            return
        chunk_md = "\n".join(chunk_lines)
        parser = _create_parser()
        tokens = parser.parse(chunk_md)
        blocks.extend(_process_blocks(tokens, id_factory=id_factory))
        chunk_lines = []

    for line in lines:
        if line.strip() == "":
            flush_chunk()
            blocks.append(make_empty_paragraph(id_factory=id_factory))
        else:
            chunk_lines.append(line)

    flush_chunk()
    return blocks
