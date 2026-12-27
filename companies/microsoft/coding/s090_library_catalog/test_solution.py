import random
import unittest

from solution import (
    Copy,
    CopyState,
    LibraryCatalog,
    Loan,
    LoanPolicy,
    ReadyNotice,
    ReferencePolicy,
    ReturnReceipt,
    RuleViolation,
    StandardPolicy,
    Title,
)

MEMBERS = ("ana", "ben", "cy", "dee")


def small_library(copies=1, **options):
    """One title 'dune' with copies 10, 11, ... and four members."""
    library = LibraryCatalog(**options)
    library.add_title(Title("dune", "Dune", "Frank Herbert"))
    for member in MEMBERS:
        library.add_member(member)
    for offset in range(copies):
        library.add_copy(10 + offset, "dune", 0)
    return library


class QuestionExamples(unittest.TestCase):
    def test_example_1_checkout_hold_late_return_and_expiry(self):
        lib = small_library()
        self.assertEqual(
            lib.checkout("ana", "dune", 0), Loan(10, "dune", "ana", 0, 14)
        )
        self.assertEqual(lib.place_hold("ben", "dune", 1), 1)
        self.assertEqual(lib.place_hold("cy", "dune", 2), 2)
        self.assertEqual(lib.return_copy(10, 16), ReturnReceipt(50, "ben"))
        with self.assertRaises(RuleViolation):
            lib.checkout("cy", "dune", 17)
        self.assertEqual(
            lib.checkout("cy", "dune", 20), Loan(10, "dune", "cy", 20, 34)
        )
        self.assertIsNone(lib.hold_position("ben", "dune"))
        self.assertEqual(
            lib.drain_notices(),
            [ReadyNotice("ben", "dune", 10, 19), ReadyNotice("cy", "dune", 10, 23)],
        )
        self.assertEqual(lib.drain_notices(), [])

    def test_example_2_long_gap(self):
        lib = small_library()
        lib.checkout("ana", "dune", 0)
        lib.place_hold("ben", "dune", 1)
        lib.place_hold("cy", "dune", 1)
        self.assertEqual(lib.return_copy(10, 14), ReturnReceipt(0, "ben"))
        self.assertEqual(lib.overdue_loans(22), [])
        self.assertEqual(lib.available_count("dune"), 1)
        self.assertEqual(
            lib.drain_notices(),
            [ReadyNotice("ben", "dune", 10, 17), ReadyNotice("cy", "dune", 10, 21)],
        )

    def test_example_3_overdue_block(self):
        lib = small_library()
        lib.add_title(Title("emma", "Emma", "Jane Austen"))
        lib.add_copy(20, "emma", 0)
        lib.checkout("ana", "dune", 0)
        self.assertEqual(lib.overdue_loans(14), [])
        self.assertEqual(
            lib.overdue_loans(15), [Loan(10, "dune", "ana", 0, 14)]
        )
        with self.assertRaises(RuleViolation):
            lib.checkout("ana", "emma", 15)
        self.assertEqual(lib.return_copy(10, 15).fine_cents, 25)
        self.assertEqual(lib.overdue_loans(15), [])
        self.assertEqual(lib.checkout("ana", "emma", 15).due_day, 29)
        self.assertEqual(lib.balance_cents("ana"), 25)


class Checkout(unittest.TestCase):
    def test_lowest_copy_id_first_and_reused(self):
        lib = small_library(copies=3)
        self.assertEqual(lib.checkout("ana", "dune", 0).copy_id, 10)
        self.assertEqual(lib.checkout("ben", "dune", 0).copy_id, 11)
        lib.return_copy(10, 1)
        self.assertEqual(lib.checkout("cy", "dune", 1).copy_id, 10)
        self.assertEqual(lib.available_count("dune"), 1)

    def test_one_copy_of_a_title_per_member(self):
        lib = small_library(copies=2)
        lib.checkout("ana", "dune", 0)
        with self.assertRaises(RuleViolation):
            lib.checkout("ana", "dune", 0)
        with self.assertRaises(RuleViolation):
            lib.place_hold("ana", "dune", 0)
        self.assertEqual(lib.available_count("dune"), 1)

    def test_loan_limit_boundary(self):
        lib = LibraryCatalog(max_loans=2)
        lib.add_member("ana")
        for number, name in enumerate(("a", "b", "c"), start=1):
            lib.add_title(Title(name, name, "x"))
            lib.add_copy(number, name, 0)
        lib.checkout("ana", "a", 0)
        lib.checkout("ana", "b", 0)
        with self.assertRaises(RuleViolation):
            lib.checkout("ana", "c", 0)
        lib.return_copy(1, 0)
        self.assertEqual(lib.checkout("ana", "c", 0).copy_id, 3)

    def test_a_loan_on_its_due_day_does_not_block(self):
        lib = small_library()
        lib.add_title(Title("emma", "Emma", "Jane Austen"))
        lib.add_copy(20, "emma", 0)
        lib.checkout("ana", "dune", 0)
        self.assertEqual(lib.checkout("ana", "emma", 14).copy_id, 20)

    def test_refused_pickup_keeps_the_reservation(self):
        lib = small_library(max_loans=1)
        lib.add_title(Title("emma", "Emma", "Jane Austen"))
        lib.add_copy(20, "emma", 0)
        lib.checkout("ana", "emma", 0)
        self.assertEqual(lib.place_hold("ana", "dune", 0), 0)
        with self.assertRaises(RuleViolation):
            lib.checkout("ana", "dune", 1)
        self.assertEqual(lib.hold_position("ana", "dune"), 0)
        lib.return_copy(20, 1)
        self.assertEqual(lib.checkout("ana", "dune", 1).copy_id, 10)

    def test_return_needs_a_loan(self):
        lib = small_library()
        with self.assertRaises(RuleViolation):
            lib.return_copy(10, 0)
        lib.checkout("ana", "dune", 0)
        lib.return_copy(10, 0)
        with self.assertRaises(RuleViolation):
            lib.return_copy(10, 0)


class Holds(unittest.TestCase):
    def test_hold_on_available_copy_reserves_it(self):
        lib = small_library()
        self.assertEqual(lib.place_hold("ana", "dune", 0), 0)
        self.assertEqual(lib.copy_state(10), CopyState.RESERVED)
        with self.assertRaises(RuleViolation):
            lib.checkout("ben", "dune", 0)
        self.assertEqual(lib.checkout("ana", "dune", 3).copy_id, 10)

    def test_last_pickup_day_is_inclusive(self):
        lib = small_library()
        lib.place_hold("ana", "dune", 0)
        lib.overdue_loans(3)
        self.assertEqual(lib.hold_position("ana", "dune"), 0)
        lib.overdue_loans(4)
        self.assertIsNone(lib.hold_position("ana", "dune"))
        self.assertEqual(lib.copy_state(10), CopyState.AVAILABLE)

    def test_zero_pickup_days_means_the_same_day_only(self):
        lib = small_library(pickup_days=0)
        lib.place_hold("ana", "dune", 5)
        self.assertEqual(lib.checkout("ana", "dune", 5).copy_id, 10)
        lib.return_copy(10, 5)
        lib.place_hold("ben", "dune", 5)
        with self.assertRaises(RuleViolation):
            lib.cancel_hold("ben", "dune", 6)

    def test_duplicate_hold_is_refused(self):
        lib = small_library()
        lib.place_hold("ana", "dune", 0)
        with self.assertRaises(RuleViolation):
            lib.place_hold("ana", "dune", 0)
        lib.place_hold("ben", "dune", 0)
        with self.assertRaises(RuleViolation):
            lib.place_hold("ben", "dune", 0)

    def test_cancel_waiting_and_cancel_reserved(self):
        lib = small_library()
        lib.checkout("ana", "dune", 0)
        for member in ("ben", "cy", "dee"):
            lib.place_hold(member, "dune", 0)
        lib.cancel_hold("cy", "dune", 0)
        self.assertEqual(lib.hold_position("dee", "dune"), 2)
        lib.return_copy(10, 1)
        lib.cancel_hold("ben", "dune", 2)
        self.assertEqual(lib.hold_position("dee", "dune"), 0)
        lib.cancel_hold("dee", "dune", 2)
        self.assertEqual(lib.available_count("dune"), 1)
        with self.assertRaises(RuleViolation):
            lib.cancel_hold("dee", "dune", 2)

    def test_cancelled_window_does_not_end_a_newer_one(self):
        lib = small_library()
        lib.place_hold("ana", "dune", 0)
        lib.cancel_hold("ana", "dune", 1)
        self.assertEqual(lib.place_hold("ana", "dune", 2), 0)
        lib.overdue_loans(4)
        self.assertEqual(lib.hold_position("ana", "dune"), 0)

    def test_new_copy_serves_the_line(self):
        lib = small_library(copies=0)
        self.assertEqual(lib.place_hold("ana", "dune", 0), 1)
        lib.add_copy(7, "dune", 2)
        self.assertEqual(lib.hold_position("ana", "dune"), 0)
        self.assertEqual(lib.available_count("dune"), 0)


class OverdueAndFines(unittest.TestCase):
    def test_fine_cap(self):
        lib = small_library()
        lib.checkout("ana", "dune", 0)
        self.assertEqual(lib.return_copy(10, 14 + 41).fine_cents, 1000)

    def test_overdue_order(self):
        lib = small_library(copies=3)
        lib.checkout("ana", "dune", 1)
        lib.checkout("ben", "dune", 1)
        lib.return_copy(10, 2)
        lib.checkout("cy", "dune", 2)
        self.assertEqual(
            [loan.copy_id for loan in lib.overdue_loans(100)], [11, 10]
        )

    def test_payment(self):
        lib = small_library()
        lib.checkout("ana", "dune", 0)
        lib.return_copy(10, 18)
        self.assertEqual(lib.pay_fine("ana", 60), 40)
        with self.assertRaises(ValueError):
            lib.pay_fine("ana", 41)
        self.assertEqual(lib.pay_fine("ana", 40), 0)
        for bad in (0, -1, True):
            with self.assertRaises(ValueError):
                lib.pay_fine("ana", bad)


class RenewalVariant(unittest.TestCase):
    def test_renewal_restarts_from_today_until_the_limit(self):
        lib = small_library()
        lib.checkout("ana", "dune", 0)
        self.assertEqual(lib.renew(10, 14), Loan(10, "dune", "ana", 0, 28, 1))
        self.assertEqual(lib.overdue_loans(20), [])
        self.assertEqual(lib.renew(10, 20).due_day, 34)
        with self.assertRaises(RuleViolation):
            lib.renew(10, 21)
        self.assertEqual(lib.overdue_loans(34), [])
        self.assertEqual(len(lib.overdue_loans(35)), 1)

    def test_renewal_refusals(self):
        lib = small_library()
        with self.assertRaises(RuleViolation):
            lib.renew(10, 0)
        lib.checkout("ana", "dune", 0)
        lib.place_hold("ben", "dune", 1)
        with self.assertRaises(RuleViolation):
            lib.renew(10, 1)
        lib.cancel_hold("ben", "dune", 1)
        with self.assertRaises(RuleViolation):
            lib.renew(10, 15)


class ItemKindVariant(unittest.TestCase):
    def test_each_kind_has_its_own_rules(self):
        lib = LibraryCatalog(
            {
                "dvd": StandardPolicy(7, 100, 300, 0),
                "reference": ReferencePolicy(),
            }
        )
        lib.add_member("ana")
        lib.add_title(Title("film", "Film", "x", "dvd"))
        lib.add_title(Title("atlas", "Atlas", "y", "reference"))
        lib.add_copy(1, "film", 0)
        lib.add_copy(2, "atlas", 0)
        self.assertEqual(lib.checkout("ana", "film", 0).due_day, 7)
        with self.assertRaises(RuleViolation):
            lib.renew(1, 1)
        with self.assertRaises(RuleViolation):
            lib.checkout("ana", "atlas", 1)
        with self.assertRaises(RuleViolation):
            lib.place_hold("ana", "atlas", 1)
        self.assertEqual(lib.available_count("atlas"), 1)
        self.assertEqual(lib.return_copy(1, 9).fine_cents, 200)

    def test_a_new_policy_plugs_in(self):
        class GracePolicy(LoanPolicy):
            def due_day(self, start_day):
                return start_day + 10

            def fine_cents(self, days_late):
                return 0 if days_late <= 2 else 500

            def max_renewals(self):
                return 0

        for day, fine in ((12, 0), (13, 500)):
            lib = small_library(policies={"book": GracePolicy()})
            lib.checkout("ana", "dune", 0)
            self.assertEqual(lib.return_copy(10, day).fine_cents, fine)

    def test_the_interface_cannot_be_built(self):
        with self.assertRaises(TypeError):
            LoanPolicy()


class StateMoves(unittest.TestCase):
    def test_transition_table(self):
        copy = Copy(1, "dune")
        self.assertEqual(copy.state, CopyState.AVAILABLE)
        with self.assertRaises(RuleViolation):
            copy.transition(CopyState.AVAILABLE)
        copy.transition(CopyState.ON_LOAN)
        with self.assertRaises(RuleViolation):
            copy.transition(CopyState.ON_LOAN)
        copy.transition(CopyState.RESERVED)
        copy.transition(CopyState.RESERVED)
        copy.transition(CopyState.ON_LOAN)
        copy.transition(CopyState.AVAILABLE)
        self.assertEqual(copy.state, CopyState.AVAILABLE)


class SearchAndValidation(unittest.TestCase):
    def test_search(self):
        lib = small_library()
        lib.add_title(Title("emma", "Emma", "Jane Austen"))
        self.assertEqual(lib.search(" DUN "), ["dune"])
        self.assertEqual(lib.search("austen"), ["emma"])
        self.assertEqual(lib.search("e"), ["dune", "emma"])
        self.assertEqual(lib.search("zzz"), [])
        with self.assertRaises(ValueError):
            lib.search("  ")

    def test_bad_input(self):
        lib = small_library()
        calls = [
            lambda: lib.add_member("ana"),
            lambda: lib.add_member(""),
            lambda: lib.add_title(Title("dune", "Dune", "x")),
            lambda: lib.add_title(Title("t", "", "x")),
            lambda: lib.add_title(Title("t", "T", "x", "map")),
            lambda: lib.add_copy(10, "dune", 0),
            lambda: lib.add_copy(0, "dune", 0),
            lambda: lib.add_copy(-1, "dune", 0),
            lambda: lib.add_copy(True, "dune", 0),
            lambda: lib.add_copy(50, "nope", 0),
            lambda: lib.checkout("zed", "dune", 0),
            lambda: lib.checkout("ana", "nope", 0),
            lambda: lib.checkout("ana", "dune", -1),
            lambda: lib.checkout("ana", "dune", 1.5),
            lambda: lib.return_copy(99, 0),
            lambda: lib.return_copy(-1, 0),
            lambda: lib.renew(99, 0),
            lambda: lib.copy_state(99),
            lambda: lib.balance_cents("zed"),
            lambda: lib.hold_position("zed", "dune"),
            lambda: lib.available_count("nope"),
            lambda: LibraryCatalog(pickup_days=-1),
            lambda: LibraryCatalog(max_loans=0),
            lambda: StandardPolicy(loan_days=0),
            lambda: StandardPolicy(cents_per_day=-1),
        ]
        for number, call in enumerate(calls):
            with self.subTest(call=number), self.assertRaises(ValueError):
                call()
        self.assertEqual(lib.available_count("dune"), 1)

    def test_day_cannot_go_backwards(self):
        lib = small_library()
        lib.checkout("ana", "dune", 5)
        with self.assertRaises(ValueError):
            lib.return_copy(10, 4)
        self.assertEqual(lib.return_copy(10, 5).fine_cents, 0)


class NaiveLibrary:
    """Slow model: it walks one day at a time over plain lists."""

    LOAN_DAYS, RATE, CAP, RENEWALS = 4, 10, 35, 1

    def __init__(self, copies, members, pickup_days, max_loans):
        # copy: [id, title, state, member, start, due or last pickup, renewals]
        self.copies = [[c, t, "free", None, 0, 0, 0] for c, t in sorted(copies)]
        self.line = []  # (member, title) in arrival order
        self.fines = {m: 0 for m in members}
        self.pickup_days, self.max_loans = pickup_days, max_loans
        self.day = 0
        self.notices = []

    def pass_on(self, copy, day):
        for entry in self.line:
            if entry[1] == copy[1]:
                self.line.remove(entry)
                copy[2:6] = ["held", entry[0], day, day + self.pickup_days]
                self.notices.append((entry[0], copy[1], copy[0], copy[5]))
                return entry[0]
        copy[2:6] = ["free", None, 0, 0]
        return None

    def go_to(self, today):
        while self.day < today:
            self.day += 1
            for copy in self.copies:
                if copy[2] == "held" and copy[5] < self.day:
                    self.pass_on(copy, self.day)

    def find(self, title, state, member=None):
        return [
            c
            for c in self.copies
            if c[1] == title and c[2] == state and member in (None, c[3])
        ]

    def checkout(self, member, title, today):
        self.go_to(today)
        mine = [c for c in self.copies if c[2] == "loan" and c[3] == member]
        if (
            len(mine) >= self.max_loans
            or any(c[1] == title or c[5] < today for c in mine)
        ):
            return "refused"
        choice = self.find(title, "held", member) or self.find(title, "free")
        if not choice:
            return "refused"
        choice[0][2:] = ["loan", member, today, today + self.LOAN_DAYS, 0]
        return choice[0][0], today + self.LOAN_DAYS

    def give_back(self, copy_id, today):
        self.go_to(today)
        copy = next(c for c in self.copies if c[0] == copy_id)
        if copy[2] != "loan":
            return "refused"
        fine = min(self.CAP, self.RATE * max(0, today - copy[5]))
        self.fines[copy[3]] += fine
        return fine, self.pass_on(copy, today)

    def renew(self, copy_id, today):
        self.go_to(today)
        copy = next(c for c in self.copies if c[0] == copy_id)
        if (
            copy[2] != "loan"
            or copy[5] < today
            or copy[6] >= self.RENEWALS
            or any(t == copy[1] for _, t in self.line)
        ):
            return "refused"
        copy[5], copy[6] = today + self.LOAN_DAYS, copy[6] + 1
        return copy[5]

    def hold(self, member, title, today):
        self.go_to(today)
        if (
            (member, title) in self.line
            or self.find(title, "held", member)
            or self.find(title, "loan", member)
        ):
            return "refused"
        self.line.append((member, title))
        free = self.find(title, "free")
        if free:
            self.pass_on(free[0], today)
            return 0
        return sum(t == title for _, t in self.line)

    def cancel(self, member, title, today):
        self.go_to(today)
        held = self.find(title, "held", member)
        if (member, title) in self.line:
            self.line.remove((member, title))
        elif held:
            self.pass_on(held[0], today)
        else:
            return "refused"
        return None

    def overdue(self, today):
        self.go_to(today)
        late = [c for c in self.copies if c[2] == "loan" and c[5] < today]
        return sorted((c[5], c[0], c[3]) for c in late)


class RandomAgainstNaive(unittest.TestCase):
    @staticmethod
    def attempt(action, shape):
        try:
            return shape(action())
        except RuleViolation:
            return "refused"

    def test_random_histories(self):
        rng = random.Random(90)
        seen = set()
        for _ in range(400):
            titles = ["t1", "t2", "t3"][: rng.randint(1, 3)]
            copies = [
                (c, rng.choice(titles))
                for c in rng.sample(range(1, 50), rng.randint(1, 4))
            ]
            pickup, limit = rng.randint(0, 3), rng.randint(1, 3)
            naive = NaiveLibrary(copies, MEMBERS, pickup, limit)
            lib = LibraryCatalog(
                {"book": StandardPolicy(4, 10, 35, 1)}, pickup, limit
            )
            for title in titles:
                lib.add_title(Title(title, title, "x"))
            for member in MEMBERS:
                lib.add_member(member)
            for copy_id, title in copies:
                lib.add_copy(copy_id, title, 0)

            day = 0
            for _ in range(60):
                day += rng.choice((0, 0, 0, 1, 1, 2, 9))
                member, title = rng.choice(MEMBERS), rng.choice(titles)
                copy_id = rng.choice(copies)[0]
                kind = rng.choice(
                    ("out", "out", "back", "hold", "hold", "cancel", "renew", "late")
                )
                if kind == "out":
                    want = naive.checkout(member, title, day)
                    got = self.attempt(
                        lambda: lib.checkout(member, title, day),
                        lambda loan: (loan.copy_id, loan.due_day),
                    )
                elif kind == "back":
                    want = naive.give_back(copy_id, day)
                    got = self.attempt(
                        lambda: lib.return_copy(copy_id, day),
                        lambda r: (r.fine_cents, r.held_for),
                    )
                elif kind == "hold":
                    want = naive.hold(member, title, day)
                    got = self.attempt(
                        lambda: lib.place_hold(member, title, day), lambda p: p
                    )
                elif kind == "cancel":
                    want = naive.cancel(member, title, day)
                    got = self.attempt(
                        lambda: lib.cancel_hold(member, title, day), lambda p: p
                    )
                elif kind == "renew":
                    want = naive.renew(copy_id, day)
                    got = self.attempt(
                        lambda: lib.renew(copy_id, day), lambda loan: loan.due_day
                    )
                else:
                    want = naive.overdue(day)
                    got = [
                        (x.due_day, x.copy_id, x.member_id)
                        for x in lib.overdue_loans(day)
                    ]
                self.assertEqual(got, want, (kind, member, title, copy_id, day))
                seen.add((kind, want == "refused"))

                names = {
                    "free": CopyState.AVAILABLE,
                    "loan": CopyState.ON_LOAN,
                    "held": CopyState.RESERVED,
                }
                for copy in naive.copies:
                    self.assertEqual(lib.copy_state(copy[0]), names[copy[2]])
                for t in titles:
                    waiting = [m for m, x in naive.line if x == t]
                    free = lib.available_count(t)
                    self.assertEqual(free, len(naive.find(t, "free")))
                    self.assertFalse(free and waiting)
                    for m in MEMBERS:
                        place = None
                        if m in waiting:
                            place = waiting.index(m) + 1
                        elif naive.find(t, "held", m):
                            place = 0
                        self.assertEqual(lib.hold_position(m, t), place)
            for m in MEMBERS:
                self.assertEqual(lib.balance_cents(m), naive.fines[m])
            self.assertEqual(
                [
                    (n.member_id, n.title_id, n.copy_id, n.last_pickup_day)
                    for n in lib.drain_notices()
                ],
                naive.notices,
            )
        # Every operation must have been both accepted and refused.
        for kind in ("out", "back", "hold", "cancel", "renew"):
            self.assertIn((kind, True), seen)
            self.assertIn((kind, False), seen)



class AdversarialTests(unittest.TestCase):
    def test_values_of_the_wrong_type(self):
        lib = small_library()
        calls = [
            lambda: lib.checkout(["ana"], "dune", 0),
            lambda: lib.checkout("ana", ["dune"], 0),
            lambda: lib.balance_cents({}),
            lambda: lib.available_count(None),
            lambda: lib.add_title("dune"),
            lambda: lib.add_title(Title("t", "T", "x", ["book"])),
            lambda: LibraryCatalog({"book": None}),
            lambda: LibraryCatalog({"book": StandardPolicy}),
        ]
        for number, call in enumerate(calls):
            with self.subTest(call=number), self.assertRaises(ValueError):
                call()

    def test_refused_call_still_applies_passed_deadlines(self):
        lib = small_library()
        lib.place_hold("ana", "dune", 0)
        with self.assertRaises(RuleViolation):
            lib.return_copy(10, 4)  # nobody has it on loan
        self.assertEqual(lib.available_count("dune"), 1)
        self.assertIsNone(lib.hold_position("ana", "dune"))

    def test_old_due_day_does_not_mark_a_later_loan_as_overdue(self):
        lib = small_library()
        lib.checkout("ana", "dune", 0)
        lib.return_copy(10, 3)
        lib.checkout("ben", "dune", 3)  # due on day 17
        self.assertEqual(lib.overdue_loans(17), [])
        self.assertEqual([x.member_id for x in lib.overdue_loans(18)], ["ben"])

    def test_two_windows_end_on_one_day_in_copy_order(self):
        lib = small_library(copies=2)
        lib.place_hold("ana", "dune", 0)  # copy 10
        lib.place_hold("ben", "dune", 0)  # copy 11
        lib.place_hold("cy", "dune", 1)
        lib.place_hold("dee", "dune", 1)
        lib.overdue_loans(4)
        self.assertEqual(
            lib.drain_notices()[2:],
            [ReadyNotice("cy", "dune", 10, 7), ReadyNotice("dee", "dune", 11, 7)],
        )


if __name__ == "__main__":
    unittest.main()
