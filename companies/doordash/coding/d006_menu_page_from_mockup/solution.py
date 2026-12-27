"""d006: page logic for a restaurant menu built from an API payload."""

from __future__ import annotations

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


def _is_int(value: Any) -> bool:
    # bool is a subclass of int, so True would otherwise pass as 1.
    return isinstance(value, int) and not isinstance(value, bool)


def _require_int(value: Any, low: int, high: Optional[int], label: str) -> int:
    if not _is_int(value) or value < low or (high is not None and value > high):
        raise ValueError(f"{label} is out of range: {value!r}")
    return value


def _require_text(value: Any, label: str) -> str:
    if not isinstance(value, str) or not value:
        raise ValueError(f"{label} must be a non-empty string: {value!r}")
    return value


def _require_records(payload: dict, key: str) -> list[dict]:
    records = payload.get(key)
    if not isinstance(records, list) or not all(isinstance(r, dict) for r in records):
        raise ValueError(f"{key} must be a list of objects")
    return records


def format_price(price_cents: int) -> str:
    """Return the price as US dollars, such as "$6.50" or "$1,234.05".

    Raise ValueError if price_cents is not an integer of at least 0.
    """
    _require_int(price_cents, 0, None, "price_cents")
    dollars, cents = divmod(price_cents, 100)
    return f"${dollars:,}.{cents:02d}"


def parse_menu(payload: Any) -> Menu:
    """Return the Menu that the payload describes.

    Raise ValueError if the payload does not have the stated shape, if an id
    repeats, or if an item names a category that is not in the payload.
    """
    if not isinstance(payload, dict):
        raise ValueError("payload must be an object")

    categories: dict[str, Category] = {}
    for record in _require_records(payload, "categories"):
        category_id = _require_text(record.get("id"), "category id")
        if category_id in categories:
            raise ValueError(f"category id repeats: {category_id!r}")
        hours = record.get("hours")
        if hours is not None:
            if not isinstance(hours, (list, tuple)) or len(hours) != 2:
                raise ValueError("hours must hold a start and an end")
            hours = (
                _require_int(hours[0], 0, MINUTES_PER_DAY - 1, "start"),
                _require_int(hours[1], 0, MINUTES_PER_DAY, "end"),
            )
        name = _require_text(record.get("name"), "category name")
        mode = record.get("filter_mode")
        if mode is None:
            mode = FILTER_ALL
        if mode not in (FILTER_ALL, FILTER_ANY, FILTER_IGNORE):
            raise ValueError(f"unknown filter_mode: {mode!r}")
        categories[category_id] = Category(category_id, name, hours, mode)

    items: dict[str, Item] = {}
    for record in _require_records(payload, "items"):
        item_id = _require_text(record.get("id"), "item id")
        if item_id in items:
            raise ValueError(f"item id repeats: {item_id!r}")
        category_id = _require_text(record.get("category_id"), "category_id")
        if category_id not in categories:
            raise ValueError(f"unknown category: {category_id!r}")
        tags = record.get("tags", [])
        if not isinstance(tags, (list, tuple)):
            raise ValueError("tags must be a list")
        # dict.fromkeys removes repeats and keeps the order.
        unique_tags = tuple(dict.fromkeys(_require_text(t, "tag") for t in tags))
        items[item_id] = Item(
            item_id,
            category_id,
            _require_text(record.get("name"), "item name"),
            _require_int(record.get("price_cents"), 0, None, "price_cents"),
            unique_tags,
        )
    return Menu(tuple(categories.values()), tuple(items.values()))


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
    """Return each distinct tag once, in order of first appearance in the items."""
    return list(dict.fromkeys(tag for item in menu.items for tag in item.tags))


def is_open(category: Category, now_minute: int) -> bool:
    """Return True if the category may appear at now_minute.

    The start is included and the end is excluded. A start after the end passes
    midnight. A start equal to the end is never open. No hours means all day.
    Raise ValueError if now_minute is not an integer from 0 to 1439.
    """
    _require_int(now_minute, 0, MINUTES_PER_DAY - 1, "now_minute")
    if category.hours is None:
        return True
    start, end = category.hours
    if start <= end:
        return start <= now_minute < end
    return now_minute >= start or now_minute < end


def _passes(mode: str, wanted: set[str], tags: tuple[str, ...]) -> bool:
    if mode == FILTER_IGNORE or not wanted:
        return True
    if mode == FILTER_ANY:
        return not wanted.isdisjoint(tags)
    return wanted.issubset(tags)


def build_sections(
    menu: Menu,
    active_tags: Collection[str] = (),
    expanded_ids: Collection[str] = (),
    now_minute: int = 0,
    limit: int = DEFAULT_LIMIT,
) -> list[Section]:
    """Return the sections to draw, in category order.

    With no active tag, every item matches. Otherwise the category filter_mode
    decides: FILTER_ALL needs every active tag, FILTER_ANY needs at least one,
    and FILTER_IGNORE matches every item. A category that is closed or has no
    matching item is left out. A section shows at most limit items
    unless its id is in expanded_ids. The control is SEE_MORE if items are
    hidden, SHOW_LESS if an expanded section has more than limit matches, and
    None otherwise. Raise ValueError for a bad now_minute or limit, or if
    active_tags or expanded_ids is a single string.
    """
    # set("vegan") would become five one-letter tags, and every item would vanish.
    if isinstance(active_tags, str) or isinstance(expanded_ids, str):
        raise ValueError("active_tags and expanded_ids must be collections of strings")
    _require_int(limit, 1, None, "limit")
    _require_int(now_minute, 0, MINUTES_PER_DAY - 1, "now_minute")
    wanted = set(active_tags)
    expanded = set(expanded_ids)

    # Starting from the open categories fixes the order and drops closed ones.
    matches: dict[str, list[Item]] = {
        c.id: [] for c in menu.categories if is_open(c, now_minute)
    }
    modes = {c.id: c.filter_mode for c in menu.categories}
    for item in menu.items:
        if item.category_id in matches and _passes(
            modes[item.category_id], wanted, item.tags
        ):
            matches[item.category_id].append(item)

    sections: list[Section] = []
    for category in menu.categories:
        found = matches.get(category.id)
        if not found:
            continue
        control: Optional[str] = None
        visible = found
        if len(found) > limit:
            if category.id in expanded:
                control = SHOW_LESS
            else:
                control = SEE_MORE
                visible = found[:limit]
        sections.append(
            Section(
                category.id,
                category.name,
                tuple(visible),
                len(found) - len(visible),
                control,
            )
        )
    return sections


def grid_columns(container_width: int, min_card_width: int, gap: int) -> int:
    """Return the largest number of cards that fit in one row, and at least 1.

    Each card is at least min_card_width wide, and gap separates neighbors.
    Raise ValueError if container_width or gap is not an integer of at least 0,
    or if min_card_width is not an integer of at least 1.
    """
    _require_int(container_width, 0, None, "container_width")
    _require_int(min_card_width, 1, None, "min_card_width")
    _require_int(gap, 0, None, "gap")
    # n cards need n * card + (n - 1) * gap <= width.
    return max(1, (container_width + gap) // (min_card_width + gap))


class MenuPage:
    """The state of the page between user actions and API responses."""

    def __init__(self, limit: int = DEFAULT_LIMIT) -> None:
        """Start idle, with no menu. Raise ValueError if limit is below 1."""
        self._limit = _require_int(limit, 1, None, "limit")
        self._status = STATUS_IDLE
        self._error = ""
        self._menu = Menu((), ())
        self._active: set[str] = set()
        self._expanded: set[str] = set()
        self._latest_request = 0

    def start_load(self) -> int:
        """Enter the loading state and return a new request id."""
        self._latest_request += 1
        self._status = STATUS_LOADING
        self._error = ""
        return self._latest_request

    def finish_load(self, request_id: int, payload: Any) -> bool:
        """Apply a response and return True, or return False if it is ignored.

        A response is ignored unless its request is the newest one and is still
        loading. A bad payload leads to the error state and keeps the old menu.
        """
        if not self._is_current(request_id):
            return False
        try:
            menu = parse_menu(payload)
        except ValueError as error:
            self._status, self._error = STATUS_ERROR, str(error)
            return True
        self._menu = menu
        self._active &= set(filter_tags(menu))
        self._expanded &= {c.id for c in menu.categories}
        self._status = STATUS_READY
        return True

    def fail_load(self, request_id: int, message: str) -> bool:
        """Enter the error state with message and return True.

        Return False and change nothing if the request is not the newest one or
        is no longer loading. The last good menu is kept.
        """
        if not self._is_current(request_id):
            return False
        self._status, self._error = STATUS_ERROR, message
        return True

    def toggle_filter(self, tag: str) -> None:
        """Press or release a filter. Raise ValueError if no item has the tag."""
        if tag not in filter_tags(self._menu):
            raise ValueError(f"unknown filter: {tag!r}")
        self._active ^= {tag}

    def clear_filters(self) -> None:
        """Release every filter."""
        self._active.clear()

    def toggle_category(self, category_id: str) -> None:
        """Expand or collapse a category. Raise ValueError for an unknown id."""
        if category_id not in [c.id for c in self._menu.categories]:
            raise ValueError(f"unknown category: {category_id!r}")
        self._expanded ^= {category_id}

    def view(self, now_minute: int = 0) -> PageView:
        """Return what the page draws at now_minute.

        message is LOADING_MESSAGE while loading, the error text after a
        failure, EMPTY_MESSAGE when ready with no section, and "" otherwise.
        """
        sections = build_sections(
            self._menu, self._active, self._expanded, now_minute, self._limit
        )
        message = ""
        if self._status == STATUS_LOADING:
            message = LOADING_MESSAGE
        elif self._status == STATUS_ERROR:
            message = self._error
        elif self._status == STATUS_READY and not sections:
            message = EMPTY_MESSAGE
        filters = tuple((t, t in self._active) for t in filter_tags(self._menu))
        return PageView(self._status, message, filters, tuple(sections))

    def _is_current(self, request_id: int) -> bool:
        return self._status == STATUS_LOADING and request_id == self._latest_request
