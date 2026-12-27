"""e012: Drop exact and near-duplicate strings from a stream."""

from __future__ import annotations

from collections import OrderedDict, defaultdict
from collections.abc import Iterable, Iterator

DEFAULT_GRAM_SIZE = 3


# ---------------------------------------------------------------- validation

def _check_positive_int(value: int, name: str) -> None:
    # bool is a subclass of int, so True would otherwise pass as 1.
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise ValueError(f"{name} must be an integer of at least 1")


def _check_threshold(threshold: float) -> None:
    # The negated form also rejects NaN, because every NaN comparison is False.
    if not 0 < threshold <= 1:
        raise ValueError("threshold must satisfy 0 < threshold <= 1")


def _check_text(text: str) -> None:
    if not isinstance(text, str):
        raise TypeError("every stream item must be a string")


def _check_stream(stream: Iterable[str]) -> None:
    # A bare string is iterable, so it would silently be read as characters.
    if isinstance(stream, (str, bytes)):
        raise TypeError("stream must be an iterable of strings, not one string")


# ------------------------------------------------------- part 1: exact repeats

def dedupe_exact(stream: Iterable[str]) -> Iterator[str]:
    """Yield each distinct string once, at its first position in the stream.

    Read one item at a time, so an endless stream works.
    Raise TypeError when stream is a single string or an item is not a string.
    """
    _check_stream(stream)  # checked now, not at the first next()
    return _exact(stream)


def _exact(stream: Iterable[str]) -> Iterator[str]:
    seen: set[str] = set()
    for text in stream:
        _check_text(text)
        if text not in seen:
            seen.add(text)
            yield text


# ----------------------------------------------------- part 2: near-duplicates

def char_grams(text: str, size: int = DEFAULT_GRAM_SIZE) -> frozenset[str]:
    """Return the set of all substrings of text that have exactly size characters.

    A text shorter than size, including the empty text, returns the set {text}.
    Raise ValueError when size is not an integer of at least 1.
    """
    _check_positive_int(size, "size")
    _check_text(text)
    if len(text) < size:
        return frozenset((text,))
    return frozenset(text[i:i + size] for i in range(len(text) - size + 1))


def gram_similarity(a: str, b: str, size: int = DEFAULT_GRAM_SIZE) -> float:
    """Return |A & B| / |A | B|, where A and B are char_grams of a and b."""
    grams_a, grams_b = char_grams(a, size), char_grams(b, size)
    shared = len(grams_a & grams_b)
    # char_grams never returns an empty set, so the divisor is at least 1.
    return shared / (len(grams_a) + len(grams_b) - shared)


def dedupe_near(
    stream: Iterable[str], threshold: float, size: int = DEFAULT_GRAM_SIZE
) -> Iterator[str]:
    """Yield, in stream order, the strings that NearDeduper(threshold, size) keeps.

    Read one item at a time, so an endless stream works.
    Raise TypeError when stream is a single string or an item is not a string.
    """
    _check_stream(stream)
    deduper = NearDeduper(threshold, size)
    return (text for text in stream if deduper.accept(text))


class NearDeduper:
    """Decide, one string at a time, whether to keep it or drop it.

    A string is dropped when its gram_similarity to at least one string kept
    earlier is greater than or equal to threshold. Otherwise it is kept.
    Raise ValueError unless 0 < threshold <= 1 and size is an integer >= 1.
    """

    def __init__(self, threshold: float, size: int = DEFAULT_GRAM_SIZE) -> None:
        _check_threshold(threshold)
        _check_positive_int(size, "size")
        self._threshold = threshold
        self._size = size
        self._kept: set[str] = set()
        # _gram_counts[k] is the number of distinct grams of kept string k.
        self._gram_counts: list[int] = []
        # _postings[g] lists the ids of the kept strings that contain gram g.
        self._postings: defaultdict[str, list[int]] = defaultdict(list)

    def accept(self, text: str) -> bool:
        """Return True and remember text if it is kept, or False if it is dropped."""
        _check_text(text)
        if text in self._kept:  # cheap path: an exact repeat scores 1.0
            return False
        grams = char_grams(text, self._size)
        if self._has_near_match(grams):
            return False
        new_id = len(self._gram_counts)
        self._kept.add(text)
        self._gram_counts.append(len(grams))
        for gram in grams:
            self._postings[gram].append(new_id)
        return True

    def _has_near_match(self, grams: frozenset[str]) -> bool:
        # Count the shared grams for every kept string that shares at least one.
        # A kept string that shares none scores 0, which is below any threshold.
        shared: defaultdict[int, int] = defaultdict(int)
        for gram in grams:
            # .get avoids creating an empty list for each unknown gram.
            for kept_id in self._postings.get(gram, ()):
                shared[kept_id] += 1
        for kept_id, count in shared.items():
            union = len(grams) + self._gram_counts[kept_id] - count
            if count / union >= self._threshold:
                return True
        return False


# ---------------------------------------------- variant A: edit-based similarity

def edit_similarity(a: str, b: str) -> float:
    """Return (m - d) / m, or 1.0 when both texts are empty.

    m is the longer length. d is the smallest number of single-character
    insertions, deletions and substitutions that turn a into b.
    """
    _check_text(a)
    _check_text(b)
    longest = max(len(a), len(b))
    if longest == 0:
        return 1.0
    if len(a) < len(b):
        a, b = b, a  # keep the row as short as the shorter text
    row = list(range(len(b) + 1))
    for i, char_a in enumerate(a, 1):
        diagonal, row[0] = row[0], i
        for j, char_b in enumerate(b, 1):
            substitute = diagonal + (char_a != char_b)
            diagonal = row[j]
            row[j] = min(substitute, row[j] + 1, row[j - 1] + 1)
    # 1 - d / m would lose exact ties: 1 - 9 / 10 is slightly below 0.1.
    return (longest - row[-1]) / longest


def dedupe_near_by_edits(stream: Iterable[str], threshold: float) -> Iterator[str]:
    """Yield, in stream order, each string that is not a near-duplicate.

    A string is dropped when its edit_similarity to at least one string kept
    earlier is greater than or equal to threshold.
    Raise ValueError unless 0 < threshold <= 1.
    """
    _check_stream(stream)
    _check_threshold(threshold)
    return _near_by_edits(stream, threshold)


def _near_by_edits(stream: Iterable[str], threshold: float) -> Iterator[str]:
    kept: set[str] = set()
    kept_by_length: defaultdict[int, list[str]] = defaultdict(list)
    for text in stream:
        _check_text(text)
        if text in kept:
            continue
        if _has_edit_match(text, kept_by_length, threshold):
            continue
        kept.add(text)
        kept_by_length[len(text)].append(text)
        yield text


def _has_edit_match(
    text: str, kept_by_length: dict[int, list[str]], threshold: float
) -> bool:
    for length, group in kept_by_length.items():
        short, long = sorted((length, len(text)))
        # d >= long - short, so the score cannot exceed short / long.
        if long and short / long < threshold:
            continue
        if any(edit_similarity(text, other) >= threshold for other in group):
            return True
    return False


# ------------------------------------------------ variant B: a fixed memory limit

def dedupe_exact_bounded(stream: Iterable[str], capacity: int) -> Iterator[str]:
    """Yield each string that is not among the remembered strings.

    At most capacity strings are remembered. Every item, yielded or dropped,
    becomes the most recently seen one. When there are too many, the string
    that was seen longest ago is forgotten, and it is yielded again if it returns.
    Raise ValueError when capacity is not an integer of at least 1.
    """
    _check_stream(stream)
    _check_positive_int(capacity, "capacity")
    return _exact_bounded(stream, capacity)


def _exact_bounded(stream: Iterable[str], capacity: int) -> Iterator[str]:
    recent: OrderedDict[str, None] = OrderedDict()  # oldest first
    for text in stream:
        _check_text(text)
        if text in recent:
            recent.move_to_end(text)
            continue
        recent[text] = None
        if len(recent) > capacity:
            recent.popitem(last=False)
        yield text
