"""Convert markdown-it inline tokens to BlockNote InlineContent."""

from __future__ import annotations

from typing import Any, Optional

from markdown_it.token import Token

from md2notion.blocks import IdFactory


def _text_node(text: str, styles: Optional[dict[str, bool]] = None) -> dict[str, Any]:
    node: dict[str, Any] = {"type": "text", "text": text}
    if styles:
        node["styles"] = styles
    return node


def _merge_styles(base: dict[str, bool], extra: dict[str, bool]) -> dict[str, bool]:
    merged = dict(base)
    merged.update(extra)
    return merged


def _parse_inline_tokens(tokens: list[Token]) -> list[dict[str, Any]]:
    """Parse a flat list of inline tokens into BlockNote inline content."""
    content: list[dict[str, Any]] = []
    style_stack: list[dict[str, bool]] = [{}]
    link_href: Optional[str] = None
    link_content: list[dict[str, Any]] = []

    i = 0
    while i < len(tokens):
        token = tokens[i]

        if token.type == "text":
            text = token.content
            if text:
                if link_href is not None:
                    link_content.append(_text_node(text, style_stack[-1] or None))
                else:
                    content.append(_text_node(text, style_stack[-1] or None))

        elif token.type == "code_inline":
            node = _text_node(token.content, _merge_styles(style_stack[-1], {"code": True}))
            if link_href is not None:
                link_content.append(node)
            else:
                content.append(node)

        elif token.type == "softbreak" or token.type == "hardbreak":
            node = _text_node("\n", style_stack[-1] or None)
            if link_href is not None:
                link_content.append(node)
            else:
                content.append(node)

        elif token.type == "strong_open":
            style_stack.append(_merge_styles(style_stack[-1], {"bold": True}))

        elif token.type == "strong_close":
            if len(style_stack) > 1:
                style_stack.pop()

        elif token.type == "em_open":
            style_stack.append(_merge_styles(style_stack[-1], {"italic": True}))

        elif token.type == "em_close":
            if len(style_stack) > 1:
                style_stack.pop()

        elif token.type == "s_open":
            style_stack.append(_merge_styles(style_stack[-1], {"strike": True}))

        elif token.type == "s_close":
            if len(style_stack) > 1:
                style_stack.pop()

        elif token.type == "link_open":
            link_href = token.attrGet("href") or ""
            link_content = []

        elif token.type == "link_close":
            if link_href is not None:
                content.append(
                    {
                        "type": "link",
                        "href": link_href,
                        "content": link_content or [_text_node(link_href)],
                    }
                )
            link_href = None
            link_content = []

        elif token.type == "image":
            alt = token.attrGet("alt") or token.content or ""
            node = _text_node(alt, style_stack[-1] or None)
            if link_href is not None:
                link_content.append(node)
            else:
                content.append(node)

        i += 1

    return content if content else [_text_node("")]


def parse_inline(
    tokens: list[Token],
    *,
    id_factory: Optional[IdFactory] = None,
) -> list[dict[str, Any]]:
    """Parse inline tokens from a block's children into BlockNote content."""
    del id_factory  # reserved for future use
    return _parse_inline_tokens(tokens)


def inline_from_text(text: str) -> list[dict[str, Any]]:
    """Create inline content from plain text."""
    if not text:
        return [_text_node("")]
    return [_text_node(text)]
