"""Reference solution for m035: a word container that finds a stored prefix."""
from __future__ import annotations

import random
import time
import tracemalloc
from typing import (Callable, Dict, Iterable, List, Mapping, NamedTuple,
                    Sequence, Set, Tuple)

YES = "YES"
NO = "NO"


def _check_text(text: str) -> None:
    if not isinstance(text, str):
        raise ValueError("a stored word or a query must be a string")


class BaselineWordContainer:
    """The slow container that the interviewer hands you, for comparison."""

    def __init__(self) -> None:
        self._words: List[str] = []

    def add(self, word: str) -> None:
        """Store word. Raise ValueError when it is not a string."""
        _check_text(word)
        self._words.append(word)

    def query(self, text: str) -> bool:
        """Return True when some stored word is a prefix of text, else False.

        Raise ValueError when text is not a string.
        """
        _check_text(text)
        return any(text.startswith(word) for word in self._words)


class WordContainer:
    """Your first improved container. It gives the same answers as the baseline."""

    def __init__(self) -> None:
        # A trie in two flat lists. Node 0 is the root. Flat lists keep a very
        # long word from creating a deep chain of nested Python objects.
        self._children: List[Dict[str, int]] = [{}]
        self._is_word: List[bool] = [False]

    def add(self, word: str) -> None:
        """Store word. A repeated word changes nothing.

        Raise ValueError when word is not a string.
        """
        _check_text(word)
        node = 0
        for char in word:
            if self._is_word[node]:
                # A stored word is already a prefix of this one, so every query
                # that this word would match is matched already.
                return
            child = self._children[node].get(char)
            if child is None:
                child = len(self._children)
                self._children[node][char] = child
                self._children.append({})
                self._is_word.append(False)
            node = child
        self._is_word[node] = True

    def query(self, text: str) -> bool:
        """Return True when some stored word is a prefix of text, else False.

        Raise ValueError when text is not a string.
        """
        _check_text(text)
        node = 0
        for char in text:
            if self._is_word[node]:
                return True
            child = self._children[node].get(char)
            if child is None:
                return False
            node = child
        return self._is_word[node]


class AlternativeWordContainer:
    """Your second improved container, built on a different idea.

    It gives the same answers as the baseline.
    """

    def __init__(self) -> None:
        self._words: Set[str] = set()
        self._lengths: Set[int] = set()

    def add(self, word: str) -> None:
        """Store word. A repeated word changes nothing.

        Raise ValueError when word is not a string.
        """
        _check_text(word)
        self._words.add(word)
        self._lengths.add(len(word))

    def query(self, text: str) -> bool:
        """Return True when some stored word is a prefix of text, else False.

        Raise ValueError when text is not a string.
        """
        _check_text(text)
        # Only a length that some stored word has can give a match. A length
        # above len(text) cannot match, so skipping it saves a slice and a hash.
        return any(length <= len(text) and text[:length] in self._words
                   for length in self._lengths)


def _parse_command(line: str) -> Tuple[str, str]:
    parts = line.split()
    if len(parts) != 2 or parts[0] not in ("ADD", "QUERY"):
        raise ValueError("a command must be 'ADD <word>' or 'QUERY <s>'")
    return parts[0], parts[1]


def _execute(container, parsed: Iterable[Tuple[str, str]]) -> List[str]:
    answers: List[str] = []
    for name, text in parsed:
        if name == "ADD":
            container.add(text)
        else:
            answers.append(YES if container.query(text) else NO)
    return answers


def run_commands(commands: Iterable[str],
                 factory: Callable[[], object] = WordContainer) -> List[str]:
    """Run the commands in order on one new container and return the answers.

    Each command is "ADD <word>" or "QUERY <s>". The result has one YES or NO
    per QUERY, in order. factory takes no arguments and returns a container
    with add and query. Raise ValueError for a malformed command.
    """
    return _execute(factory(), [_parse_command(line) for line in commands])


def solve(text: str) -> str:
    """Return the full output for the full input text.

    The first line holds q, and q command lines follow. The output has one
    YES or NO line per QUERY, joined by newlines, with no newline at the end.
    Blank lines at the end of the input are ignored. Raise ValueError when q
    is not a positive integer in ASCII digits, when the number of command
    lines is not q, or when a command is malformed.
    """
    lines = text.rstrip().split("\n")
    header = lines[0].strip()
    # str.isdigit accepts other digit characters, so compare explicitly.
    if not header or any(char not in "0123456789" for char in header):
        raise ValueError("the first line must be a positive integer")
    count = int(header)
    if count < 1 or count != len(lines) - 1:
        raise ValueError("q must be positive and equal the number of commands")
    return "\n".join(run_commands(lines[1:]))


class BenchmarkResult(NamedTuple):
    """answers in order, elapsed seconds, and peak extra memory in bytes."""

    answers: List[str]
    seconds: float
    peak_bytes: int


def run_benchmark(factory: Callable[[], object],
                  commands: Sequence[str]) -> BenchmarkResult:
    """Run the commands on new containers and return a BenchmarkResult.

    Time and memory come from two separate runs, because memory tracing slows
    the code. Parsing is not counted. Raise ValueError for a malformed command
    or when the two runs give different answers.
    """
    parsed = [_parse_command(line) for line in commands]

    start = time.perf_counter()
    answers = _execute(factory(), parsed)
    seconds = time.perf_counter() - start

    already_tracing = tracemalloc.is_tracing()
    if not already_tracing:
        tracemalloc.start()
    try:
        tracemalloc.reset_peak()
        before = tracemalloc.get_traced_memory()[0]
        traced_answers = _execute(factory(), parsed)
        peak = tracemalloc.get_traced_memory()[1]
    finally:
        if not already_tracing:
            tracemalloc.stop()
    if traced_answers != answers:
        raise ValueError("the container gave different answers in two runs")
    return BenchmarkResult(answers, seconds, max(0, peak - before))


def compare_containers(factories: Mapping[str, Callable[[], object]],
                       commands: Sequence[str]) -> Dict[str, BenchmarkResult]:
    """Benchmark every named factory on the same commands.

    Return one BenchmarkResult per name, in the order of factories. Raise
    ValueError when factories is empty or when two containers disagree.
    """
    if not factories:
        raise ValueError("there must be at least one container to benchmark")
    results = {name: run_benchmark(factory, commands)
               for name, factory in factories.items()}
    expected = next(iter(results.values())).answers
    for name, result in results.items():
        if result.answers != expected:
            raise ValueError(f"{name} disagrees with the first container")
    return results


def _short_word_workload(seed: int = 7) -> List[str]:
    """10,000 random adds, then 10,000 random queries, 10 letters each."""
    rng = random.Random(seed)

    def word() -> str:
        return "".join(rng.choice("abcdefghijklmnopqrstuvwxyz") for _ in range(10))

    return ([f"ADD {word()}" for _ in range(10_000)]
            + [f"QUERY {word()}" for _ in range(10_000)])


def _many_lengths_workload() -> List[str]:
    """Words of every length 1 to 364, and queries that miss at the last letter."""
    adds = [f"ADD {'a' * (length - 1)}b" for length in range(1, 365)]
    return adds + [f"QUERY {'a' * 364}"] * 364


if __name__ == "__main__":
    for title, workload in (("short words", _short_word_workload()),
                            ("many lengths", _many_lengths_workload())):
        print(title)
        table = compare_containers({"baseline": BaselineWordContainer,
                                    "first": WordContainer,
                                    "alternative": AlternativeWordContainer}, workload)
        for label, row in table.items():
            print(f"  {label:<12} {row.seconds * 1000:9.1f} ms "
                  f"{row.peak_bytes / 1024:9.0f} KiB  {row.answers.count(YES)} YES")
