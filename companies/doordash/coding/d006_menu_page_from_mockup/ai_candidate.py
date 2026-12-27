"""Restaurant menu page logic: payload validation, filtering, sections and page state.

The module keeps the raw facts (menu, pressed filters, expanded categories and
request status) and derives everything that the page draws from them.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from typing import Any, Collection, Optional

DEFAULT_LIMIT = 3
MINUTES_PER_DAY = 1440

STATUS_IDLE = "idle"
STATUS_LOADING = "loading"
STATUS_READY = "ready"
STATUS_ERROR = "error"

SEE_MORE = "See more"
SHOW_LESS = "See less"

LOADING_MESSAGE = "Loading menu"
EMPTY_MESSAGE = "No items match"

FILTER_ALL = "all"
FILTER_ANY = "any"
FILTER_IGNORE = "ignore"


@dataclass(frozen=True)
class Category:
    """One menu category. hours is (start, end) in minutes of the day, or None.
    filter_mode is FILTER_ALL, FILTER_ANY or FILTER_IGNORE.
    """

    id: str
    name: str
    hours: Optional[tuple[int, int]] = None
    filter_mode: str = FILTER_ALL


@dataclass(frozen=True)
class Item:
    """One menu item. tags has no repeats and keeps the payload order."""

    id: str
    category_id: str
    name: str
    price_cents: int
    tags: tuple[str, ...] = ()


@dataclass(frozen=True)
class Menu:
    """A checked menu, with categories and items in the payload order."""

    categories: tuple[Category, ...]
    items: tuple[Item, ...]


@dataclass(frozen=True)
class Section:
    """One drawn section.

    items are the visible items, hidden_count is the number of matching items
    that are not visible, and control is SEE_MORE, SHOW_LESS or None.
    """

    category_id: str
    title: str
    items: tuple[Item, ...]
    hidden_count: int
    control: Optional[str]


@dataclass(frozen=True)
class PageView:
    """Everything the page draws. filters holds (tag, is_pressed) pairs."""

    status: str
    message: str
    filters: tuple[tuple[str, bool], ...]
    sections: tuple[Section, ...]


def _check_int(value: Any, label: str, low: int, high: Optional[int] = None) -> int:
    """Return value if it is a real integer in [low, high], else raise ValueError."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{label} must be an integer, got {value!r}")
    if value < low or (high is not None and value > high):
        raise ValueError(f"{label} is out of range: {value!r}")
    return value


def _check_text(value: Any, label: str) -> str:
    """Return value if it is a non-empty string, else raise ValueError."""
    if not isinstance(value, str) or value == "":
        raise ValueError(f"{label} must be a non-empty string, got {value!r}")
    return value


def _check_records(payload: dict, key: str) -> list[dict]:
    """Return payload[key] if it is a list of objects, else raise ValueError."""
    records = payload.get(key)
    if not isinstance(records, list):
        raise ValueError(f"{key} must be a list")
    if any(not isinstance(record, dict) for record in records):
        raise ValueError(f"every entry of {key} must be an object")
    return records


def _parse_hours(raw: Any) -> Optional[tuple[int, int]]:
    """Return the (start, end) window, or None when the category has no hours."""
    if raw is None:
        return None
    if not isinstance(raw, (list, tuple)) or len(raw) != 2:
        raise ValueError(f"hours must be a [start, end] pair, got {raw!r}")
    start, end = raw
    return (
        _check_int(start, "hours start", 0, MINUTES_PER_DAY - 1),
        _check_int(end, "hours end", 0, MINUTES_PER_DAY),
    )


def _parse_tags(raw: Any) -> tuple[str, ...]:
    """Return the distinct tags in payload order."""
    if not isinstance(raw, (list, tuple)):
        raise ValueError(f"tags must be a list, got {raw!r}")
    return tuple(dict.fromkeys(_check_text(tag, "tag") for tag in raw))


def format_price(price_cents: int) -> str:
    """Return the price as US dollars, such as "$6.50" or "$1,234.05"."""
    _check_int(price_cents, "price_cents", 0)
    return f"${price_cents // 100:,}.{price_cents % 100:02d}"


def _parse_mode(raw: Any) -> str:
    """Return the filter mode, using FILTER_ALL when the category names none."""
    if raw is None:
        return FILTER_ALL
    if raw not in (FILTER_ALL, FILTER_ANY, FILTER_IGNORE):
        raise ValueError(f"unknown filter_mode: {raw!r}")
    return raw


def parse_menu(payload: Any) -> Menu:
    """Validate the API payload and return it as a Menu.

    Raise ValueError if any record is malformed, if an id repeats, or if an
    item points to a category that does not exist.
    """
    if not isinstance(payload, dict):
        raise ValueError("payload must be an object")

    categories: list[Category] = []
    category_ids: set[str] = set()
    for record in _check_records(payload, "categories"):
        category = Category(
            id=_check_text(record.get("id"), "category id"),
            name=_check_text(record.get("name"), "category name"),
            hours=_parse_hours(record.get("hours")),
            filter_mode=_parse_mode(record.get("filter_mode")),
        )
        if category.id in category_ids:
            raise ValueError(f"duplicate category id: {category.id!r}")
        category_ids.add(category.id)
        categories.append(category)

    items: list[Item] = []
    item_ids: set[str] = set()
    for record in _check_records(payload, "items"):
        item = Item(
            id=_check_text(record.get("id"), "item id"),
            category_id=_check_text(record.get("category_id"), "category_id"),
            name=_check_text(record.get("name"), "item name"),
            price_cents=_check_int(record.get("price_cents"), "price_cents", 0),
            tags=_parse_tags(record.get("tags", [])),
        )
        if item.id in item_ids:
            raise ValueError(f"duplicate item id: {item.id!r}")
        if item.category_id not in category_ids:
            raise ValueError(f"unknown category: {item.category_id!r}")
        item_ids.add(item.id)
        items.append(item)

    return Menu(tuple(categories), tuple(items))


def _texts(record: dict, field: str) -> list[str]:
    value = record.get(field)
    values = value if isinstance(value, (list, tuple)) else [value]
    return [v for v in values if isinstance(v, str) and v]


def _check_field_query(records: Any, field: Any) -> None:
    if not isinstance(records, list) or not all(isinstance(r, dict) for r in records):
        raise ValueError("records must be a list of objects")
    if not isinstance(field, str) or not field:
        raise ValueError(f"field must be a non-empty string: {field!r}")


def field_labels(records: list[dict], field: str) -> list[str]:
    """Return each distinct text of the field once, in order of first appearance.

    A record holds one string or a list of strings under field. Missing fields,
    empty strings and values of other types are skipped. Raise ValueError if
    records is not a list of objects or field is not a non-empty string.
    """
    _check_field_query(records, field)
    return list(dict.fromkeys(t for r in records for t in _texts(r, field)))


def filter_by_field(
    records: list[dict], field: str, value: Optional[str] = None
) -> list[dict]:
    """Return a new list of the records whose field is value or holds value.

    The order is kept and the records are not copied. A value of None keeps every
    record. Raise ValueError if records is not a list of objects, if field is not
    a non-empty string, or if value is neither None nor a non-empty string.
    """
    _check_field_query(records, field)
    if value is None:
        return list(records)
    if not isinstance(value, str) or not value:
        raise ValueError(f"value must be a non-empty string or None: {value!r}")
    return [r for r in records if value in _texts(r, field)]


def filter_tags(menu: Menu) -> list[str]:
    """Return the distinct tags in order of first appearance in the items."""
    seen: dict[str, None] = {}
    for item in menu.items:
        for tag in item.tags:
            seen.setdefault(tag)
    return list(seen)


def is_open(category: Category, now_minute: int) -> bool:
    """Return True if the category may appear at now_minute.

    The window includes its start and excludes its end, and it may pass
    midnight. A category without hours is open all day.
    """
    _check_int(now_minute, "now_minute", 0, MINUTES_PER_DAY - 1)
    if category.hours is None:
        return True
    start, end = category.hours
    if start < end:
        return start <= now_minute < end
    return now_minute >= start or now_minute < end


def build_sections(
    menu: Menu,
    active_tags: Collection[str] = (),
    expanded_ids: Collection[str] = (),
    now_minute: int = 0,
    limit: int = DEFAULT_LIMIT,
) -> list[Section]:
    """Return the sections to draw, from top to bottom.

    With no active tag every item matches. Otherwise the filter_mode of the
    category decides: every active tag, at least one, or no test. Closed categories and
    categories without a match are left out. A collapsed section shows at most
    limit items, and only a section with more than limit matches has a control.
    """
    if isinstance(active_tags, str) or isinstance(expanded_ids, str):
        raise ValueError("active_tags and expanded_ids must be collections of strings")
    _check_int(limit, "limit", 1)
    _check_int(now_minute, "now_minute", 0, MINUTES_PER_DAY - 1)

    required = frozenset(active_tags)
    expanded = frozenset(expanded_ids)

    modes = {category.id: category.filter_mode for category in menu.categories}
    matches: defaultdict[str, list[Item]] = defaultdict(list)
    for item in menu.items:
        mode = modes.get(item.category_id, FILTER_ALL)
        if (
            not required
            or mode == FILTER_IGNORE
            or (mode == FILTER_ANY and not required.isdisjoint(item.tags))
            or (mode == FILTER_ALL and required.issubset(item.tags))
        ):
            matches[item.category_id].append(item)

    sections: list[Section] = []
    for category in menu.categories:
        if category.id not in matches or not is_open(category, now_minute):
            continue
        found = matches[category.id]
        if len(found) <= limit:
            visible, control = found, None
        elif category.id in expanded:
            visible, control = found, SHOW_LESS
        else:
            visible, control = found[:limit], SEE_MORE
        sections.append(
            Section(
                category_id=category.id,
                title=category.name,
                items=tuple(visible),
                hidden_count=len(found) - len(visible),
                control=control,
            )
        )
    return sections


def grid_columns(container_width: int, min_card_width: int, gap: int) -> int:
    """Return how many cards fit in one row, and at least 1.

    A row of n cards needs n * min_card_width + (n - 1) * gap pixels.
    """
    _check_int(container_width, "container_width", 0)
    _check_int(min_card_width, "min_card_width", 1)
    _check_int(gap, "gap", 0)
    return max(1, (container_width + gap) // (min_card_width + gap))


class MenuPage:
    """Page state: request status, last good menu, pressed filters, expanded ids."""

    def __init__(self, limit: int = DEFAULT_LIMIT) -> None:
        """Start idle with an empty menu."""
        self._limit = _check_int(limit, "limit", 1)
        self._status = STATUS_IDLE
        self._error = ""
        self._menu = Menu((), ())
        self._active: set[str] = set()
        self._expanded: set[str] = set()
        self._request_id = 0

    def start_load(self) -> int:
        """Enter the loading state and return the id of the new request."""
        self._request_id += 1
        self._status = STATUS_LOADING
        self._error = ""
        return self._request_id

    def finish_load(self, request_id: int, payload: Any) -> bool:
        """Apply a response and return True, or return False if it is stale.

        A malformed payload leads to the error state and keeps the old menu.
        """
        if not self._is_pending(request_id):
            return False
        try:
            menu = parse_menu(payload)
        except ValueError as exc:
            self._status = STATUS_ERROR
            self._error = str(exc)
            return True
        self._menu = menu
        self._active.intersection_update(filter_tags(menu))
        self._status = STATUS_READY
        return True

    def fail_load(self, request_id: int, message: str) -> bool:
        """Record a failed request and return True, or return False if it is stale."""
        if not self._is_pending(request_id):
            return False
        self._status = STATUS_ERROR
        self._error = message
        return True

    def toggle_filter(self, tag: str) -> None:
        """Press or release a filter. Raise ValueError if no item has the tag."""
        if tag not in filter_tags(self._menu):
            raise ValueError(f"unknown filter: {tag!r}")
        self._active.symmetric_difference_update({tag})

    def clear_filters(self) -> None:
        """Release every filter."""
        self._active.clear()

    def toggle_category(self, category_id: str) -> None:
        """Expand or collapse a category. Raise ValueError for an unknown id."""
        if all(category.id != category_id for category in self._menu.categories):
            raise ValueError(f"unknown category: {category_id!r}")
        self._expanded.symmetric_difference_update({category_id})

    def view(self, now_minute: int = 0) -> PageView:
        """Return everything the page draws at now_minute.

        message is LOADING_MESSAGE while loading, the error text after a
        failure, EMPTY_MESSAGE when ready with no section, and "" otherwise.
        """
        sections = build_sections(
            self._menu, self._active, self._expanded, now_minute, self._limit
        )
        filters = tuple((tag, tag in self._active) for tag in filter_tags(self._menu))
        return PageView(
            status=self._status,
            message=self._message(sections),
            filters=filters,
            sections=tuple(sections),
        )

    def _message(self, sections: list[Section]) -> str:
        """Return the status line for the current state."""
        if self._status == STATUS_LOADING:
            return LOADING_MESSAGE
        if self._status == STATUS_ERROR:
            return self._error
        if self._status == STATUS_READY and self._active and not sections:
            return EMPTY_MESSAGE
        return ""

    def _is_pending(self, request_id: int) -> bool:
        """Return True if request_id is the newest request and is still loading."""
        return self._status == STATUS_LOADING and request_id == self._request_id
