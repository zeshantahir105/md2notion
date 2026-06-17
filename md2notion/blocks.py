"""BlockNote block factory functions."""

from __future__ import annotations

import uuid
from typing import Any, Callable, Optional

IdFactory = Callable[[], str]

__all__ = [
    "IdFactory",
    "make_paragraph",
    "make_empty_paragraph",
    "make_heading",
    "make_bullet_item",
    "make_numbered_item",
    "make_quote",
    "make_code_block",
    "make_divider",
    "make_image",
    "make_table",
]

_default_id_factory: IdFactory = lambda: str(uuid.uuid4())


def _new_id(id_factory: Optional[IdFactory] = None) -> str:
    return (id_factory or _default_id_factory)()


def default_text_props(*, text_alignment: str = "left") -> dict[str, str]:
    return {
        "textColor": "default",
        "textAlignment": text_alignment,
        "backgroundColor": "default",
    }


def _block(
    block_type: str,
    *,
    props: Optional[dict[str, Any]] = None,
    content: Any = None,
    children: Optional[list[dict]] = None,
    id_factory: Optional[IdFactory] = None,
) -> dict:
    block: dict[str, Any] = {
        "id": _new_id(id_factory),
        "type": block_type,
        "props": props or {},
        "children": children or [],
    }
    if content is not None:
        block["content"] = content
    return block


def make_paragraph(
    content: list[dict],
    *,
    text_alignment: str = "left",
    id_factory: Optional[IdFactory] = None,
) -> dict:
    return _block(
        "paragraph",
        props=default_text_props(text_alignment=text_alignment),
        content=content,
        id_factory=id_factory,
    )


def make_empty_paragraph(
    *,
    text_alignment: str = "left",
    id_factory: Optional[IdFactory] = None,
) -> dict:
    return make_paragraph(
        [{"type": "text", "text": "\u00a0"}],
        text_alignment=text_alignment,
        id_factory=id_factory,
    )


def make_heading(
    content: list[dict],
    level: int,
    *,
    text_alignment: str = "left",
    id_factory: Optional[IdFactory] = None,
) -> dict:
    props = default_text_props(text_alignment=text_alignment)
    props["level"] = level
    props["isToggleable"] = False
    return _block("heading", props=props, content=content, id_factory=id_factory)


def make_bullet_item(
    content: list[dict],
    *,
    children: Optional[list[dict]] = None,
    text_alignment: str = "left",
    id_factory: Optional[IdFactory] = None,
) -> dict:
    return _block(
        "bulletListItem",
        props=default_text_props(text_alignment=text_alignment),
        content=content,
        children=children,
        id_factory=id_factory,
    )


def make_numbered_item(
    content: list[dict],
    *,
    children: Optional[list[dict]] = None,
    text_alignment: str = "left",
    id_factory: Optional[IdFactory] = None,
) -> dict:
    return _block(
        "numberedListItem",
        props=default_text_props(text_alignment=text_alignment),
        content=content,
        children=children,
        id_factory=id_factory,
    )


def make_quote(
    content: list[dict],
    *,
    text_alignment: str = "left",
    id_factory: Optional[IdFactory] = None,
) -> dict:
    return _block(
        "quote",
        props=default_text_props(text_alignment=text_alignment),
        content=content,
        id_factory=id_factory,
    )


def make_code_block(
    code: str,
    *,
    language: str = "",
    id_factory: Optional[IdFactory] = None,
) -> dict:
    return _block(
        "codeBlock",
        props={"language": language},
        content=code,
        id_factory=id_factory,
    )


def make_divider(*, id_factory: Optional[IdFactory] = None) -> dict:
    return _block("divider", props={}, id_factory=id_factory)


def make_image(
    url: str,
    *,
    caption: str = "",
    name: str = "",
    id_factory: Optional[IdFactory] = None,
) -> dict:
    return _block(
        "image",
        props={
            "url": url,
            "caption": caption,
            "name": name or caption,
            "showPreview": True,
            "previewWidth": 512,
            "textAlignment": "left",
        },
        id_factory=id_factory,
    )


def make_table(
    table_content: dict,
    *,
    id_factory: Optional[IdFactory] = None,
) -> dict:
    return _block("table", props={}, content=table_content, id_factory=id_factory)
