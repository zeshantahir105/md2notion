# md2notion

Convert Markdown to [BlockNote](https://www.blocknotejs.org/)-compatible JSON blocks.

## Installation

```bash
pip install -e .
pip install -e ".[dev]"
```

## Usage

### Python API

```python
from md2notion import convert
import json

blocks = convert("""
# My Page

Hello **world**!

- Item one
- Item two
""")

print(json.dumps(blocks, indent=2))
```

### CLI

```bash
md2notion example.md -o output.json
md2notion example.md
echo "# Hi" | md2notion
```

## Supported Markdown

- Headings (`#` – `######`)
- Paragraphs and blank lines (empty lines become NBSP paragraphs)
- Bold, italic, inline code, strikethrough, links
- Bullet and numbered lists (with nesting)
- Blockquotes
- Fenced code blocks
- Horizontal rules
- GFM tables
- Images

## Output format

Each block follows the BlockNote schema:

```json
{
  "id": "<uuid>",
  "type": "paragraph",
  "props": {
    "textColor": "default",
    "textAlignment": "left",
    "backgroundColor": "default"
  },
  "content": [{ "type": "text", "text": "Hello" }],
  "children": []
}
```

## Development

```bash
python -m pytest -v
```

## License

MIT
