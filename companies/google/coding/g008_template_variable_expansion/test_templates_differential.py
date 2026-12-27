"""Direct substitution for percent-templates, with a visited-set cycle check."""
from __future__ import annotations

import random
import string
import unittest

SEED = 20261211


def _name_ok(name):
    if not name or not (name[0].isalpha() or name[0] == "_"):
        return False
    return all(ch.isalnum() or ch == "_" for ch in name)


def _tokens(text):
    out = []
    i = 0
    buf = []
    while i < len(text):
        if text[i] != "%":
            buf.append(text[i])
            i += 1
            continue
        if buf:
            out.append(("lit", "".join(buf)))
            buf = []
        if i + 1 < len(text) and text[i + 1] == "%":
            out.append(("lit", "%"))
            i += 2
            continue
        j = text.find("%", i + 1)
        if j == -1 or not _name_ok(text[i + 1:j]):
            raise ValueError("syntax")
        out.append(("ref", text[i + 1:j]))
        i = j + 1
    if buf:
        out.append(("lit", "".join(buf)))
    return out


def oracle_expand(mapping, text):
    visiting = set()

    def resolve(name):
        if name in visiting:
            raise RuntimeError("cycle")
        if name not in mapping:
            raise KeyError(name)
        visiting.add(name)
        parts = []
        for kind, val in _tokens(mapping[name]):
            parts.append(val if kind == "lit" else resolve(val))
        visiting.remove(name)
        return "".join(parts)

    parts = []
    for kind, val in _tokens(text):
        parts.append(val if kind == "lit" else resolve(val))
    return "".join(parts)


class TemplatesDifferential(unittest.TestCase):
    def test_five_hundred_cases(self):
        import solution

        rng = random.Random(SEED)
        names = ["A", "B", "C", "D"]
        checked = 0
        while checked < 500:
            mapping = {}
            for name in names[: rng.randint(0, 4)]:
                pieces = []
                for _ in range(rng.randint(0, 3)):
                    if rng.random() < 0.5:
                        pieces.append(rng.choice(string.ascii_lowercase[:4]))
                    else:
                        pieces.append("%" + rng.choice(names) + "%")
                if rng.random() < 0.2:
                    pieces.append("%%")
                mapping[name] = "".join(pieces)
            text_bits = []
            for _ in range(rng.randint(0, 3)):
                text_bits.append(rng.choice(list(string.ascii_lowercase[:3]) + ["%" + n + "%" for n in names]))
            text = "".join(text_bits)
            try:
                want = oracle_expand(mapping, text)
                want_err = None
            except (ValueError, KeyError, RuntimeError) as exc:
                want = None
                want_err = type(exc)
            try:
                got = solution.expand_template(mapping, text)
                got_err = None
            except solution.TemplateSyntaxError:
                got = None
                got_err = ValueError
            except solution.UndefinedVariableError:
                got = None
                got_err = KeyError
            except solution.CycleError:
                got = None
                got_err = RuntimeError
            if want_err != got_err or (want_err is None and got != want):
                self.fail(f"expand seed {SEED} {mapping} text {text!r} got {(got, got_err)} want {(want, want_err)}")
            checked += 1


if __name__ == "__main__":
    unittest.main()
