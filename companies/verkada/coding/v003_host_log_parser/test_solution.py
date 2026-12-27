import itertools
import os
import random
import tempfile
import tracemalloc
import unittest

from solution import parse_line, parse_line_alternative, parse_lines, parse_log

PARSERS = (parse_line, parse_line_alternative)
T = "2026-09-29T22:15:30Z"

SOURCE_EXAMPLES = [
    (
        r'2026-09-29T22:15:30Z host=cam-01 event="camera offline" status=failed retries=3',
        {"timestamp": "2026-09-29T22:15:30Z", "host": "cam-01", "event": "camera offline",
         "status": "failed", "retries": "3"},
    ),
    (
        r'2026-09-29 22:15:31.450 host=gw-99 ip=192.168.1.1 msg="handshake failed: connection reset" code=500',
        {"timestamp": "2026-09-29 22:15:31.450", "host": "gw-99", "ip": "192.168.1.1",
         "msg": "handshake failed: connection reset", "code": "500"},
    ),
    (
        r'2026-09-29T22:15:33Z event="firmware update" details="version=\"2.4.1\" reboot=true" note=""',
        {"timestamp": "2026-09-29T22:15:33Z", "event": "firmware update",
         "details": 'version="2.4.1" reboot=true', "note": ""},
    ),
]


def is_digits(text, count=None):
    if not text or (count is not None and len(text) != count):
        return False
    return all(c in "0123456789" for c in text)


def brute_time(text):
    if text.endswith("Z"):
        text = text[:-1]
    else:
        for size in (5, 6):
            tail = text[-size:]
            if (len(tail) == size and tail[0] in "+-" and is_digits(tail[1:3], 2)
                    and is_digits(tail[-2:], 2) and (size == 5 or tail[3] == ":")):
                text = text[:-size]
                break
    head, dot, fraction = text.partition(".")
    if dot and not is_digits(fraction):
        return False
    parts = head.split(":")
    return len(parts) == 3 and all(is_digits(p, 2) for p in parts)


def brute_date(text):
    parts = text.split("-")
    return len(parts) == 3 and [len(p) for p in parts] == [4, 2, 2] and all(map(is_digits, parts))


def brute_parse(line):
    """Slow and literal reference: it cuts the line into pieces and checks each one."""
    if line.endswith("\n"):
        line = line[:-1]
    if line.endswith("\r"):
        line = line[:-1]
    if not line.strip():
        return None

    def token_end(start):
        ends = [j for j in range(start, len(line)) if line[j] in " \t"]
        return ends[0] if ends else len(line)

    end = token_end(0)
    first = line[:end]
    if "T" in first:
        date, _, time = first.partition("T")
    else:
        if line[end:end + 1] != " ":
            raise ValueError("no time")
        date, start = first, end + 1
        end = token_end(start)
        time = line[start:end]
    if not (brute_date(date) and brute_time(time)):
        raise ValueError("bad timestamp")
    record = {"timestamp": line[:end]}
    rest = line[end:]
    while rest.strip(" \t"):
        rest = rest.lstrip(" \t")
        key, equals, rest = rest.partition("=")
        if not equals or not key or not all(c.isalnum() or c in "_.-" for c in key):
            raise ValueError("bad key")
        if rest.startswith('"'):
            close = None
            for j in range(1, len(rest)):
                before = rest[1:j]
                slashes = len(before) - len(before.rstrip("\\"))
                if rest[j] == '"' and slashes % 2 == 0:
                    close = j
                    break
            if close is None:
                raise ValueError("open quote")
            body, rest = rest[1:close], rest[close + 1:]
            if rest and rest[0] not in " \t":
                raise ValueError("junk after quote")
            value = "\\".join(chunk.replace('\\"', '"') for chunk in body.split("\\\\"))
        else:
            cut = min([i for i in (rest.find(" "), rest.find("\t")) if i >= 0] or [len(rest)])
            value, rest = rest[:cut], rest[cut:]
        record[key] = value
    return record


def outcome(parser, line):
    try:
        return parser(line)
    except ValueError:
        return "error"


def encode(value):
    return '"' + value.replace("\\", "\\\\").replace('"', '\\"') + '"'


class TestParseLine(unittest.TestCase):
    def check(self, line, expected):
        for parser in PARSERS:
            with self.subTest(parser=parser.__name__, line=line[:80]):
                self.assertEqual(parser(line), expected)

    def rejects(self, *lines):
        for line in lines:
            for parser in PARSERS:
                with self.subTest(parser=parser.__name__, line=line):
                    with self.assertRaises(ValueError):
                        parser(line)

    def test_source_examples(self):
        for line, expected in SOURCE_EXAMPLES:
            self.check(line, expected)
            self.check(line + "\n", expected)
            self.check(line + "\r\n", expected)

    def test_blank_lines(self):
        for line in ("", "\n", "\r\n", "   ", "\t \t\n"):
            self.check(line, None)

    def test_timestamp_only(self):
        self.check(T, {"timestamp": T})
        self.check(T + " \t ", {"timestamp": T})
        self.check("2026-09-29 22:15:31", {"timestamp": "2026-09-29 22:15:31"})

    def test_offset_timestamps(self):
        for stamp in ("2026-09-29T22:15:30+05:30", "2026-09-29T22:15:30.5-0600"):
            self.check(stamp + " a=1", {"timestamp": stamp, "a": "1"})

    def test_bad_timestamps(self):
        self.rejects(
            "host=a", "2026-09-29 host=a", "2026-09-29  22:15:31 a=1", "2026-09-29\t22:15:31 a=1",
            " " + T + " a=1", "2026-09-29T22:15:30Za=1", T + "a=1", "2026-9-29T22:15:30Z a=1",
            "\u0662\u0660\u0662\u0666-09-29T22:15:30Z a=1",
        )

    def test_separators(self):
        self.check(T + "  a=1 \t\t b=2  ", {"timestamp": T, "a": "1", "b": "2"})
        self.check(T + '\ta="x   y"', {"timestamp": T, "a": "x   y"})

    def test_key_characters(self):
        self.check(T + " a.b-c_9=1 caf\u00e9=2", {"timestamp": T, "a.b-c_9": "1", "caf\u00e9": "2"})

    def test_unquoted_values(self):
        self.check(T + " a=b=c d= e=x\"y f=p\\q g=",
                   {"timestamp": T, "a": "b=c", "d": "", "e": 'x"y', "f": "p\\q", "g": ""})

    def test_escapes(self):
        self.check(T + r' p="C:\temp\n"', {"timestamp": T, "p": r"C:\temp\n"})
        self.check(T + r' p="end\\" q=1', {"timestamp": T, "p": "end\\", "q": "1"})
        self.check(T + r' p="\\\"" q=""', {"timestamp": T, "p": '\\"', "q": ""})

    def test_repeated_key_and_timestamp_key(self):
        self.check(T + " a=1 a=2", {"timestamp": T, "a": "2"})
        self.check(T + " timestamp=x", {"timestamp": "x"})

    def test_malformed_pairs(self):
        self.rejects(
            T + " oops", T + " a=1 oops", T + " =1", T + " a =1", T + ' a="open',
            T + ' a="ends with slash\\"', T + ' a="x"y', T + ' a="x"b=1', T + ' a="', T + " a!=1",
        )

    def test_long_values(self):
        big = "x y " * 50_000
        self.check(T + ' m="' + big + '" n=1', {"timestamp": T, "m": big, "n": "1"})


class TestStreaming(unittest.TestCase):
    def test_order_and_blank_lines(self):
        lines = ["\n", SOURCE_EXAMPLES[0][0] + "\n", "   \n", SOURCE_EXAMPLES[1][0]]
        self.assertEqual(list(parse_lines(lines)), [SOURCE_EXAMPLES[0][1], SOURCE_EXAMPLES[1][1]])
        self.assertEqual(list(parse_lines([])), [])

    def test_is_lazy_on_an_endless_input(self):
        pulled = []

        def endless():
            for i in itertools.count():
                if i > 1000:
                    raise AssertionError("the input was read far ahead")
                pulled.append(i)
                yield f"{T} n={i}\n"

        records = parse_lines(endless())
        self.assertEqual(next(records)["n"], "0")
        self.assertEqual(pulled, [0])
        self.assertEqual(next(records)["n"], "1")
        self.assertEqual(pulled, [0, 1])

    def test_error_policy(self):
        lines = [T + " a=1", "", "garbage", T + " a=2"]
        records = parse_lines(lines)
        self.assertEqual(next(records)["a"], "1")
        with self.assertRaisesRegex(ValueError, "line 3"):
            next(records)
        self.assertEqual([r["a"] for r in parse_lines(lines, on_error="skip")], ["1", "2"])
        with self.assertRaises(ValueError):
            list(parse_lines(lines, on_error="ignore"))


class TestParseLog(unittest.TestCase):
    def write(self, data):
        handle = tempfile.NamedTemporaryFile(delete=False)
        handle.write(data)
        handle.close()
        self.addCleanup(os.unlink, handle.name)
        return handle.name

    def test_file_with_bom_crlf_and_no_final_newline(self):
        data = "\ufeff" + "\r\n".join(line for line, _ in SOURCE_EXAMPLES)
        path = self.write(data.encode("utf-8"))
        self.assertEqual(list(parse_log(path)), [e for _, e in SOURCE_EXAMPLES])

    def test_lone_cr_stays_inside_a_value(self):
        path = self.write((T + ' a="x\ry"\n').encode())
        self.assertEqual(list(parse_log(path)), [{"timestamp": T, "a": "x\ry"}])

    def test_bad_byte_does_not_stop_the_stream(self):
        path = self.write(T.encode() + b" a=\xff\n" + T.encode() + b" a=2\n")
        self.assertEqual([r["a"] for r in parse_log(path)], ["\ufffd", "2"])

    def test_skip_policy_reaches_the_file_reader(self):
        path = self.write(b"junk\n" + T.encode() + b" a=1\n")
        self.assertEqual(len(list(parse_log(path, on_error="skip"))), 1)
        with self.assertRaises(ValueError):
            list(parse_log(path))

    def test_memory_does_not_grow_with_the_file(self):
        line = (T + ' host=cam-01 msg="' + "z" * 100 + '"\n').encode()
        path = self.write(line * 20_000)  # about 2.7 MB
        tracemalloc.start()
        try:
            count = sum(1 for _ in parse_log(path))
            peak = tracemalloc.get_traced_memory()[1]
        finally:
            tracemalloc.stop()
        self.assertEqual(count, 20_000)
        self.assertLess(peak, 500_000)


class TestRandomized(unittest.TestCase):
    def test_round_trip(self):
        rng = random.Random(3)
        keys = ["a", "b.c", "d-e", "f_1", "host", "9"]
        for _ in range(1000):
            line = rng.choice([T, "2026-09-29 22:15:31.450"])
            expected = {"timestamp": line}
            for _ in range(rng.randrange(6)):
                key = rng.choice(keys)
                if rng.random() < 0.5:
                    value = "".join(rng.choice('ab =\\"\t.') for _ in range(rng.randrange(8)))
                    token = encode(value)
                else:
                    value = token = "".join(rng.choice("ab=1.:") for _ in range(rng.randrange(6)))
                line += rng.choice([" ", "  ", "\t"]) + key + "=" + token
                expected[key] = value
            for parser in PARSERS:
                self.assertEqual(parser(line), expected, repr(line))

    def test_random_damage_matches_brute_force(self):
        rng = random.Random(29)
        heads = [T, "2026-09-29 22:15:31", "2026-09-29", "x", "", "2026-09-29T22:15:30+05:30"]
        bits = ["a", "b", "=", "=", '"', '"', "\\", " ", " ", "\t", "-", "!", "1", ":", "\r"]
        seen = {"error": 0, "ok": 0}
        for _ in range(6000):
            line = rng.choice(heads) + rng.choice([" ", " ", ""])
            if rng.random() < 0.5:
                line += rng.choice(["a=", 'a="'])
            line += "".join(rng.choice(bits) for _ in range(rng.randrange(12)))
            expected = outcome(brute_parse, line)
            seen["error" if expected == "error" else "ok"] += 1
            for parser in PARSERS:
                self.assertEqual(outcome(parser, line), expected, repr(line))
        self.assertGreater(min(seen.values()), 500)


class TestAdversarial(unittest.TestCase):
    def test_only_space_and_tab_separate(self):
        line = T + " a=1\u00a0b=2 c=3\x0c"
        for parser in PARSERS:
            self.assertEqual(parser(line), {"timestamp": T, "a": "1\u00a0b=2", "c": "3\x0c"})

    def test_non_ascii_digits_after_the_date(self):
        for stamp in ("2026-09-29T22:15:3\u0660Z", "2026-09-29T22:15:30.\u0665Z",
                      "2026-09-29T22:15:30+0\u0665:30"):
            for parser in PARSERS:
                with self.subTest(stamp=stamp, parser=parser.__name__), self.assertRaises(ValueError):
                    parser(stamp + " a=1")

    def test_quote_closed_by_the_last_character(self):
        for parser in PARSERS:
            self.assertEqual(parser(T + ' a="\t\\\\"')["a"], "\t\\")
            with self.assertRaises(ValueError):
                parser(T + ' a="x\\')

    def test_long_runs_of_separators_and_backslashes(self):
        for tail in (" " * 100_000 + "!", ' a="' + "\\" * 100_001):
            for parser in PARSERS:
                with self.assertRaises(ValueError):
                    parser(T + tail)


if __name__ == "__main__":
    unittest.main()
