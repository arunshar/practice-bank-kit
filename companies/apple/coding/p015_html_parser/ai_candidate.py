"""A small HTML parser that turns a string of simplified HTML into a tree of nodes.

parse_html is strict and raises ValueError on malformed input. parse_html_repaired
also accepts wrong nesting. The remaining functions query a parsed tree or write it
back as HTML. Everything runs in linear time and uses explicit stacks, so deeply
nested documents are safe.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Iterator, NoReturn, Union

VOID_TAGS = frozenset(
    {
        "area", "base", "br", "col", "embed", "hr", "img",
        "input", "link", "meta", "source", "track", "wbr",
    }
)
RAW_TEXT_TAGS = frozenset({"script", "style"})


@dataclass
class Element:
    """One HTML element. A child is another Element or a string of text."""

    tag: str
    attributes: dict[str, str] = field(default_factory=dict)
    children: list[Node] = field(default_factory=list)


Node = Union[Element, str]

WS = r" \t\n\f\r"
TAG_NAME = re.compile(r"[A-Za-z][A-Za-z0-9-]*")
WHITESPACE = re.compile(rf"[{WS}]*")
WHITESPACE_RUN = re.compile(rf"[{WS}]+")
ATTR_NAME = re.compile(rf"[^{WS}\"'<>/=]+")
ATTR_EQUALS = re.compile(rf"[{WS}]*=[{WS}]*")
ATTR_VALUE = re.compile(
    rf"\"(?P<double>[^\"]*)\"|'(?P<single>[^']*)'|(?P<bare>[^{WS}\"'<>=`]+)"
)
END_TAG = re.compile(rf"</(?P<name>[A-Za-z][A-Za-z0-9-]*)[{WS}]*>")
DOCTYPE = re.compile(rf"<!doctype[{WS}][^>]*>", re.IGNORECASE | re.ASCII)
RAW_TEXT_END = {
    tag: re.compile(rf"</{tag}[{WS}]*>", re.IGNORECASE | re.ASCII)
    for tag in RAW_TEXT_TAGS
}
ASCII_LOWER = str.maketrans(
    "ABCDEFGHIJKLMNOPQRSTUVWXYZ", "abcdefghijklmnopqrstuvwxyz"
)

ENTITIES = {
    "&amp;": "&",
    "&lt;": "<",
    "&gt;": ">",
    "&quot;": '"',
    "&#39;": "'",
}


def _decode(text: str) -> str:
    """Replace the five supported character references."""
    if "&" not in text:
        return text
    for reference, character in ENTITIES.items():
        text = text.replace(reference, character)
    return text


def _escape(text: str) -> str:
    """Escape text for use in element content or a double-quoted attribute."""
    return (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def _error(message: str, position: int) -> NoReturn:
    raise ValueError(f"{message} at index {position}")


class _TreeBuilder:
    """Builds the node tree and tracks the elements that are still open."""

    def __init__(self) -> None:
        self.root: list[Node] = []
        self.open_elements: list[Element] = []
        self.open_counts: dict[str, int] = {}
        self._text: list[str] = []

    @property
    def _siblings(self) -> list[Node]:
        return self.open_elements[-1].children if self.open_elements else self.root

    def add_text(self, text: str) -> None:
        self._text.append(text)

    def flush_text(self) -> None:
        """Attach the buffered text to the innermost open element as one string."""
        text = "".join(self._text)
        self._text.clear()
        if text:
            self._siblings.append(text)

    def add_element(self, element: Element, is_open: bool) -> None:
        self.flush_text()
        self._siblings.append(element)
        if is_open:
            self.open_elements.append(element)
            self.open_counts[element.tag] = self.open_counts.get(element.tag, 0) + 1

    def is_open(self, tag: str) -> bool:
        """Return True if some open element has this tag, in constant time."""
        return self.open_counts.get(tag, 0) > 0

    def close(self, tag: str) -> None:
        """Close the innermost open element with this tag and everything inside it."""
        self.flush_text()
        while self.open_elements[-1].tag != tag:
            self.open_elements.pop()
        self.open_elements.pop()
        self.open_counts[tag] -= 1


def _read_start_tag(html: str, start: int) -> tuple[Element, bool, int]:
    """Read the start tag at html[start].

    Returns the element, whether it was self-closed, and the index after the tag.
    """
    name = TAG_NAME.match(html, start + 1)
    if name is None:
        _error("bad markup after '<'", start)
    element = Element(name.group().lower())
    pos = name.end()
    while True:
        next_pos = WHITESPACE.match(html, pos).end()
        if html.startswith(">", next_pos):
            return element, False, next_pos + 1
        if html.startswith("/>", next_pos):
            return element, True, next_pos + 2
        attr = ATTR_NAME.match(html, next_pos)
        if attr is None or next_pos == pos:
            _error("bad or unfinished start tag", start)
        key = attr.group().translate(ASCII_LOWER)
        value = ""
        pos = attr.end()
        equals = ATTR_EQUALS.match(html, pos)
        if equals is not None:
            match = ATTR_VALUE.match(html, equals.end())
            if match is None:
                _error("bad attribute value", equals.end())
            value = _decode(match.group(match.lastgroup))
            pos = match.end()
        if key not in element.attributes:
            element.attributes[key] = value


def _parse(html: str, repair: bool) -> list[Node]:
    """Scan html once from left to right and return the top-level nodes."""
    builder = _TreeBuilder()
    pos = 0
    length = len(html)
    while pos < length:
        if html[pos] != "<":
            end = html.find("<", pos)
            if end == -1:
                end = length
            builder.add_text(_decode(html[pos:end]))
            pos = end
        elif html.startswith("<!--", pos):
            end = html.find("-->", pos + 4)
            if end == -1:
                _error("unfinished comment", pos)
            pos = end + 3
        elif html.startswith("<!", pos):
            doctype = DOCTYPE.match(html, pos)
            if doctype is None:
                _error("bad declaration", pos)
            pos = doctype.end()
        elif html.startswith("</", pos):
            end_tag = END_TAG.match(html, pos)
            if end_tag is None:
                _error("bad end tag", pos)
            tag = end_tag.group("name").lower()
            if repair:
                if builder.is_open(tag):
                    builder.close(tag)
            else:
                if not builder.open_elements or builder.open_elements[-1].tag != tag:
                    _error(f"unexpected </{tag}>", pos)
                builder.close(tag)
            pos = end_tag.end()
        else:
            element, self_closed, pos = _read_start_tag(html, pos)
            is_open = not self_closed and element.tag not in VOID_TAGS
            builder.add_element(element, is_open)
            if is_open and element.tag in RAW_TEXT_TAGS:
                raw_end = RAW_TEXT_END[element.tag].search(html, pos)
                end = raw_end.start() if raw_end else length
                builder.add_text(html[pos:end])
                pos = end
    if builder.open_elements and not repair:
        _error(f"<{builder.open_elements[-1].tag}> is never closed", length)
    builder.flush_text()
    return builder.root


def parse_html(html: str) -> list[Node]:
    """Return the top-level nodes of html in order. Raise ValueError on malformed input."""
    return _parse(html, repair=False)


def parse_html_repaired(html: str) -> list[Node]:
    """Return the top-level nodes of html after repairing its nesting mistakes."""
    return _parse(html, repair=True)


def _walk(nodes: list[Node]) -> Iterator[tuple[Node, int, bool]]:
    """Yield (node, depth, is_raw_text) in document order."""
    stack: list[tuple[Node, int, bool]] = [(node, 1, False) for node in reversed(nodes)]
    while stack:
        node, depth, is_raw = stack.pop()
        yield node, depth, is_raw
        if isinstance(node, Element):
            holds_raw = node.tag in RAW_TEXT_TAGS
            for child in reversed(node.children):
                stack.append((child, depth + 1, holds_raw))


def max_depth(nodes: list[Node]) -> int:
    """Return the largest number of elements nested in one another."""
    deepest = 0
    for node, depth, _ in _walk(nodes):
        if isinstance(node, Element):
            deepest = max(deepest, depth)
    return deepest


def text_pieces(nodes: list[Node]) -> list[str]:
    """Return the visible text strings in document order with whitespace collapsed."""
    pieces: list[str] = []
    for node, _, is_raw in _walk(nodes):
        if isinstance(node, str) and not is_raw:
            piece = WHITESPACE_RUN.sub(" ", node).strip(" ")
            if piece:
                pieces.append(piece)
    return pieces


def find_elements(nodes: list[Node], tag: str) -> list[Element]:
    """Return every element with this tag name in document order."""
    if TAG_NAME.fullmatch(tag) is None:
        raise ValueError(f"not a tag name: {tag!r}")
    wanted = tag.lower()
    return [
        node
        for node, _, _ in _walk(nodes)
        if isinstance(node, Element) and node.tag == wanted
    ]


def _start_tag(element: Element) -> str:
    """Return the start tag of element, with every attribute value quoted."""
    if TAG_NAME.fullmatch(element.tag) is None:
        raise ValueError(f"not a tag name: {element.tag!r}")
    parts = [element.tag]
    for name, value in element.attributes.items():
        if ATTR_NAME.fullmatch(name) is None:
            raise ValueError(f"not an attribute name: {name!r}")
        parts.append(f'{name}="{_escape(value)}"')
    return "<" + " ".join(parts) + ">"


def _raw_text(element: Element, tag: str) -> str:
    """Return the joined text of a script or style element."""
    if not all(isinstance(child, str) for child in element.children):
        raise ValueError(f"<{tag}> can hold only text")
    text = "".join(element.children)
    if RAW_TEXT_END[tag].search(text):
        raise ValueError(f"the text of <{tag}> contains its own end tag")
    return text


def to_html(nodes: list[Node]) -> str:
    """Return HTML text for nodes. Raise ValueError if a node has no valid HTML form."""
    out: list[str] = []
    stack: list[tuple[Node, bool]] = [(node, False) for node in reversed(nodes)]
    while stack:
        node, is_markup = stack.pop()
        if isinstance(node, str):
            out.append(node if is_markup else _escape(node))
            continue
        out.append(_start_tag(node))
        tag = node.tag.lower()
        if tag in VOID_TAGS:
            if node.children:
                raise ValueError(f"<{tag}> cannot have children")
        elif tag in RAW_TEXT_TAGS:
            out.append(_raw_text(node, tag))
            out.append(f"</{node.tag}>")
        else:
            stack.append((f"</{node.tag}>", True))
            stack.extend((child, False) for child in reversed(node.children))
    return "".join(out)


if __name__ == "__main__":
    page = '<div id="a"><p>Hello <b>big</b> world</p><br></div>'
    tree = parse_html(page)
    print(tree)
    print(max_depth(tree), text_pieces(tree), to_html(tree))
