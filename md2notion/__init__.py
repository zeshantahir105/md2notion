"""Convert Markdown to BlockNote-compatible JSON blocks."""

from __future__ import annotations

import json

from md2notion.blocks import IdFactory
from md2notion.converter import convert as _convert

__all__ = [
    "convert",
    "convert_file",
    "convert_to_jsonb",
    "convert_file_to_jsonb",
    "to_jsonb",
    "IdFactory",
]


def convert(markdown: str, *, id_factory: IdFactory | None = None) -> list[dict]:
    """Parse markdown and return a BlockNote block array."""
    return _convert(markdown, id_factory=id_factory)


def convert_file(path: str, *, id_factory: IdFactory | None = None) -> list[dict]:
    """Read a markdown file and convert it to BlockNote blocks."""
    with open(path, encoding="utf-8") as f:
        return convert(f.read(), id_factory=id_factory)


def to_jsonb(blocks: list[dict]) -> str:
    """Serialize blocks to compact JSON for PostgreSQL jsonb columns."""
    return json.dumps(blocks, ensure_ascii=False, separators=(",", ":"))


def convert_to_jsonb(markdown: str, *, id_factory: IdFactory | None = None) -> str:
    """Parse markdown and return compact JSON for PostgreSQL jsonb columns."""
    return to_jsonb(convert(markdown, id_factory=id_factory))


def convert_file_to_jsonb(path: str, *, id_factory: IdFactory | None = None) -> str:
    """Read a markdown file and return compact JSON for PostgreSQL jsonb columns."""
    return to_jsonb(convert_file(path, id_factory=id_factory))
