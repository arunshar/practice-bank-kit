"""m136: flagged-content warnings for a mock posting app, with two live extensions.

Standard library only. The rules are written out in question.md.
"""

from __future__ import annotations

import heapq
import math
import unicodedata
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from typing import NamedTuple, Optional

PLAIN = "plain"
WARN = "warn"
MASK = "mask"

VISIBLE = "visible"
REVIEW = "review"
HIDDEN = "hidden"


@dataclass(frozen=True)
class Rule:
    """One blocklist entry. The action is WARN or MASK."""

    term: str
    policy: str
    action: str


class Flag(NamedTuple):
    """A match that covers text[start:end]."""

    start: int
    end: int
    policy: str
    action: str


class Segment(NamedTuple):
    """A run of display text. The kind is PLAIN, WARN or MASK."""

    text: str
    kind: str


class Rendered(NamedTuple):
    """What the front end draws for one text."""

    segments: tuple[Segment, ...]
    warnings: tuple[str, ...]


@dataclass(frozen=True)
class PostView:
    """What the API returns for one post. A hidden post has no segments and no warnings."""

    post_id: int
    author: str
    status: str
    segments: tuple[Segment, ...]
    warnings: tuple[str, ...]


@dataclass(frozen=True)
class Threshold:
    """Score limits for one policy, with 0 <= review_at <= hide_at <= 1."""

    review_at: float
    hide_at: float


@dataclass(frozen=True)
class ReviewItem:
    """One post for a reviewer. The score is None when the scorer failed."""

    post_id: int
    text: str
    score: Optional[float]
    policies: tuple[str, ...]


Scorer = Callable[[str], Mapping[str, float]]


class _Word(NamedTuple):
    text: str  # case-folded
    start: int
    end: int
    joined: bool  # only whitespace stands between this word and the one before it


_MARKS = ""  # trie key for the (policy, action) pairs of a finished term; no word is empty


def _is_word_char(ch: str) -> bool:
    return unicodedata.category(ch)[0] in "LNM"


def _words(text: str, swaps: Optional[Mapping[str, str]] = None) -> list[_Word]:
    """Split text into words with their positions.

    With swaps, hidden format characters are skipped and look-alikes are replaced first.
    """
    words: list[_Word] = []
    letters: list[str] = []
    start = end = 0
    joined = False
    for i, ch in enumerate(text):
        if swaps is not None:
            if unicodedata.category(ch) == "Cf":
                continue
            ch = swaps.get(ch, ch)
        if _is_word_char(ch):
            if not letters:
                start = i
            letters.append(ch)
            end = i + 1
            continue
        if letters:
            words.append(_Word("".join(letters).casefold(), start, end, joined))
            letters = []
            joined = True
        joined = joined and ch.isspace()
    if letters:
        words.append(_Word("".join(letters).casefold(), start, end, joined))
    return words


def _check_rules(rules: Iterable[Rule]) -> list[Rule]:
    checked = list(rules)
    for rule in checked:
        if rule.action not in (WARN, MASK):
            raise ValueError(f"unknown action {rule.action!r}")
        if not rule.policy.strip():
            raise ValueError("a rule needs a policy name")
        if not rule.term.strip():
            raise ValueError("a rule needs a term")
        if not all(_is_word_char(ch) or ch.isspace() for ch in rule.term):
            raise ValueError(f"a term may hold only words and spaces, got {rule.term!r}")
    return checked


def _build_trie(rules: Iterable[Rule], swaps: Optional[Mapping[str, str]]) -> dict:
    root: dict = {}
    for rule in rules:
        node = root
        for word in _words(rule.term, swaps):
            node = node.setdefault(word.text, {})
        node.setdefault(_MARKS, set()).add((rule.policy, rule.action))
    return root


def _matches(words: list[_Word], root: dict) -> list[Flag]:
    flags: list[Flag] = []
    for i, first in enumerate(words):
        node = root
        for j in range(i, len(words)):
            if j > i and not words[j].joined:
                break
            node = node.get(words[j].text)
            if node is None:
                break
            for policy, action in node.get(_MARKS, ()):
                flags.append(Flag(first.start, words[j].end, policy, action))
    return flags


class Detector:
    """Finds the rule terms in a text."""

    def __init__(self, rules: Iterable[Rule], lookalikes: Optional[Mapping[str, str]] = None) -> None:
        checked = _check_rules(rules)
        if lookalikes is not None:
            for key, value in lookalikes.items():
                if len(key) != 1 or len(value) != 1 or not _is_word_char(value):
                    raise ValueError("lookalikes must map one character to one word character")
            lookalikes = dict(lookalikes)
        self._swaps = lookalikes
        self._trie = _build_trie(checked, None)
        self._swapped_trie = None if lookalikes is None else _build_trie(checked, lookalikes)

    def find_flags(self, text: str) -> list[Flag]:
        """Return the distinct flags of the text in ascending tuple form."""
        flags = set(_matches(_words(text), self._trie))
        if self._swapped_trie is not None:
            flags.update(_matches(_words(text, self._swaps), self._swapped_trie))
        return sorted(flags)


def to_segments(text: str, flags: Iterable[Flag]) -> list[Segment]:
    """Return the display runs of the text, with masked characters replaced by stars."""
    change = {WARN: [0] * (len(text) + 1), MASK: [0] * (len(text) + 1)}
    for flag in flags:
        if flag.action not in change:
            raise ValueError(f"unknown action {flag.action!r}")
        if not 0 <= flag.start < flag.end <= len(text):
            raise ValueError(f"flag {flag.start}:{flag.end} is outside the text")
        change[flag.action][flag.start] += 1
        change[flag.action][flag.end] -= 1

    segments: list[Segment] = []
    run: list[str] = []
    run_kind = PLAIN
    warn_depth = mask_depth = 0
    for i, ch in enumerate(text):
        warn_depth += change[WARN][i]
        mask_depth += change[MASK][i]
        kind = MASK if mask_depth else WARN if warn_depth else PLAIN
        if run and kind != run_kind:
            segments.append(Segment("".join(run), run_kind))
            run = []
        run_kind = kind
        run.append("*" if kind == MASK and not ch.isspace() else ch)
    if run:
        segments.append(Segment("".join(run), run_kind))
    return segments


def _render(detector: Detector, text: str) -> Rendered:
    flags = detector.find_flags(text)
    warnings = tuple(sorted({flag.policy for flag in flags if flag.action == WARN}))
    return Rendered(tuple(to_segments(text, flags)), warnings)


def _check_threshold(policy: str, limit: Threshold) -> None:
    # A comparison with NaN is false, so this also rejects NaN.
    if not 0 <= limit.review_at <= limit.hide_at <= 1:
        raise ValueError(f"thresholds for {policy!r} need 0 <= review_at <= hide_at <= 1")


@dataclass
class _Post:
    post_id: int
    author: str
    text: str
    rendered: Rendered
    status: str
    score: Optional[float] = None
    policies: tuple[str, ...] = ()


class PostApp:
    """The mocked back end of the posting app. All data stays in memory."""

    def __init__(
        self,
        rules: Iterable[Rule],
        scorer: Optional[Scorer] = None,
        thresholds: Optional[Mapping[str, Threshold]] = None,
        lookalikes: Optional[Mapping[str, str]] = None,
    ) -> None:
        if (scorer is None) != (thresholds is None):
            raise ValueError("give both a scorer and thresholds, or neither")
        for policy, limit in (thresholds or {}).items():
            _check_threshold(policy, limit)
        self._lookalikes = None if lookalikes is None else dict(lookalikes)
        self._detector = Detector(rules, self._lookalikes)
        self._scorer = scorer
        self._thresholds = dict(thresholds or {})
        self._posts: list[_Post] = []  # the post with id k sits at index k - 1
        self._waiting: list[tuple[bool, float, int]] = []

    def preview(self, text: str) -> Rendered:
        """Return what readers would see, without storing anything."""
        return _render(self._detector, text)

    def create_post(self, author: str, text: str) -> PostView:
        """Return the view of the new post."""
        if not author.strip():
            raise ValueError("a post needs an author")
        if not text.strip():
            raise ValueError("a post needs some text")
        status, score, policies = self._judge(text)
        post = _Post(len(self._posts) + 1, author, text, self.preview(text), status, score, policies)
        self._posts.append(post)
        if status == REVIEW:
            # Scored posts come first, then the highest score, then the oldest post.
            heapq.heappush(self._waiting, (score is None, -(score or 0.0), post.post_id))
        return self._view(post)

    def get_post(self, post_id: int) -> PostView:
        """Return the current view of the post."""
        return self._view(self._find(post_id))

    def feed(self, limit: int = 20) -> list[PostView]:
        """Return up to limit views, newest first, without hidden posts."""
        if limit < 0:
            raise ValueError("limit must not be negative")
        views: list[PostView] = []
        for post in reversed(self._posts):
            if len(views) >= limit:
                break
            if post.status != HIDDEN:
                views.append(self._view(post))
        return views

    def next_review(self) -> Optional[ReviewItem]:
        """Return the post that a reviewer should see next, or None."""
        while self._waiting:
            post = self._posts[self._waiting[0][2] - 1]
            if post.status == REVIEW:
                return ReviewItem(post.post_id, post.text, post.score, post.policies)
            heapq.heappop(self._waiting)  # a person already decided this one
        return None

    def moderate(self, post_id: int, keep: bool) -> PostView:
        """Return the view after a person keeps or hides the post."""
        post = self._find(post_id)
        post.status = VISIBLE if keep else HIDDEN
        return self._view(post)

    def replace_rules(self, rules: Iterable[Rule]) -> list[int]:
        """Return the ascending ids of the posts whose view changed."""
        detector = Detector(rules, self._lookalikes)  # a bad rule raises here, before any change
        self._detector = detector
        changed: list[int] = []
        for post in self._posts:
            rendered = _render(detector, post.text)
            if rendered != post.rendered:
                post.rendered = rendered
                if post.status != HIDDEN:
                    changed.append(post.post_id)
        return changed

    def _find(self, post_id: int) -> _Post:
        if not 1 <= post_id <= len(self._posts):
            raise KeyError(post_id)
        return self._posts[post_id - 1]

    @staticmethod
    def _view(post: _Post) -> PostView:
        if post.status == HIDDEN:
            return PostView(post.post_id, post.author, HIDDEN, (), ())
        return PostView(post.post_id, post.author, post.status, *post.rendered)

    def _judge(self, text: str) -> tuple[str, Optional[float], tuple[str, ...]]:
        """Return the status, the review score and the policies in the review band."""
        if self._scorer is None:
            return VISIBLE, None, ()
        try:
            scores = self._scorer(text)
            needed = {policy: float(scores[policy]) for policy in self._thresholds}
        except Exception:  # the model is a remote dependency, and posting must survive its failure
            return REVIEW, None, ()
        if any(math.isnan(score) or not 0 <= score <= 1 for score in needed.values()):
            return REVIEW, None, ()
        if any(score >= self._thresholds[policy].hide_at for policy, score in needed.items()):
            return HIDDEN, None, ()
        band = sorted(p for p, score in needed.items() if score >= self._thresholds[p].review_at)
        if band:
            return REVIEW, max(needed[policy] for policy in band), tuple(band)
        return VISIBLE, None, ()
