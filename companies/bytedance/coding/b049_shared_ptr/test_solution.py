"""Tests for b049, the Python model of a C++ shared pointer. They import only from solution."""
import random
import threading
import unittest

from solution import ExtSharedPtr, SharedPtr, WeakPtr


class Target:
    """A heap object. It counts its deletes and fails on a second one, as a debug heap would."""

    def __init__(self, value=0):
        self.value = value
        self.deletes = 0

    def delete(self):
        self.deletes += 1
        if self.deletes > 1:
            raise AssertionError(f"double delete of {self.value}")


class Node(Target):
    """A list node that owns the next node, so deleting it destroys its own handle."""

    def __init__(self, value, next_handle):
        super().__init__(value)
        self.next = next_handle

    def delete(self):
        super().delete()
        self.next.destroy()


class SourceExamples(unittest.TestCase):
    def test_construct_from_raw(self):
        raw = Target(42)
        p = SharedPtr(raw)
        self.assertIs(p.get(), raw)
        self.assertEqual(p.use_count(), 1)
        self.assertEqual(p.deref().value, 42)

    def test_copy_then_reset_both(self):
        raw = Target(10)
        a = SharedPtr(raw)
        b = a.copy()
        self.assertEqual(a.use_count(), 2)
        self.assertEqual(b.deref().value, 10)
        b.reset()
        self.assertEqual((a.use_count(), raw.deletes), (1, 0))
        a.reset()
        self.assertEqual((a.use_count(), raw.deletes), (0, 1))
        a.destroy()
        b.destroy()
        self.assertEqual(raw.deletes, 1)


class BaseRules:
    """These rules hold for the base class and for the extended class."""

    cls = None

    def check_empty(self, p):
        self.assertIsNone(p.get())
        self.assertEqual(p.use_count(), 0)
        self.assertFalse(p)
        with self.assertRaises(ValueError):
            p.deref()

    def test_empty_and_null(self):
        for p in (self.cls(), self.cls(None)):
            self.check_empty(p)
            self.check_empty(p.copy())
            self.check_empty(p.move())
            p.reset()
            p.reset(None)
            p.destroy()
            self.check_empty(p)

    def test_falsy_target_is_still_a_target(self):
        class Falsy(Target):
            def __bool__(self):
                return False

        raw = Falsy()
        p = self.cls(raw)
        self.assertTrue(p)
        self.assertEqual(p.use_count(), 1)
        self.assertIs(p.deref(), raw)
        p.destroy()
        self.assertEqual(raw.deletes, 1)

    def test_move_construct(self):
        raw = Target()
        a = self.cls(raw)
        b = a.move()
        self.check_empty(a)
        self.assertIs(b.get(), raw)
        self.assertEqual(b.use_count(), 1)
        a.destroy()
        self.assertEqual(raw.deletes, 0)
        b.destroy()
        self.assertEqual(raw.deletes, 1)

    def test_copy_assign_drops_the_old_target(self):
        old, new = Target("old"), Target("new")
        a, b = self.cls(old), self.cls(new)
        self.assertIs(a.copy_assign(b), a)
        self.assertEqual((old.deletes, new.deletes), (1, 0))
        self.assertIs(a.get(), new)
        self.assertEqual((a.use_count(), b.use_count()), (2, 2))

    def test_move_assign_drops_the_old_target(self):
        old, new = Target("old"), Target("new")
        a, b = self.cls(old), self.cls(new)
        self.assertIs(a.move_assign(b), a)
        self.assertEqual((old.deletes, new.deletes), (1, 0))
        self.assertIs(a.get(), new)
        self.assertEqual(a.use_count(), 1)
        self.check_empty(b)

    def test_assign_from_empty(self):
        for name in ("copy_assign", "move_assign"):
            raw = Target()
            a = self.cls(raw)
            getattr(a, name)(self.cls())
            self.check_empty(a)
            self.assertEqual(raw.deletes, 1)

    def test_self_assignment_changes_nothing(self):
        for name in ("copy_assign", "move_assign"):
            raw = Target()
            a = self.cls(raw)
            getattr(a, name)(a)
            self.assertIs(a.get(), raw)
            self.assertEqual((a.use_count(), raw.deletes), (1, 0))
            empty = self.cls()
            getattr(empty, name)(empty)
            self.check_empty(empty)

    def test_assign_between_two_owners_of_one_target(self):
        raw = Target()
        a = self.cls(raw)
        b = a.copy()
        a.copy_assign(b)
        self.assertEqual((a.use_count(), raw.deletes), (2, 0))
        a.move_assign(b)
        self.assertEqual((a.use_count(), raw.deletes), (1, 0))
        self.check_empty(b)

    def test_self_assignment_with_two_owners_keeps_the_count(self):
        raw = Target()
        a = self.cls(raw)
        b = a.copy()
        a.copy_assign(a)
        a.move_assign(a)
        self.assertEqual((a.use_count(), b.use_count(), raw.deletes), (2, 2, 0))
        # b holds the same pointer, so this reset is the same caller error.
        with self.assertRaises(ValueError):
            a.reset(b.get())
        self.assertEqual((a.use_count(), raw.deletes), (2, 0))

    def test_moved_from_handle_can_be_used_again(self):
        first, second = Target(1), Target(2)
        a = self.cls(first)
        b = a.move()
        a.reset(second)
        self.assertEqual((a.use_count(), b.use_count()), (1, 1))
        a.destroy()
        a.destroy()
        self.assertEqual((first.deletes, second.deletes), (0, 1))

    def test_reset_to_a_new_target(self):
        first, second = Target(1), Target(2)
        a = self.cls(first)
        b = a.copy()
        a.reset(second)
        self.assertEqual((first.deletes, second.deletes), (0, 0))
        self.assertEqual((a.use_count(), b.use_count()), (1, 1))
        self.assertIs(a.get(), second)
        self.assertIs(b.get(), first)

    def test_reset_with_the_held_pointer_is_rejected(self):
        raw = Target()
        a = self.cls(raw)
        with self.assertRaises(ValueError):
            a.reset(a.get())
        self.assertIs(a.get(), raw)
        self.assertEqual((a.use_count(), raw.deletes), (1, 0))

    def test_two_owners_built_from_one_raw_pointer_delete_twice(self):
        # A documented limit: the class cannot see this misuse.
        raw = Target()
        a, b = self.cls(raw), self.cls(raw)
        self.assertEqual((a.use_count(), b.use_count()), (1, 1))
        a.destroy()
        with self.assertRaises(AssertionError):
            b.destroy()

    def make_list(self, values):
        nodes, head = [], self.cls()
        for value in reversed(values):
            nodes.append(Node(value, head))
            head = self.cls(nodes[-1])
        return head, nodes[::-1]

    def test_assign_from_a_handle_inside_the_old_target(self):
        for name in ("copy_assign", "move_assign"):
            head, nodes = self.make_list([1, 2, 3])
            getattr(head, name)(head.deref().next)
            self.assertEqual([n.deletes for n in nodes], [1, 0, 0])
            self.assertIs(head.get(), nodes[1])
            self.assertEqual(head.use_count(), 1)
            head.destroy()
            self.assertEqual([n.deletes for n in nodes], [1, 1, 1])

    def test_delete_that_reaches_its_own_handle(self):
        cls = self.cls

        class Parent(Target):
            handle = None

            def delete(self):
                super().delete()
                seen.append((self.handle.get(), self.handle.use_count()))
                self.handle.reset()

        for action in ("reset", "destroy"):
            seen = []
            raw = Parent()
            raw.handle = cls(raw)
            getattr(raw.handle, action)()
            self.assertEqual(raw.deletes, 1)
            self.assertEqual(seen, [(None, 0)])

    def test_random_against_owner_scan(self):
        rng = random.Random(49)
        for _ in range(150):
            targets = []
            handles = [self.cls() for _ in range(5)]
            model = [None] * 5  # model[i] is the index of the target that handle i owns

            def new_target():
                targets.append(Target(len(targets)))
                return len(targets) - 1

            for _ in range(60):
                i, j = rng.randrange(5), rng.randrange(5)
                op = rng.randrange(7)
                if op == 0:
                    handles[i].copy_assign(handles[j])
                    model[i] = model[j]
                elif op == 1:
                    handles[i].move_assign(handles[j])
                    if i != j:
                        model[i], model[j] = model[j], None
                elif op == 2:
                    handles[i].reset()
                    model[i] = None
                elif op == 3:
                    k = new_target()
                    handles[i].reset(targets[k])
                    model[i] = k
                elif op == 4:
                    handles[i].destroy()
                    k = new_target()
                    handles[i], model[i] = self.cls(targets[k]), k
                elif i != j:
                    handles[i].destroy()
                    if op == 5:
                        handles[i], model[i] = handles[j].copy(), model[j]
                    else:
                        handles[i], model[i] = handles[j].move(), model[j]
                        model[j] = None
                # Brute force: scan every handle to count the owners of each target.
                for h, k in zip(handles, model):
                    self.assertIs(h.get(), None if k is None else targets[k])
                    self.assertEqual(h.use_count(), 0 if k is None else model.count(k))
                for k, target in enumerate(targets):
                    self.assertEqual(target.deletes, 0 if k in model else 1)
            for h in handles:
                h.destroy()
            self.assertTrue(all(t.deletes == 1 for t in targets))


class BaseTests(BaseRules, unittest.TestCase):
    cls = SharedPtr


class ExtTests(BaseRules, unittest.TestCase):
    cls = ExtSharedPtr


class DeleterTests(unittest.TestCase):
    def test_deleter_replaces_delete_and_runs_once(self):
        raw, calls = Target(), []
        a = ExtSharedPtr(raw, calls.append)
        b = a.copy()
        c = b.move()
        a.destroy()
        self.assertEqual(calls, [])
        c.destroy()
        self.assertEqual(calls, [raw])
        self.assertEqual(raw.deletes, 0)

    def test_deleter_is_not_called_for_null(self):
        calls = []
        ExtSharedPtr(None, calls.append).destroy()
        self.assertEqual(calls, [])

    def test_reset_swaps_the_deleter(self):
        first, second, third = Target(1), Target(2), Target(3)
        old, new = [], []
        a = ExtSharedPtr(first, old.append)
        a.reset(second, new.append)
        self.assertEqual((old, new), ([first], []))
        a.reset(third)
        self.assertEqual((old, new), ([first], [second]))
        a.reset()
        self.assertEqual((old, new, third.deletes), ([first], [second], 1))


class WeakTests(unittest.TestCase):
    def test_lock_while_alive_and_after(self):
        raw = Target()
        a = ExtSharedPtr(raw)
        w = WeakPtr(a)
        self.assertEqual((a.use_count(), w.use_count(), w.expired()), (1, 1, False))
        b = w.lock()
        self.assertIs(b.get(), raw)
        self.assertEqual(a.use_count(), 2)
        a.destroy()
        self.assertFalse(w.expired())
        b.destroy()
        self.assertEqual(raw.deletes, 1)
        self.assertTrue(w.expired())
        late = w.lock()
        self.assertIsNone(late.get())
        self.assertEqual(late.use_count(), 0)
        self.assertEqual(w.use_count(), 0)

    def test_empty_copy_and_reset(self):
        for w in (WeakPtr(), WeakPtr(ExtSharedPtr())):
            self.assertTrue(w.expired())
            self.assertFalse(w.lock())
        a = ExtSharedPtr(Target())
        w = WeakPtr(a)
        v = w.copy()
        w.reset()
        self.assertTrue(w.expired())
        self.assertIs(v.lock().get(), a.get())

    def test_lock_during_delete_is_empty(self):
        seen = []

        class Watcher(Target):
            weak = None

            def delete(self):
                super().delete()
                seen.append(self.weak.lock().get())

        raw = Watcher()
        a = ExtSharedPtr(raw)
        raw.weak = WeakPtr(a)
        a.destroy()
        self.assertEqual(seen, [None])
        self.assertEqual(raw.deletes, 1)

    def test_weak_back_link_breaks_a_cycle(self):
        class Pair(Target):
            def __init__(self, value):
                super().__init__(value)
                self.partner = ExtSharedPtr()
                self.back = WeakPtr()

            def delete(self):
                super().delete()
                self.partner.destroy()
                self.back.reset()

        for weak_back, expected in ((False, 0), (True, 1)):
            parent, child = Pair("parent"), Pair("child")
            p, c = ExtSharedPtr(parent), ExtSharedPtr(child)
            parent.partner.copy_assign(c)
            if weak_back:
                child.back = WeakPtr(p)
            else:
                child.partner.copy_assign(p)
            p.destroy()
            c.destroy()
            self.assertEqual((parent.deletes, child.deletes), (expected, expected))


class ThreadTests(unittest.TestCase):
    def test_many_threads_delete_once(self):
        raw, calls = Target(), []
        root = ExtSharedPtr(raw, calls.append)
        weak = WeakPtr(root)
        errors = []

        def work(mine):
            for _ in range(300):
                other = mine.copy()
                locked = weak.lock()
                if other.get() is not raw or locked.get() is not raw:
                    errors.append("lost the target")
                locked.destroy()
                other.destroy()
            mine.destroy()

        threads = [threading.Thread(target=work, args=(root.copy(),)) for _ in range(6)]
        for t in threads:
            t.start()
        root.destroy()
        for t in threads:
            t.join()
        self.assertEqual(errors, [])
        self.assertEqual(calls, [raw])
        self.assertTrue(weak.expired())


if __name__ == "__main__":
    unittest.main()
