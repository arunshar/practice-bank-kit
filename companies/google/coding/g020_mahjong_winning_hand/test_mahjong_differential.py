"""Try every pair and every multiset of melds that fits inside the hand, and check special hands by their definitions."""
from __future__ import annotations

import random
import unittest
from collections import Counter

SEED = 20261211

# Tile types from question.md: three suits of ranks 1 to 9, then seven honors.
SUIT_BASES = (0, 9, 18)
HONORS = tuple(range(27, 34))
ALL_TYPES = tuple(range(34))
ORPHANS = frozenset([b + r for b in SUIT_BASES for r in (0, 8)] + list(HONORS))


def _every_meld():
    """Every triplet of any tile, and every run of three ranks inside one suit."""
    melds = [(t, t, t) for t in ALL_TYPES]
    for base in SUIT_BASES:
        for rank in range(1, 8):
            t = base + rank - 1
            melds.append((t, t + 1, t + 2))
    return [Counter(m) for m in melds]


MELDS = _every_meld()


def _melds_fit(left, k, first):
    """Enumerate multisets of k melds (by nondecreasing index) that fit in `left`."""
    if k == 0:
        return True
    for i in range(first, len(MELDS)):
        need = MELDS[i]
        if all(left[t] >= c for t, c in need.items()):
            for t, c in need.items():
                left[t] -= c
            ok = _melds_fit(left, k - 1, i)
            for t, c in need.items():
                left[t] += c
            if ok:
                return True
    return False


def oracle_cover(tiles, melds):
    """True when one pair plus `melds` melds fit inside the hand as a sub-multiset."""
    counts = Counter(tiles)
    for p in sorted(counts):
        if counts[p] >= 2:
            counts[p] -= 2
            ok = _melds_fit(counts, melds, 0)
            counts[p] += 2
            if ok:
                return True
    return False


def oracle_exact(tiles, melds=4):
    return len(tiles) == 3 * melds + 2 and oracle_cover(tiles, melds)


def oracle_subset(tiles, melds=2):
    return len(tiles) >= 3 * melds + 2 and oracle_cover(tiles, melds)


def oracle_seven_pairs(tiles, allow_duplicate_pairs=False):
    if len(tiles) != 14:
        return False
    s = sorted(tiles)
    pairs = []
    for i in range(0, 14, 2):
        if s[i] != s[i + 1]:
            return False
        pairs.append(s[i])
    return allow_duplicate_pairs or len(set(pairs)) == 7


def oracle_orphans(tiles):
    return len(tiles) == 14 and set(tiles) == ORPHANS


def oracle_win(tiles, special_hands=True):
    if oracle_exact(tiles, 4):
        return True
    return special_hands and (oracle_seven_pairs(tiles) or oracle_orphans(tiles))


def oracle_waits(hand13, special_hands=True):
    out = []
    for t in ALL_TYPES:
        if list(hand13).count(t) < 4 and oracle_win(list(hand13) + [t], special_hands):
            out.append(t)
    return out


def oracle_parse(groups):
    """groups is a list of (suit letter, digits). Returns the tile values."""
    out = []
    for suit, digits in groups:
        for d in digits:
            if suit == "z":
                out.append(26 + d)
            else:
                out.append({"m": 0, "p": 9, "s": 18}[suit] + d - 1)
    return out


def _p(text):
    """Read compact notation such as '123m11z' into tile values, for building inputs."""
    groups, digits = [], []
    for ch in text:
        if ch.isdigit():
            digits.append(int(ch))
        else:
            groups.append((ch, digits))
            digits = []
    return oracle_parse(groups)


def _legal(hand):
    return all(0 <= t <= 33 for t in hand) and all(c <= 4 for c in Counter(hand).values())


def _built_winner(rng, melds=4):
    """A legal hand made of one random pair and `melds` random melds."""
    while True:
        p = rng.choice(ALL_TYPES)
        hand = [p, p]
        for _ in range(melds):
            hand.extend(rng.choice(MELDS).elements())
        if _legal(hand):
            rng.shuffle(hand)
            return hand


def _draw(rng, n, types):
    wall = [t for t in types for _ in range(4)]
    return rng.sample(wall, n)


def _mutate(rng, hand):
    """Replace one tile with a random tile, keeping the hand legal."""
    while True:
        out = list(hand)
        if out:
            out[rng.randrange(len(out))] = rng.choice(ALL_TYPES)
        if _legal(out):
            return out


def _seven_pairs_shape(rng):
    if rng.random() < 0.3:
        vals = rng.sample(ALL_TYPES, 6)
        vals.append(vals[0])
    else:
        vals = rng.sample(ALL_TYPES, 7)
    hand = [v for v in vals for _ in range(2)]
    rng.shuffle(hand)
    return hand


def _orphans_shape(rng):
    hand = sorted(ORPHANS) + [rng.choice(sorted(ORPHANS))]
    rng.shuffle(hand)
    return hand


def _fourteen(rng):
    """A 14-tile legal hand from one of several shapes."""
    kind = rng.randrange(7)
    small = [0, 1, 2, 3, 4, 5, 6, 9, 10, 11, 27, 28]
    if kind == 0:
        return _built_winner(rng)
    if kind == 1:
        return _mutate(rng, _built_winner(rng))
    if kind == 2:
        return _draw(rng, 14, small)
    if kind == 3:
        return _draw(rng, 14, ALL_TYPES)
    if kind == 4:
        h = _seven_pairs_shape(rng)
        return h if rng.random() < 0.5 else _mutate(rng, h)
    if kind == 5:
        h = _orphans_shape(rng)
        return h if rng.random() < 0.5 else _mutate(rng, h)
    return _draw(rng, 14, [0, 1, 2, 3, 4, 5, 6, 7, 8])


class MahjongDifferential(unittest.TestCase):
    def test_five_hundred_cases(self):
        import solution

        rng = random.Random(SEED)
        checked = 0
        P = _p

        def cmp(label, got, want, arg):
            nonlocal checked
            if got != want:
                self.fail(f"{label} got {got!r} want {want!r} seed {SEED} {arg!r}")
            checked += 1

        def check_hand(h):
            cmp("is_standard_win", solution.is_standard_win(h), oracle_exact(h, 4), h)
            cmp("is_seven_pairs", solution.is_seven_pairs(h), oracle_seven_pairs(h), h)
            cmp("is_seven_pairs dup", solution.is_seven_pairs(h, allow_duplicate_pairs=True),
                oracle_seven_pairs(h, True), h)
            cmp("is_thirteen_orphans", solution.is_thirteen_orphans(h), oracle_orphans(h), h)
            cmp("is_winning_hand", solution.is_winning_hand(h), oracle_win(h), h)
            cmp("is_winning_hand plain", solution.is_winning_hand(h, special_hands=False),
                oracle_win(h, False), h)

        # Hand-picked edge samples.
        cmp("ORPHAN_TILES", sorted(solution.ORPHAN_TILES), sorted(ORPHANS), "constant")
        edge_hands = [
            [], [5], [5, 5],
            P("123456789m123p55s"), P("111m999p11s555z777z"), P("111222333m456p77s"),
            P("11123456789995m"), P("123456m123p11s89m1z"), P("89m1p123456p789s11z"),
            P("123z456p789p123s55m"), P("111z222z333z444z55z"), P("555666777z11z123m"),
            P("567z123m456m789m11p"), P("11112345678999m"), P("11112222333344m"),
            P("1199m2255p3388s11z"), P("1111m2255p3388s11z"), P("112233m445566p77s"),
            P("11223344556677z"), P("789m789p789s11z123m"), P("9m12p345p678p999s11z"),
            sorted(ORPHANS) + [33], sorted(ORPHANS)[:-1] + [0, 4],
            P("19m19p19s1234567z"),
        ]
        for h in edge_hands:
            check_hand(h)
            check_hand(tuple(h))
        for h, m in [([], 0), ([5, 5], 0), ([5, 6], 0), ([33, 33], 0), (P("111m"), 1), (P("11123m"), 1),
                     (P("11223344m"), 2), (P("11122233m"), 2), (P("12223334m"), 2),
                     (P("111222333m444555666p123777888999s11z"), 10),
                     (P("111222333m444555666p123777888999s11z"), 9),
                     (P("123456789m123p55s"), 3)]:
            cmp("is_standard_win melds", solution.is_standard_win(h, melds=m), oracle_exact(h, m), (h, m))
        for h, m in [([], 0), ([], 2), ([7, 3, 7], 0), (P("123m456p99s1357z24z"), 2),
                     (P("147m258p369s1234z"), 2), (P("123m11p"), 2), (P("123456789m123p55s"), 4),
                     (P("11112345678999m"), 3), (P("11223344556677z"), 1)]:
            cmp("has_pair_and_melds_subset", solution.has_pair_and_melds_subset(h, m), oracle_subset(h, m),
                (h, m))
        for h13 in [P("1112345678999m"), P("123m456p789s1112z"), sorted(ORPHANS), P("1111m234p567p789p"),
                    P("1199m2255p3388s1z"), P("1111m2255p3388s1z"), P("2223334445556m")]:
            for sp in (True, False):
                cmp("winning_tiles", solution.winning_tiles(h13, special_hands=sp), oracle_waits(h13, sp),
                    (h13, sp))

        # Documented errors: a value outside 0..33 or more than four copies raises ValueError.
        bad14 = [
            [34] + P("23m456p789s111z22z"), [-1] + P("23m456p789s111z22z"),
            [0] * 5 + P("456p789s111z"), [33] * 5 + P("456p789s111z"),
        ]
        for h in bad14:
            self.assertEqual(len(h), 14)
            for name, call in [
                ("is_standard_win", lambda h=h: solution.is_standard_win(h)),
                ("has_pair_and_melds_subset", lambda h=h: solution.has_pair_and_melds_subset(h, 2)),
                ("is_seven_pairs", lambda h=h: solution.is_seven_pairs(h)),
                ("is_thirteen_orphans", lambda h=h: solution.is_thirteen_orphans(h)),
                ("is_winning_hand", lambda h=h: solution.is_winning_hand(h)),
                ("winning_tiles", lambda h=h: solution.winning_tiles(h[:13])),
            ]:
                with self.assertRaises(ValueError, msg=f"{name} seed {SEED} {h!r}"):
                    call()
                checked += 1
        for h13 in [[], [5], P("123m"), P("1112345678999m") + [9]]:
            with self.assertRaises(ValueError, msg=f"winning_tiles size seed {SEED} {h13!r}"):
                solution.winning_tiles(h13)
            checked += 1
        for text in ["12", "8z", "9z", "0z", "123m45"]:
            with self.assertRaises(ValueError, msg=f"parse seed {SEED} {text!r}"):
                solution.parse(text)
            checked += 1

        # Random cases: at least 800 more comparisons beyond the edge samples.
        small = [0, 1, 2, 3, 4, 9, 10, 11, 27]
        edge_checked = checked
        while checked - edge_checked < 800:
            h = _fourteen(rng)
            check_hand(h if rng.random() < 0.8 else tuple(h))

            m = rng.randint(0, 5)
            n = 3 * m + 2 if rng.random() < 0.7 else max(0, 3 * m + 2 + rng.choice([-1, 1, 3]))
            if rng.random() < 0.5 and n == 3 * m + 2:
                h = _built_winner(rng, m)
                if rng.random() < 0.5:
                    h = _mutate(rng, h)
            else:
                h = _draw(rng, n, small)
            cmp("is_standard_win melds", solution.is_standard_win(h, melds=m), oracle_exact(h, m), (h, m))

            m = rng.randint(0, 4)
            n = rng.randint(0, 14)
            h = _draw(rng, n, small if rng.random() < 0.7 else ALL_TYPES)
            if rng.random() < 0.3:
                h = _mutate(rng, _built_winner(rng, rng.randint(0, 4)))
            cmp("has_pair_and_melds_subset", solution.has_pair_and_melds_subset(h, m), oracle_subset(h, m), (h, m))

            if rng.random() < 0.4:
                full = _fourteen(rng) if rng.random() < 0.5 else _built_winner(rng)
                h13 = list(full)
                del h13[rng.randrange(14)]
                sp = rng.random() < 0.7
                cmp("winning_tiles", solution.winning_tiles(h13, special_hands=sp), oracle_waits(h13, sp), (h13, sp))

            groups = []
            for _ in range(rng.randint(1, 4)):
                suit = rng.choice("mpsz")
                top = 7 if suit == "z" else 9
                groups.append((suit, [rng.randint(1, top) for _ in range(rng.randint(1, 4))]))
            text = "".join("".join(map(str, ds)) + s + rng.choice(["", " "]) for s, ds in groups)
            cmp("parse", solution.parse(text), oracle_parse(groups), text)


if __name__ == "__main__":
    unittest.main()
