"""p015: HTML parser with a deliberately vague prompt."""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Iterator, NoReturn, Union

# These elements never have content, so they never have an end tag.
VOID_TAGS = frozenset(
    "area base br col embed hr img input link meta source track wbr".split()
)
# The content of these elements is plain text, even when it contains "<".
RAW_TEXT_TAGS = frozenset({"script", "style"})


@dataclass
class Element:
    """One HTML element. A child is another Element or a string of text."""

    tag: str
    attributes: dict[str, str] = field(default_factory=dict)
    children: list[Node] = field(default_factory=list)


Node = Union[Element, str]

# HTML has exactly five whitespace characters. str.isspace accepts many more.
_WS = " \t\n\f\r"
_TAG_NAME = re.compile(r"[A-Za-z][A-Za-z0-9-]*")
_SPACE = re.compile(rf"[{_WS}]*")
_SPACE_RUN = re.compile(rf"[{_WS}]+")
_ATTR_NAME = re.compile(rf"[^{_WS}\"'<>/=]+")
_EQUALS = re.compile(rf"[{_WS}]*=[{_WS}]*")
_ATTR_VALUE = re.compile(rf"\"([^\"]*)\"|'([^']*)'|([^{_WS}\"'<>=`]+)")
_END_TAG = re.compile(rf"</([A-Za-z][A-Za-z0-9-]*)[{_WS}]*>")
_DOCTYPE = re.compile(rf"<!doctype[{_WS}][^<>]*>", re.IGNORECASE | re.ASCII)
_RAW_END = {
    # re.ASCII matters. Without it, IGNORECASE lets U+017F match the letter s.
    tag: re.compile(rf"</{tag}[{_WS}]*>", re.IGNORECASE | re.ASCII)
    for tag in RAW_TEXT_TAGS
}
_ENTITY = re.compile(r"&(?:amp|lt|gt|quot|#39);")
_ENTITY_VALUE = {"&amp;": "&", "&lt;": "<", "&gt;": ">", "&quot;": '"', "&#39;": "'"}
_ASCII_LOWER = {code: code + 32 for code in range(ord("A"), ord("Z") + 1)}


def _decode(text: str) -> str:
    """Decode in one pass, so "&amp;lt;" becomes "&lt;" and stops there."""
    return _ENTITY.sub(lambda match: _ENTITY_VALUE[match.group()], text)


def _fail(message: str, position: int) -> NoReturn:
    raise ValueError(f"{message} at index {position}")


def _read_start_tag(html: str, start: int) -> tuple[Element, bool, int]:
    """Read the start tag at html[start]. Return (element, self_closed, next index)."""
    name = _TAG_NAME.match(html, start + 1)
    if name is None:
        _fail("bad markup after '<'", start)
    element = Element(name.group().lower())
    pos = name.end()
    while True:
        after_space = _SPACE.match(html, pos).end()
        if html.startswith(">", after_space):
            return element, False, after_space + 1
        if html.startswith("/>", after_space):
            return element, True, after_space + 2
        attr = _ATTR_NAME.match(html, after_space)
        if attr is None or after_space == pos:  # Whitespace must come before a name.
            _fail("bad or unfinished start tag", start)
        key, value, pos = attr.group().translate(_ASCII_LOWER), "", attr.end()
        equals = _EQUALS.match(html, pos)
        if equals is not None:
            found = _ATTR_VALUE.match(html, equals.end())
            if found is None:
                _fail("bad attribute value", equals.end())
            value, pos = _decode(found.group(found.lastindex)), found.end()
        element.attributes.setdefault(key, value)  # The first duplicate wins.


def _parse(html: str, repair: bool) -> list[Node]:
    top: list[Node] = []
    open_elements: list[Element] = []  # The path from the outermost open element.
    open_count: dict[str, int] = {}  # How many open elements have each tag.
    siblings = top  # The child list that receives the next node.
    pending: list[str] = []  # Text pieces not yet attached.

    def flush_text() -> None:
        text = "".join(pending)
        pending.clear()
        if text:
            siblings.append(text)

    def close_innermost() -> None:
        nonlocal siblings
        open_count[open_elements.pop().tag] -= 1
        siblings = open_elements[-1].children if open_elements else top

    pos = 0
    while pos < len(html):
        if html[pos] != "<":
            stop = html.find("<", pos)
            stop = len(html) if stop < 0 else stop
            pending.append(_decode(html[pos:stop]))
            pos = stop
        elif html.startswith("<!--", pos):
            stop = html.find("-->", pos + 4)
            if stop < 0:
                _fail("unfinished comment", pos)
            pos = stop + 3
        elif html.startswith("<!", pos):
            doctype = _DOCTYPE.match(html, pos)
            if doctype is None:
                _fail("bad declaration", pos)
            pos = doctype.end()
        elif html.startswith("</", pos):
            end = _END_TAG.match(html, pos)
            if end is None:
                _fail("bad end tag", pos)
            tag = end.group(1).lower()
            if repair:
                # The count tells us at once whether a matching element is open.
                if open_count.get(tag, 0) > 0:
                    flush_text()
                    while open_elements[-1].tag != tag:
                        close_innermost()
                    close_innermost()
            else:
                if not open_elements or open_elements[-1].tag != tag:
                    _fail(f"unexpected </{tag}>", pos)
                flush_text()
                close_innermost()
            pos = end.end()
        else:
            element, self_closed, pos = _read_start_tag(html, pos)
            flush_text()
            siblings.append(element)
            if self_closed or element.tag in VOID_TAGS:
                continue
            open_elements.append(element)
            open_count[element.tag] = open_count.get(element.tag, 0) + 1
            siblings = element.children
            if element.tag in RAW_TEXT_TAGS:
                end = _RAW_END[element.tag].search(html, pos)
                stop = end.start() if end else len(html)
                pending.append(html[pos:stop])  # Raw text is never decoded.
                pos = stop
    if open_elements and not repair:
        _fail(f"<{open_elements[-1].tag}> is never closed", len(html))
    flush_text()
    return top


def parse_html(html: str) -> list[Node]:
    """Return the top-level nodes of html in order. Raise ValueError on malformed input."""
    return _parse(html, repair=False)


def parse_html_repaired(html: str) -> list[Node]:
    """Variant 4. Return the top-level nodes of html after its nesting mistakes are repaired."""
    return _parse(html, repair=True)


def _walk(nodes: list[Node]) -> Iterator[tuple[Node, int, bool]]:
    """Yield (node, depth, is_raw_text) in document order, with no recursion."""
    stack = [(node, 1, False) for node in reversed(nodes)]
    while stack:
        node, depth, raw = stack.pop()
        yield node, depth, raw
        if isinstance(node, Element):
            inside = node.tag in RAW_TEXT_TAGS
            stack.extend((child, depth + 1, inside) for child in reversed(node.children))


def max_depth(nodes: list[Node]) -> int:
    """Variant 1. Return the largest number of elements nested in one another."""
    return max((d for node, d, _ in _walk(nodes) if isinstance(node, Element)), default=0)


def text_pieces(nodes: list[Node]) -> list[str]:
    """Variant 2. Return the cleaned, non-blank visible text strings in document order."""
    pieces = []
    for node, _, raw in _walk(nodes):
        if isinstance(node, str) and not raw:
            piece = _SPACE_RUN.sub(" ", node).strip(" ")
            if piece:
                pieces.append(piece)
    return pieces


def find_elements(nodes: list[Node], tag: str) -> list[Element]:
    """Variant 3. Return every element with this tag name in document order."""
    if _TAG_NAME.fullmatch(tag) is None:
        raise ValueError(f"not a tag name: {tag!r}")
    wanted = tag.lower()
    return [n for n, _, _ in _walk(nodes) if isinstance(n, Element) and n.tag == wanted]


def _escape(text: str) -> str:
    text = text.replace("&", "&amp;")  # This must come first.
    return text.replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def _start_tag(element: Element) -> str:
    if _TAG_NAME.fullmatch(element.tag) is None:
        raise ValueError(f"not a tag name: {element.tag!r}")
    parts = [element.tag]
    for name, value in element.attributes.items():
        if _ATTR_NAME.fullmatch(name) is None:
            raise ValueError(f"not an attribute name: {name!r}")
        parts.append(f'{name}="{_escape(value)}"')
    return f"<{' '.join(parts)}>"


def to_html(nodes: list[Node]) -> str:
    """Variant 5. Return HTML text for nodes. Raise ValueError if a node has no valid HTML form."""
    out: list[str] = []
    # Each entry is a node still to write, or an end tag that is ready to write.
    stack: list[tuple[Node, bool]] = [(node, False) for node in reversed(nodes)]
    while stack:
        node, ready = stack.pop()
        if isinstance(node, str):
            out.append(node if ready else _escape(node))
            continue
        out.append(_start_tag(node))
        tag = node.tag.lower()
        if tag in VOID_TAGS:
            if node.children:
                raise ValueError(f"<{tag}> cannot have children")
            continue
        stack.append((f"</{node.tag}>", True))
        if tag in RAW_TEXT_TAGS:
            if not all(isinstance(child, str) for child in node.children):
                raise ValueError(f"<{tag}> can hold only text")
            raw = "".join(node.children)
            if _RAW_END[tag].search(raw):
                raise ValueError(f"the text of <{tag}> contains its own end tag")
            out.append(raw)
        else:
            stack.extend((child, False) for child in reversed(node.children))
    return "".join(out)


if __name__ == "__main__":
    page = '<div id="a"><p>Hello <b>big</b> world</p><br></div>'
    tree = parse_html(page)
    print(tree)
    print(max_depth(tree), text_pieces(tree), to_html(tree))
