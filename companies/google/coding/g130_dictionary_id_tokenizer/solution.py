"""g130: replace dictionary keys in a text by their ids and keep all other characters."""

from __future__ import annotations

from typing import Callable, Iterable, Mapping

# An int is the id of a matched key. A string is one character that no key covered.
Token = int | str

# A rule gives a number to each key. It gets the key and its place in the
# dictionary, which starts at 0. Among the keys that fit, the highest number wins.
Rule = Callable[[str, int], float]


def longest_key(key: str, place: int) -> float:
    """Return the number of key under the rule "the longest key wins"."""
    return len(key)


def first_listed_key(key: str, place: int) -> float:
    """Return the number of key under the rule "the earliest dictionary entry wins"."""
    return -place


def _check_dictionary(dictionary: Mapping[str, int]) -> None:
    for key, key_id in dictionary.items():
        if not isinstance(key, str) or not key:
            raise ValueError("every key must be a nonempty string")
        # bool is a subclass of int. A string id would look like a plain character.
        if isinstance(key_id, bool) or not isinstance(key_id, int):
            raise ValueError("every id must be an integer")


def tokenize(text: str, dictionary: Mapping[str, int]) -> list[Token]:
    """Return the ids and the uncovered characters of text, from left to right.

    At each position the longest fitting key wins. Raise ValueError for an empty
    key, a key that is not a string, or an id that is not an integer.
    """
    _check_dictionary(dictionary)
    max_len = max(map(len, dictionary), default=0)
    tokens: list[Token] = []
    start = 0
    while start < len(text):
        # The first hit is the longest key, because the longest slice comes first.
        for end in range(min(len(text), start + max_len), start, -1):
            key_id = dictionary.get(text[start:end])
            if key_id is not None:  # an id of 0 is a real id
                tokens.append(key_id)
                start = end
                break
        else:
            tokens.append(text[start])
            start += 1
    return tokens


def join_tokens(tokens: Iterable[Token]) -> str:
    """Return the tokens as one string, with each id written in decimal."""
    return "".join(map(str, tokens))


class _Trie:
    """Nodes are numbers. Node 0 is the root, and a parent has a smaller number."""

    def __init__(self, dictionary: Mapping[str, int]) -> None:
        self.children: list[dict[str, int]] = [{}]
        self.parent = [0]
        self.keys: list[tuple[int, str, int]] = []  # (node, key, id), in dictionary order
        for key, key_id in dictionary.items():
            node = 0
            for char in key:
                child = self.children[node].get(char)
                if child is None:
                    child = len(self.children)
                    self.children[node][char] = child
                    self.children.append({})
                    self.parent.append(node)
                node = child
            self.keys.append((node, key, key_id))

    def winners(self, rule: Rule) -> list[tuple[int, int]]:
        """For each node, give (length, id) of the winning key on its path.

        The length is 0 when no key ends on the path.
        """
        own = {node: (rule(key, place), len(key), key_id)
               for place, (node, key, key_id) in enumerate(self.keys)}
        best: list[tuple[float, int, int] | None] = [None] * len(self.children)
        for node in range(1, len(best)):
            best[node] = best[self.parent[node]]
            mine = own.get(node)
            # This key is longer than every key above it, so it also wins a tie.
            if mine is not None and (best[node] is None or mine[0] >= best[node][0]):
                best[node] = mine
        return [(0, 0) if entry is None else entry[1:] for entry in best]


class Tokenizer:
    """A dictionary that is prepared once and then used for many texts."""

    def __init__(self, dictionary: Mapping[str, int], rule: Rule = longest_key) -> None:
        """Prepare a copy of the dictionary. Raise ValueError as in tokenize."""
        _check_dictionary(dictionary)
        self._trie = _Trie(dictionary)
        self._winners = self._trie.winners(rule)

    def change_rule(self, rule: Rule) -> None:
        """Use another rule from now on. When two keys tie, the longer one wins."""
        self._winners = self._trie.winners(rule)

    def encode(self, text: str) -> list[Token]:
        """Return the tokens of text under the current rule."""
        children, winners = self._trie.children, self._winners
        tokens: list[Token] = []
        start = 0
        while start < len(text):
            node = 0
            for position in range(start, len(text)):
                child = children[node].get(text[position])
                if child is None:
                    break  # no key continues with this character
                node = child
            length, key_id = winners[node]
            tokens.append(key_id if length else text[start])
            start += length or 1
        return tokens


class StreamTokenizer:
    """A tokenizer for a text that arrives in chunks of any size."""

    def __init__(self, dictionary: Mapping[str, int], rule: Rule = longest_key) -> None:
        """Prepare an empty stream. Raise ValueError as in tokenize."""
        _check_dictionary(dictionary)
        trie = _Trie(dictionary)
        self._children = trie.children
        # When the text leaves the trie at a node, the tokens in _emit[node] are
        # settled, and the characters that remain spell the node _fall[node].
        self._emit: list[list[Token]] = [[] for _ in self._children]
        self._fall = [0] * len(self._children)
        self._link(trie.winners(rule))
        self._node = 0
        self._finished = False

    def _link(self, winners: list[tuple[int, int]]) -> None:
        """Fill _emit and _fall, from shallow nodes to deep nodes."""
        level, depth = [0], 0
        while level:
            depth += 1
            below = []
            for parent in level:
                for char, node in self._children[parent].items():
                    below.append(node)
                    length, key_id = winners[node]
                    if length == depth:
                        self._emit[node] = [key_id]  # the key covers the whole path
                    elif depth == 1:
                        self._emit[node] = [char]
                    else:
                        # The winner is the same as at the parent. Settle what the
                        # parent settles, then go on until char fits.
                        emitted = list(self._emit[parent])
                        state = self._fall[parent]
                        while state and char not in self._children[state]:
                            emitted += self._emit[state]
                            state = self._fall[state]
                        if char in self._children[state]:
                            self._fall[node] = self._children[state][char]
                        else:
                            emitted.append(char)
                        self._emit[node] = emitted
            level = below

    def _settle(self, out: list[Token]) -> None:
        out += self._emit[self._node]
        self._node = self._fall[self._node]

    def feed(self, chunk: str) -> list[Token]:
        """Return the tokens that chunk settles, in text order.

        A token can wait while a longer key is still possible. Raise ValueError
        after finish.
        """
        if self._finished:
            raise ValueError("the stream is finished")
        out: list[Token] = []
        for char in chunk:
            while self._node and char not in self._children[self._node]:
                self._settle(out)
            child = self._children[self._node].get(char)
            if child is None:
                out.append(char)
                continue
            self._node = child
            while self._node and not self._children[self._node]:
                self._settle(out)  # no key goes on from here, so do not wait
        return out

    def finish(self) -> list[Token]:
        """Return the remaining tokens and close the stream.

        All results together equal the tokens of the whole text. Raise ValueError
        when the stream is already finished.
        """
        if self._finished:
            raise ValueError("the stream is finished")
        self._finished = True
        out: list[Token] = []
        while self._node:
            self._settle(out)
        return out


class _Part:
    """One node of CompactTokenizer. Its label holds one or more characters."""

    __slots__ = ("label", "children", "entry")

    def __init__(self, label: str) -> None:
        self.label = label
        self.children: dict[str, _Part] = {}
        self.entry: tuple[float, int, int] | None = None  # (number, length, id)


class CompactTokenizer:
    """The same results as Tokenizer, with less memory for a very large dictionary."""

    def __init__(self, dictionary: Mapping[str, int], rule: Rule = longest_key) -> None:
        """Prepare a copy of the dictionary. Raise ValueError as in tokenize."""
        _check_dictionary(dictionary)
        self._root = _Part("")
        self._nodes = 1
        for place, (key, key_id) in enumerate(dictionary.items()):
            self._insert(key).entry = (rule(key, place), len(key), key_id)

    def _insert(self, key: str) -> _Part:
        node, at = self._root, 0
        while at < len(key):
            child = node.children.get(key[at])
            if child is None:
                child = node.children[key[at]] = _Part(key[at:])
                self._nodes += 1
                return child
            shared = 1  # the first character is equal, because it found the child
            limit = min(len(child.label), len(key) - at)
            while shared < limit and child.label[shared] == key[at + shared]:
                shared += 1
            if shared < len(child.label):
                # The key leaves inside the label, so cut the label in two.
                upper = _Part(child.label[:shared])
                child.label = child.label[shared:]
                upper.children[child.label[0]] = child
                node.children[key[at]] = upper
                self._nodes += 1
                child = upper
            node, at = child, at + shared
        return node

    def stored_pieces(self) -> int:
        """Return how many separate pieces are stored, at most two for each key.

        An empty dictionary may count as one piece.
        """
        return self._nodes

    def encode(self, text: str) -> list[Token]:
        """Return the tokens of text under the rule given at the start."""
        tokens: list[Token] = []
        start = 0
        while start < len(text):
            node, position = self._root, start
            best: tuple[float, int, int] | None = None
            while position < len(text):
                child = node.children.get(text[position])
                if child is None or not text.startswith(child.label, position):
                    break
                node = child
                position += len(child.label)
                entry = child.entry
                if entry is not None and (best is None or entry[0] >= best[0]):
                    best = entry
            tokens.append(text[start] if best is None else best[2])
            start += 1 if best is None else best[1]
        return tokens


def best_total_score(text: str, scores: Mapping[str, float]) -> float:
    """Return the largest total score of keys that are cut out of text.

    The keys must not overlap. Characters outside the keys score 0. Raise
    ValueError for a key that is empty or not a string.
    """
    if any(not isinstance(key, str) or not key for key in scores):
        raise ValueError("every key must be a nonempty string")
    lengths = sorted({len(key) for key in scores})
    best = [0.0] * (len(text) + 1)  # best[i] is the answer for text[i:]
    for start in range(len(text) - 1, -1, -1):
        best[start] = best[start + 1]
        for length in lengths:
            if start + length > len(text):
                break
            score = scores.get(text[start:start + length])
            if score is not None:
                best[start] = max(best[start], score + best[start + length])
    return best[0]
