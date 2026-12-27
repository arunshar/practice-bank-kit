"""Random NFT generation without duplicates, with optional weighted values."""

from __future__ import annotations

from itertools import product
from random import Random
from typing import Mapping, Optional, Sequence

Attributes = Mapping[str, Sequence[str]]
Weights = Mapping[str, Mapping[str, int]]
Nft = dict[str, str]


# ---------------------------------------------------------------- validation

def _check_attributes(attributes: Attributes) -> None:
    """Reject an empty collection, an empty attribute and a repeated value."""
    if not attributes:
        raise ValueError("at least one attribute is required")
    for name, values in attributes.items():
        if len(values) == 0:
            raise ValueError(f"attribute {name!r} has no values")
        if len(set(values)) != len(values):
            raise ValueError(f"attribute {name!r} repeats a value")


def _check_count(count: int) -> None:
    if isinstance(count, bool) or not isinstance(count, int) or count < 0:
        raise ValueError("count must be an integer that is at least 0")


def _check_value_weights(name: str, values: Sequence[str],
                         weights: Mapping[str, int]) -> None:
    """Every listed value needs one positive integer weight, and nothing else."""
    if set(weights) != set(values):
        raise ValueError(f"weights of {name!r} must name exactly its values")
    for weight in weights.values():
        if isinstance(weight, bool) or not isinstance(weight, int) or weight <= 0:
            raise ValueError("weights must be positive integers")


def _weight_rows(attributes: Attributes,
                 weights: Optional[Weights]) -> list[list[int]]:
    """One list of weights per attribute. A missing attribute gets all ones."""
    weights = weights or {}
    for name in weights:
        if name not in attributes:
            raise ValueError(f"unknown weighted attribute {name!r}")
    rows = []
    for name, values in attributes.items():
        if name in weights:
            _check_value_weights(name, values, weights[name])
            rows.append([weights[name][value] for value in values])
        else:
            rows.append([1] * len(values))
    return rows


# ------------------------------------------------- counting and listing

def count_unique(attributes: Attributes) -> int:
    """Return how many different NFTs the attributes allow."""
    _check_attributes(attributes)
    total = 1
    for values in attributes.values():
        total *= len(values)
    return total


def list_all_nfts(attributes: Attributes) -> list[Nft]:
    """Return every different NFT once.

    The order follows the listed order of the values, and the last attribute
    changes fastest.
    """
    _check_attributes(attributes)
    return [dict(zip(attributes, combo)) for combo in product(*attributes.values())]


# ------------------------------------------------- repeats allowed

def generate_nfts(attributes: Attributes, count: int, rng: Random,
                  weights: Optional[Weights] = None) -> list[Nft]:
    """Return `count` independent random NFTs, where repeats are allowed.

    An attribute named in `weights` picks each value with probability equal to
    its weight over the sum of the weights. Other attributes use equal chances.
    """
    _check_attributes(attributes)
    _check_count(count)
    rows = _weight_rows(attributes, weights)
    return [
        {name: rng.choices(values, row)[0]
         for (name, values), row in zip(attributes.items(), rows)}
        for _ in range(count)
    ]


# ------------------------------------------------- base problem

def _decode(index: int, attributes: Attributes) -> Nft:
    """Turn a number in [0, total) into the NFT at that place in the listing."""
    positions = []
    for values in reversed(list(attributes.values())):
        index, position = divmod(index, len(values))
        positions.append(position)
    positions.reverse()
    return {name: values[position]
            for (name, values), position in zip(attributes.items(), positions)}


def _distinct_numbers(total: int, count: int, rng: Random) -> list[int]:
    """Pick `count` different numbers from [0, total) in uniform random order.

    This is Floyd's method. It makes exactly `count` draws and never retries.
    random.sample(range(total), count) is the library form, but it needs
    len(range(total)), which overflows once total passes sys.maxsize.
    """
    chosen: set[int] = set()
    order: list[int] = []
    for top in range(total - count, total):
        pick = rng.randrange(top + 1)
        if pick in chosen:
            pick = top          # top is new, since earlier picks are below it
        chosen.add(pick)
        order.append(pick)
    rng.shuffle(order)          # Floyd gives a uniform set, not a uniform order
    return order


def generate_unique_nfts(attributes: Attributes, count: int,
                         rng: Random) -> list[Nft]:
    """Return `count` different random NFTs.

    Every ordered list of `count` different NFTs is equally likely. Raise
    ValueError when `count` is larger than the number of different NFTs.
    """
    total = count_unique(attributes)
    _check_count(count)
    if count > total:
        raise ValueError(f"only {total} different NFTs exist")
    return [_decode(i, attributes) for i in _distinct_numbers(total, count, rng)]


# ------------------------------------------------- weighted, no repeats

class _Node:
    """A prefix of chosen values, with the weight already issued below it."""

    __slots__ = ("issued", "children")

    def __init__(self) -> None:
        self.issued = 0
        self.children: dict[int, _Node] = {}


class NFTMinter:
    """Issues one random NFT per call and never issues the same NFT twice."""

    def __init__(self, attributes: Attributes, rng: Random,
                 weights: Optional[Weights] = None) -> None:
        """Set up a fresh collection in which nothing has been issued.

        `weights` maps an attribute name to one positive integer per value.
        """
        _check_attributes(attributes)
        self._names = list(attributes)
        self._values = [list(values) for values in attributes.values()]
        self._rows = _weight_rows(attributes, weights)
        self._rng = rng
        self._left = count_unique(attributes)
        # _below[i] is the total weight of all completions of attributes i, i+1...
        self._below = [1] * (len(self._rows) + 1)
        for i in range(len(self._rows) - 1, -1, -1):
            self._below[i] = sum(self._rows[i]) * self._below[i + 1]
        self._root = _Node()

    def remaining(self) -> int:
        """Return how many different NFTs have not been issued yet."""
        return self._left

    def mint(self) -> Nft:
        """Return one NFT that this object has not issued before.

        The weight of an NFT is the product of the weights of its values. Each
        NFT that is still available is picked with probability equal to its
        weight over the total weight still available. Raise LookupError when
        every NFT has been issued.
        """
        if self._left == 0:
            raise LookupError("every NFT has been issued")
        # Lay the available NFTs on a line, each as long as its weight, and
        # find the one that holds a random integer point.
        ticket = self._rng.randrange(self._below[0] - self._root.issued)
        node, weight = self._root, 1
        path, nft = [node], {}
        for i, row in enumerate(self._rows):
            for position, value_weight in enumerate(row):
                child = node.children.get(position)
                issued = child.issued if child is not None else 0
                free = weight * value_weight * self._below[i + 1] - issued
                if ticket < free:
                    break
                ticket -= free
            if child is None:
                child = node.children[position] = _Node()
            node = child
            weight *= value_weight
            path.append(node)
            nft[self._names[i]] = self._values[i][position]
        for visited in path:
            visited.issued += weight
        self._left -= 1
        return nft


def generate_unique_weighted_nfts(attributes: Attributes, weights: Weights,
                                  count: int, rng: Random) -> list[Nft]:
    """Return `count` different NFTs, picked one after another by weight.

    Each pick follows the rule of NFTMinter.mint. Raise ValueError when `count`
    is larger than the number of different NFTs.
    """
    minter = NFTMinter(attributes, rng, weights)
    _check_count(count)
    if count > minter.remaining():
        raise ValueError(f"only {minter.remaining()} different NFTs exist")
    return [minter.mint() for _ in range(count)]


# ------------------------------------------------- exact split

def split_count(count: int, shares: Sequence[int]) -> list[int]:
    """Split `count` into whole parts in proportion to `shares`.

    Round every part down, then give the leftover units, one each, to the parts
    with the largest fractions. The earlier part wins a tie.
    """
    _check_count(count)
    if not shares:
        raise ValueError("at least one share is required")
    for share in shares:
        if isinstance(share, bool) or not isinstance(share, int) or share <= 0:
            raise ValueError("shares must be positive integers")
    whole = sum(shares)
    parts = [count * share // whole for share in shares]
    # sorted is stable, so equal fractions keep their listed order.
    by_fraction = sorted(range(len(shares)),
                         key=lambda i: -(count * shares[i] % whole))
    for i in by_fraction[:count - sum(parts)]:
        parts[i] += 1
    return parts


def generate_unique_quota_nfts(attributes: Attributes, attribute: str,
                               shares: Mapping[str, int], count: int,
                               rng: Random) -> list[Nft]:
    """Return `count` different NFTs with an exact split on one attribute.

    The number of NFTs per value of `attribute` follows split_count, with the
    values in listed order. Every ordered result with that split is equally
    likely. Raise ValueError when some value cannot fill its part.
    """
    _check_attributes(attributes)
    _check_count(count)
    if attribute not in attributes:
        raise ValueError(f"unknown attribute {attribute!r}")
    values = attributes[attribute]
    _check_value_weights(attribute, values, shares)
    result: list[Nft] = []
    for value, part in zip(values, split_count(count, [shares[v] for v in values])):
        # Fixing one value leaves a smaller copy of the base problem.
        fixed = {**attributes, attribute: [value]}
        if part > count_unique(fixed):
            raise ValueError(f"{value!r} has too few different NFTs for {part}")
        result.extend(generate_unique_nfts(fixed, part, rng))
    rng.shuffle(result)
    return result
