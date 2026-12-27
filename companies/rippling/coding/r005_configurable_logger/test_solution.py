"""Tests for r005. They import only from the module solution."""

import contextlib
import io
import os
import random
import sqlite3
import tempfile
import unittest

from solution import (
    CapitalizeHandler,
    IndependentLogger,
    LogHandler,
    Logger,
    RemoveStringHandler,
    StoreHandler,
    SubstringStore,
    TruncateHandler,
    WordStore,
    build_handlers,
)


def fill(store, messages):
    for message in messages:
        store.append(message)
    return store


def brute_word_search(messages, keywords):
    return [m for m in messages
            if any(k == w for k in keywords for w in m.split(" "))]


def brute_repeats(messages, keywords):
    seen, out = [], []
    for k in keywords:
        if k not in seen:
            seen.append(k)
            out += [m for m in messages if k in m.split(" ")]
    return out


class SourceExamples(unittest.TestCase):
    def test_chain_prints_transformed_message(self):
        logger = Logger([RemoveStringHandler("debug "), TruncateHandler(12),
                         CapitalizeHandler()])
        console = io.StringIO()
        with contextlib.redirect_stdout(console):
            result = logger.log("debug hello world from rippling")
        self.assertEqual(result, "HELLO WORLD ")
        self.assertEqual(console.getvalue(), "HELLO WORLD \n")

    def test_chain_ending_in_store_prints_nothing(self):
        keeper = StoreHandler()
        logger = Logger([RemoveStringHandler("[internal] "),
                         CapitalizeHandler(), keeper])
        console = io.StringIO()
        with contextlib.redirect_stdout(console):
            self.assertIsNone(logger.log("[internal] payroll sync failed"))
            self.assertIsNone(
                logger.log("[internal] employee import completed"))
        self.assertEqual(console.getvalue(), "")
        self.assertEqual(keeper.store.messages(),
                         ["PAYROLL SYNC FAILED", "EMPLOYEE IMPORT COMPLETED"])


class Handlers(unittest.TestCase):
    def test_remove(self):
        self.assertEqual(RemoveStringHandler("ab").handle("abcabdab"),
                         ("cd", True))
        self.assertEqual(RemoveStringHandler("x").handle("abc"), ("abc", True))

    def test_remove_makes_one_pass(self):
        self.assertEqual(RemoveStringHandler("ab").handle("aabb"),
                         ("ab", True))

    def test_remove_rejects_empty_target(self):
        with self.assertRaises(ValueError):
            RemoveStringHandler("")

    def test_truncate_boundaries(self):
        for size, expected in [(0, ""), (2, "ab"), (3, "abc"), (4, "abc")]:
            with self.subTest(size=size):
                self.assertEqual(TruncateHandler(size).handle("abc"),
                                 (expected, True))

    def test_truncate_rejects_negative(self):
        with self.assertRaises(ValueError):
            TruncateHandler(-1)

    def test_wrong_setting_types_fail_at_construction(self):
        for bad in (2.5, "5", None, True):
            with self.subTest(bad=bad), self.assertRaises(TypeError):
                build_handlers([("truncate", {"max_chars": bad})])
        for bad in (5, None, b"x"):
            with self.subTest(bad=bad), self.assertRaises(TypeError):
                RemoveStringHandler(bad)

    def test_capitalize_changes_every_letter(self):
        self.assertEqual(CapitalizeHandler().handle("payroll sync 7"),
                         ("PAYROLL SYNC 7", True))

    def test_store_returns_message_and_refuses_printing(self):
        self.assertEqual(StoreHandler().handle("a b"), ("a b", False))

    def test_default_stores_are_not_shared(self):
        first, second = StoreHandler(), StoreHandler()
        first.handle("a")
        self.assertEqual(second.store.messages(), [])

    def test_given_store_is_used_even_when_empty(self):
        store = SubstringStore()
        StoreHandler(store).handle("payroll")
        self.assertEqual(store.search(["roll"]), ["payroll"])


class Chain(unittest.TestCase):
    def test_order_matters(self):
        out = []
        remove_first = Logger([RemoveStringHandler("ab"), TruncateHandler(3)],
                              out.append)
        cut_first = Logger([TruncateHandler(3), RemoveStringHandler("ab")],
                           out.append)
        self.assertEqual(remove_first.log("abcdef"), "cde")
        self.assertEqual(cut_first.log("abcdef"), "c")
        self.assertEqual(out, ["cde", "c"])

    def test_no_handlers_prints_original(self):
        out = []
        self.assertEqual(Logger([], out.append).log("hi"), "hi")
        self.assertEqual(out, ["hi"])

    def test_empty_result_is_printed_and_is_not_none(self):
        out = []
        self.assertEqual(Logger([TruncateHandler(0)], out.append).log("hi"), "")
        self.assertEqual(out, [""])

    def test_later_handlers_still_run_after_a_refusal(self):
        out, early, late = [], StoreHandler(), StoreHandler()
        logger = Logger([early, CapitalizeHandler(), late], out.append)
        self.assertIsNone(logger.log("hi"))
        self.assertEqual(out, [])
        self.assertEqual(early.store.messages(), ["hi"])
        self.assertEqual(late.store.messages(), ["HI"])

    def test_refusal_is_not_cancelled_by_a_later_handler(self):
        out = []
        logger = Logger([StoreHandler(), CapitalizeHandler()], out.append)
        self.assertIsNone(logger.log("hi"))
        self.assertEqual(out, [])

    def test_handler_list_is_copied(self):
        handlers = [CapitalizeHandler()]
        logger = Logger(handlers, lambda text: None)
        handlers.append(TruncateHandler(0))
        self.assertEqual(logger.log("hi"), "HI")


class Independent(unittest.TestCase):
    def test_each_handler_sees_the_original(self):
        out, keeper = [], StoreHandler()
        logger = IndependentLogger(
            [RemoveStringHandler("hello "), TruncateHandler(4),
             CapitalizeHandler(), keeper], out.append)
        printed = logger.log("hello world")
        self.assertEqual(printed, ["world", "hell", "HELLO WORLD"])
        self.assertEqual(out, printed)
        self.assertEqual(keeper.store.messages(), ["hello world"])

    def test_store_does_not_block_other_handlers(self):
        out = []
        logger = IndependentLogger([StoreHandler(), CapitalizeHandler()],
                                   out.append)
        self.assertEqual(logger.log("hi"), ["HI"])
        self.assertEqual(out, ["HI"])

    def test_no_handlers_prints_nothing(self):
        out = []
        self.assertEqual(IndependentLogger([], out.append).log("hi"), [])
        self.assertEqual(out, [])

    def test_prints_to_console_by_default(self):
        console = io.StringIO()
        with contextlib.redirect_stdout(console):
            IndependentLogger([CapitalizeHandler(),
                               TruncateHandler(1)]).log("hi")
        self.assertEqual(console.getvalue(), "HI\nh\n")


class WordSearch(unittest.TestCase):
    LOGS = ["payroll sync failed", "employee import completed",
            "payroll import failed", "Payroll done"]

    def test_any_keyword_in_order_once(self):
        store = fill(WordStore(), self.LOGS)
        self.assertEqual(store.search(["import", "failed"]), self.LOGS[:3])
        self.assertEqual(store.search(["failed", "payroll"]),
                         [self.LOGS[0], self.LOGS[2]])

    def test_case_modes(self):
        self.assertEqual(fill(WordStore(), self.LOGS).search(["Payroll"]),
                         ["Payroll done"])
        self.assertEqual(
            fill(WordStore(case_sensitive=False), self.LOGS)
            .search(["PAYROLL"]),
            [self.LOGS[0], self.LOGS[2], self.LOGS[3]])

    def test_case_folding_joins_keywords_and_non_ascii_text(self):
        store = fill(WordStore(case_sensitive=False),
                     ["STRASSE open", "stra\u00dfe closed", "x \u0663"])
        self.assertEqual(store.search(["Stra\u00dfe"]),
                         ["STRASSE open", "stra\u00dfe closed"])
        # "Open" and "OPEN" are one keyword here, so nothing repeats.
        self.assertEqual(list(store.search_with_repeats(["Open", "OPEN"])),
                         ["STRASSE open"])
        self.assertEqual(store.search(["3"]), [])

    def test_whole_words_only(self):
        store = fill(WordStore(), self.LOGS)
        self.assertEqual(store.search(["pay"]), [])
        self.assertEqual(store.search(["payrolls"]), [])

    def test_missing_and_empty(self):
        store = fill(WordStore(), self.LOGS)
        self.assertEqual(store.search([]), [])
        self.assertEqual(store.search(["absent"]), [])
        self.assertEqual(store.search(["absent", "done"]), ["Payroll done"])
        self.assertEqual(WordStore().search(["a"]), [])

    def test_equal_texts_are_separate_entries(self):
        store = fill(WordStore(), ["a b", "c", "a b"])
        self.assertEqual(store.search(["a", "b"]), ["a b", "a b"])

    def test_repeated_word_in_message_and_query(self):
        store = fill(WordStore(), ["a a a", "b"])
        self.assertEqual(store.search(["a", "a"]), ["a a a"])

    def test_only_the_space_character_separates(self):
        store = fill(WordStore(), ["", "  a  b ", "c\td"])
        self.assertEqual(store.search(["b"]), ["  a  b "])
        self.assertEqual(store.search(["c"]), [])
        self.assertEqual(store.search(["c\td"]), ["c\td"])

    def test_bad_keywords(self):
        store = fill(WordStore(), self.LOGS)
        for bad in ([""], ["payroll", ""], ["payroll sync"]):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                store.search(bad)
        with self.assertRaises(TypeError):
            store.search("payroll")

    def test_messages_returns_a_copy(self):
        store = fill(WordStore(), ["a"])
        store.messages().append("b")
        self.assertEqual(store.messages(), ["a"])

    def test_with_repeats(self):
        store = fill(WordStore(), self.LOGS)
        self.assertEqual(
            list(store.search_with_repeats(["failed", "import", "failed"])),
            [self.LOGS[0], self.LOGS[2], self.LOGS[1], self.LOGS[2]])
        self.assertEqual(list(store.search_with_repeats([])), [])
        with self.assertRaises(ValueError):
            store.search_with_repeats([""])  # raised before iterating


class SubstringSearch(unittest.TestCase):
    LOGS = ["payroll sync", "roll call", "Rollback", "done"]

    def test_matches_inside_words_and_across_spaces(self):
        store = fill(SubstringStore(), self.LOGS)
        self.assertEqual(store.search(["roll"]), self.LOGS[:2])
        self.assertEqual(store.search(["l s", "one"]),
                         ["payroll sync", "done"])

    def test_case_insensitive_returns_original_text(self):
        store = fill(SubstringStore(case_sensitive=False), self.LOGS)
        self.assertEqual(store.search(["ROLL"]), self.LOGS[:3])

    def test_edges(self):
        store = fill(SubstringStore(), self.LOGS)
        self.assertEqual(store.search([]), [])
        with self.assertRaises(ValueError):
            store.search([""])
        with self.assertRaises(TypeError):
            store.search("roll")


class Extension(unittest.TestCase):
    def test_new_handler_needs_no_logger_change(self):
        class DatabaseHandler(LogHandler):
            """Opens a new connection for every call."""

            def __init__(self, connect):
                self.connect = connect

            def handle(self, message):
                connection = self.connect()
                try:
                    with connection:
                        connection.execute("INSERT INTO logs VALUES (?)",
                                           (message,))
                finally:
                    connection.close()
                return message, False

        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "logs.db")
            opened = []

            def connect():
                opened.append(1)
                return sqlite3.connect(path)

            setup = sqlite3.connect(path)
            setup.execute("CREATE TABLE logs (body TEXT)")
            setup.commit()
            out = []
            logger = IndependentLogger(
                [DatabaseHandler(connect), CapitalizeHandler()], out.append)
            logger.log("a")
            logger.log("b")
            rows = setup.execute(
                "SELECT body FROM logs ORDER BY rowid").fetchall()
            setup.close()
        self.assertEqual(rows, [("a",), ("b",)])
        self.assertEqual(len(opened), 2)
        self.assertEqual(out, ["A", "B"])

    def test_build_handlers(self):
        handlers = build_handlers([("remove", {"target": "x"}),
                                   ("truncate", {"max_chars": 2}),
                                   ("capitalize", {})])
        self.assertEqual(Logger(handlers, lambda t: None).log("xabc"), "AB")
        self.assertEqual(build_handlers([]), [])

    def test_build_handlers_errors_and_extra_types(self):
        with self.assertRaises(ValueError):
            build_handlers([("missing", {})])
        with self.assertRaises(ValueError):
            build_handlers([("truncate", {"max_chars": -1})])

        class Reverse(LogHandler):
            def handle(self, message):
                return message[::-1], True

        specs = [("reverse", {}), ("capitalize", {})]
        extra = {"reverse": Reverse, "capitalize": Reverse}
        handlers = build_handlers(specs, extra)
        self.assertEqual(Logger(handlers, lambda t: None).log("abc"), "abc")
        with self.assertRaises(ValueError):
            build_handlers([("reverse", {})])  # extra types do not leak


class Randomized(unittest.TestCase):
    def test_word_search_against_brute_force(self):
        rng = random.Random(5)
        words = ["a", "b", "c", "A", "ab", "ba"]
        for _ in range(300):
            store, kept = WordStore(), []
            for _ in range(rng.randint(0, 15)):
                message = " ".join(rng.choices(words, k=rng.randint(0, 4)))
                store.append(message)
                kept.append(message)
                query = rng.choices(words + ["z"], k=rng.randint(0, 4))
                self.assertEqual(store.search(query),
                                 brute_word_search(kept, query))
                self.assertEqual(list(store.search_with_repeats(query)),
                                 brute_repeats(kept, query))

    def test_substring_search_against_brute_force(self):
        rng = random.Random(6)
        for _ in range(300):
            kept = ["".join(rng.choices("abA ", k=rng.randint(0, 8)))
                    for _ in range(rng.randint(0, 12))]
            query = ["".join(rng.choices("abA ", k=rng.randint(1, 3)))
                     for _ in range(rng.randint(0, 3))]
            exact = [m for m in kept if any(m.find(q) >= 0 for q in query)]
            loose = [m for m in kept
                     if any(m.lower().find(q.lower()) >= 0 for q in query)]
            self.assertEqual(fill(SubstringStore(), kept).search(query), exact)
            self.assertEqual(
                fill(SubstringStore(case_sensitive=False), kept).search(query),
                loose)

    def test_both_contracts_against_plain_functions(self):
        rng = random.Random(7)
        for _ in range(500):
            handlers, steps = [], []
            for _ in range(rng.randint(0, 5)):
                kind = rng.randrange(4)
                if kind == 0:
                    target = rng.choice(["a", "ab", " "])
                    handlers.append(RemoveStringHandler(target))
                    steps.append(lambda s, t=target: ("".join(s.split(t)), 1))
                elif kind == 1:
                    size = rng.randint(0, 6)
                    handlers.append(TruncateHandler(size))
                    steps.append(lambda s, n=size: (
                        "".join(c for i, c in enumerate(s) if i < n), 1))
                elif kind == 2:
                    handlers.append(CapitalizeHandler())
                    steps.append(lambda s: ("".join(c.upper() for c in s), 1))
                else:
                    handlers.append(StoreHandler())
                    steps.append(lambda s: (s, 0))
            message = "".join(rng.choices("ab ", k=rng.randint(0, 9)))
            text, flags = message, []
            for step in steps:
                text, flag = step(text)
                flags.append(flag)
            chain_out, alone_out = [], []
            expected = text if all(flags) else None
            self.assertEqual(Logger(handlers, chain_out.append).log(message),
                             expected)
            self.assertEqual(chain_out, [text] if all(flags) else [])
            copies = [out for out, ok in (s(message) for s in steps) if ok]
            self.assertEqual(
                IndependentLogger(handlers, alone_out.append).log(message),
                copies)
            self.assertEqual(alone_out, copies)


if __name__ == "__main__":
    unittest.main()
