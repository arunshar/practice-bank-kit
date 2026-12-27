"""Tests for l044. Every check on a move compares node objects and not only values."""
import json
import random
import unittest

from solution import (ListNode, move_from_json, move_nth_from_end_to_front,
                      move_nth_to_front)


def build(values):
    """Return the node objects of a new linked list, in list order."""
    nodes = [ListNode(value) for value in values]
    for left, right in zip(nodes, nodes[1:]):
        left.next = right
    return nodes


def walk(head, limit):
    """Return the nodes from head. Fail when there are more than limit nodes."""
    nodes = []
    while head is not None:
        nodes.append(head)
        if len(nodes) > limit:
            raise AssertionError("the list is too long or has a cycle")
        head = head.next
    return nodes


def brute_force(items, index):
    """Return a new Python list with the item at a 0-based index moved to the front."""
    return [items[index]] + [x for i, x in enumerate(items) if i != index]


class MoveChecks(unittest.TestCase):
    def assert_same_nodes(self, actual, expected):
        self.assertEqual([id(node) for node in actual], [id(node) for node in expected])

    def check_move(self, function, values, n, index):
        nodes = build(values)
        head = function(nodes[0], n)
        self.assert_same_nodes(walk(head, len(nodes)), brute_force(nodes, index))
        self.assertEqual([node.value for node in nodes], list(values))

    def check_rejected(self, function, values, n):
        nodes = build(values)
        with self.assertRaises(ValueError):
            function(nodes[0] if nodes else None, n)
        if nodes:
            self.assert_same_nodes(walk(nodes[0], len(nodes)), nodes)


class TestMoveNthToFront(MoveChecks):
    def test_source_example(self):
        head = move_nth_to_front(build([1, 2, 3, 4, 5])[0], 3)
        self.assertEqual([node.value for node in walk(head, 5)], [3, 1, 2, 4, 5])

    def test_position_one_changes_nothing(self):
        self.check_move(move_nth_to_front, [1, 2, 3], 1, 0)

    def test_single_node(self):
        self.check_move(move_nth_to_front, [9], 1, 0)

    def test_two_nodes(self):
        self.check_move(move_nth_to_front, [1, 2], 2, 1)

    def test_last_node(self):
        self.check_move(move_nth_to_front, [1, 2, 3, 4, 5], 5, 4)

    def test_equal_values_move_the_right_node(self):
        self.check_move(move_nth_to_front, [7, 7, 8], 2, 1)

    def test_every_position_of_short_lists(self):
        for length in range(1, 8):
            for n in range(1, length + 1):
                with self.subTest(length=length, n=n):
                    self.check_move(move_nth_to_front, range(length), n, n - 1)

    def test_invalid_positions_leave_the_list_unchanged(self):
        for length in (1, 2, 3, 5):
            for n in (0, -1, -length, length + 1, length + 2, length + 50):
                with self.subTest(length=length, n=n):
                    self.check_rejected(move_nth_to_front, range(length), n)

    def test_position_must_be_an_integer(self):
        for n in (True, False, 2.0, "2", None):
            with self.subTest(n=n):
                self.check_rejected(move_nth_to_front, [1, 2, 3], n)

    def test_empty_list(self):
        for n in (0, 1, 2):
            self.check_rejected(move_nth_to_front, [], n)

    def test_enormous_position_fails_fast(self):
        for function in (move_nth_to_front, move_nth_from_end_to_front):
            for length in (1, 2, 4):
                self.check_rejected(function, range(length), 10**30)

    def test_non_ascii_digit_string_is_rejected(self):
        for function in (move_nth_to_front, move_nth_from_end_to_front):
            self.check_rejected(function, [1, 2, 3], "\u0662")

    def test_moving_the_last_node_each_time_rotates_the_list(self):
        nodes = build([0, -1, 0, -1])
        head = nodes[0]
        for _ in range(3):
            head = move_nth_to_front(head, 4)
        self.assert_same_nodes(walk(head, 4), nodes[1:] + nodes[:1])
        head = move_nth_from_end_to_front(head, 1)
        self.assert_same_nodes(walk(head, 4), nodes)

    def test_long_list(self):
        self.check_move(move_nth_to_front, range(100_000), 100_000, 99_999)

    def test_random_sequences_of_moves(self):
        rng = random.Random(44)
        for _ in range(300):
            expected = build([rng.randint(-3, 3) for _ in range(rng.randint(1, 12))])
            head = expected[0]
            for _ in range(8):
                n = rng.randint(1, len(expected))
                head = move_nth_to_front(head, n)
                expected = brute_force(expected, n - 1)
                self.assert_same_nodes(walk(head, len(expected)), expected)


class TestMoveNthFromEnd(MoveChecks):
    def test_known_answer(self):
        head = move_nth_from_end_to_front(build([1, 2, 3, 4, 5])[0], 2)
        self.assertEqual([node.value for node in walk(head, 5)], [4, 1, 2, 3, 5])

    def test_every_position_of_short_lists(self):
        for length in range(1, 8):
            for n in range(1, length + 1):
                with self.subTest(length=length, n=n):
                    self.check_move(move_nth_from_end_to_front, range(length), n, length - n)

    def test_invalid_positions_leave_the_list_unchanged(self):
        for length in (1, 2, 5):
            for n in (0, -1, length + 1, length + 2, True, 1.0, None):
                with self.subTest(length=length, n=n):
                    self.check_rejected(move_nth_from_end_to_front, range(length), n)

    def test_empty_list(self):
        self.check_rejected(move_nth_from_end_to_front, [], 1)

    def test_long_list(self):
        self.check_move(move_nth_from_end_to_front, range(100_000), 1, 99_999)

    def test_random_lists(self):
        rng = random.Random(45)
        for _ in range(500):
            values = [rng.randint(-3, 3) for _ in range(rng.randint(1, 30))]
            n = rng.randint(1, len(values))
            self.check_move(move_nth_from_end_to_front, values, n, len(values) - n)


class TestMoveFromJson(unittest.TestCase):
    def test_question_examples(self):
        cases = [
            ('{"values": [1, 2, 3, 4, 5], "n": 3}', [3, 1, 2, 4, 5]),
            ('{"values": [1, 2, 3], "n": 1}', [1, 2, 3]),
            ('{"values": [1, 2, 3, 4, 5], "n": 5}', [5, 1, 2, 3, 4]),
            ('{"values": [7, 7, 8], "n": 2}', [7, 7, 8]),
        ]
        for text, expected in cases:
            with self.subTest(text=text):
                self.assertEqual(json.loads(move_from_json(text)), expected)

    def test_value_limits_and_extra_key(self):
        text = '{"n": 2, "note": "x", "values": [-1000000000, 1000000000]}'
        self.assertEqual(json.loads(move_from_json(text)), [1000000000, -1000000000])

    def test_bad_text(self):
        cases = ['', 'not json', '[]', '{}', '{"values": [1]}', '{"n": 1}',
                 '{"values": [], "n": 1}', '{"values": "12", "n": 1}',
                 '{"values": [1, "2"], "n": 1}', '{"values": [true], "n": 1}',
                 '{"values": [1.5], "n": 1}', '{"values": [1, 2], "n": 0}',
                 '{"values": [1, 2], "n": -1}', '{"values": [1, 2], "n": 3}',
                 '{"values": [1, 2], "n": true}', '{"values": [1, 2], "n": "1"}',
                 '{"values": [1, 2], "n": null}', '{"values": [1, 2], "n": 2.0}',
                 '{"values": [1, 2], "n": \u0662}', '{"values": [NaN], "n": 1}',
                 '{"values": [' + "9" * 5000 + '], "n": 1}', '[' * 200_000]
        for text in cases:
            with self.subTest(text=text[:40]):
                with self.assertRaises(ValueError):
                    move_from_json(text)


if __name__ == "__main__":
    unittest.main()
