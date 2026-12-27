import random
import threading
import unittest

from solution import (
    CodeExpired,
    CompartmentState,
    DoorResult,
    DuplicatePackage,
    InvalidCode,
    LockerSystem,
    LockerWorkflow,
    NoCompartmentAvailable,
    NotFound,
    NotOverdue,
    OperationInProgress,
    OperationNotActive,
    OperationStatus,
    Package,
    ReservationExpired,
    SharedLockerSystem,
    Size,
    VipLockerSystem,
    WaitlistLockerSystem,
)

S, M, L = Size.SMALL, Size.MEDIUM, Size.LARGE
FREE = CompartmentState.FREE
RESERVED = CompartmentState.RESERVED
OCCUPIED = CompartmentState.OCCUPIED
OVERDUE = CompartmentState.OVERDUE
SITE = [("S1", S), ("M1", M), ("L1", L)]


def pkg(name, size=S, recipient="ann", vip=False):
    return Package(name, size, recipient, vip)


def counting_codes():
    """Return a code source that yields 000001, 000002 and so on."""
    state = {"next": 0}

    def source():
        state["next"] += 1
        return f"{state['next']:06d}"

    return source


class ListedCodes:
    """Yield the given codes in order."""

    def __init__(self, codes):
        self.codes = list(codes)

    def __call__(self):
        return self.codes.pop(0)


class QuestionExamples(unittest.TestCase):
    def test_example_1_placement(self):
        site = LockerSystem(SITE, 100, counting_codes())
        first = site.deposit(pkg("A"), 0)
        self.assertEqual(
            (first.package_id, first.compartment_id, first.code, first.expires_at),
            ("A", "S1", "000001", 100),
        )
        self.assertEqual(site.deposit(pkg("B"), 1).compartment_id, "M1")
        self.assertEqual(site.deposit(pkg("C", M), 2).compartment_id, "L1")
        with self.assertRaises(NoCompartmentAvailable):
            site.deposit(pkg("D"), 3)

    def test_example_2_pickup_and_expiry(self):
        site = LockerSystem(SITE, 100, counting_codes())
        code_a = site.deposit(pkg("A"), 0).code
        code_b = site.deposit(pkg("B"), 1).code
        self.assertEqual(site.pick_up(code_b, 50), "B")
        self.assertEqual(site.state_of("M1"), FREE)
        with self.assertRaises(CodeExpired):
            site.pick_up(code_a, 100)
        self.assertEqual(site.mark_overdue(100), ["A"])
        self.assertEqual(site.state_of("S1"), OVERDUE)
        self.assertEqual(site.deposit(pkg("D"), 101).compartment_id, "M1")
        self.assertEqual(site.remove_overdue("A", 110), "S1")
        self.assertEqual(site.state_of("S1"), FREE)

    def test_example_3_lost_door_reply(self):
        replies = [DoorResult.UNKNOWN, DoorResult.OPENED]
        opened = []

        def door(compartment_id, operation_id):
            opened.append(compartment_id)
            return replies.pop(0)

        flow = LockerWorkflow([("S1", S)], 10, 100, door, counting_codes())
        reservation = flow.reserve(pkg("A"), "r1", 0)
        self.assertEqual((reservation.compartment_id, reservation.expires_at), ("S1", 10))
        op = flow.begin_deposit(reservation.reservation_id, "d1", 5)
        self.assertIs(op.status, OperationStatus.UNKNOWN)
        self.assertEqual(flow.begin_deposit(reservation.reservation_id, "d1", 6), op)
        self.assertEqual(opened, ["S1"])
        self.assertEqual(flow.expire_reservations(20), [])
        ticket = flow.confirm_deposit(op.operation_id, 21)
        self.assertEqual(ticket.expires_at, 121)
        self.assertEqual(flow.state_of("S1"), OCCUPIED)


class BaseEdges(unittest.TestCase):
    def test_last_valid_second(self):
        site = LockerSystem(SITE, 100)
        code = site.deposit(pkg("A"), 7).code
        self.assertEqual(site.mark_overdue(106), [])
        with self.assertRaises(NotOverdue):
            site.remove_overdue("A", 106)
        self.assertEqual(site.pick_up(code, 106), "A")

    def test_exact_expiry(self):
        site = LockerSystem(SITE, 100)
        code = site.deposit(pkg("A"), 7).code
        with self.assertRaises(CodeExpired):
            site.pick_up(code, 107)
        self.assertEqual(site.state_of("S1"), OCCUPIED)
        self.assertEqual(site.mark_overdue(107), ["A"])
        self.assertEqual(site.mark_overdue(108), [])
        with self.assertRaises(CodeExpired):
            site.pick_up(code, 108)

    def test_removal_without_report(self):
        site = LockerSystem(SITE, 5)
        code = site.deposit(pkg("A"), 0).code
        self.assertEqual(site.remove_overdue("A", 5), "S1")
        self.assertEqual(site.mark_overdue(5), [])
        with self.assertRaises(InvalidCode):
            site.pick_up(code, 5)
        with self.assertRaises(NotOverdue):
            site.remove_overdue("A", 5)

    def test_code_is_single_use(self):
        site = LockerSystem(SITE, 100)
        code = site.deposit(pkg("A"), 0).code
        site.pick_up(code, 1)
        with self.assertRaises(InvalidCode):
            site.pick_up(code, 1)
        self.assertEqual(site.deposit(pkg("A"), 2).compartment_id, "S1")

    def test_malformed_codes(self):
        site = LockerSystem(SITE, 100, ListedCodes(["000001"]))
        site.deposit(pkg("A"), 0)
        for bad in ["", "1", "0000001", "00000\uff11", 1, None, []]:
            with self.subTest(bad=bad), self.assertRaises(InvalidCode):
                site.pick_up(bad, 0)

    def test_default_code_format(self):
        site = LockerSystem([(f"S{i}", S) for i in range(200)], 100)
        codes = [site.deposit(pkg(f"p{i}"), 0).code for i in range(200)]
        self.assertEqual(len(set(codes)), 200)
        for code in codes:
            self.assertRegex(code, r"\A[0-9]{6}\Z")

    def test_colliding_code_is_drawn_again(self):
        site = LockerSystem(SITE, 5, ListedCodes(["000007", "000007", "000008"]))
        site.deposit(pkg("A"), 0)
        # The code of an overdue package is still taken.
        site.mark_overdue(5)
        self.assertEqual(site.deposit(pkg("B"), 6).code, "000008")

    def test_bad_code_source_claims_nothing(self):
        for bad in ["12345", "1234567", "12345a", "12345\u0663", 123456]:
            site = LockerSystem(SITE, 5, lambda bad=bad: bad)
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                site.deposit(pkg("A"), 0)
            self.assertEqual(site.free_counts(), {S: 1, M: 1, L: 1})
        stuck = LockerSystem(SITE, 5, lambda: "000001")
        stuck.deposit(pkg("A"), 0)
        with self.assertRaises(RuntimeError):
            stuck.deposit(pkg("B"), 0)
        self.assertEqual(stuck.free_counts(), {S: 0, M: 1, L: 1})

    def test_tie_goes_to_earliest_listed(self):
        site = LockerSystem([("z", S), ("b", S), ("a", S)], 100)
        codes = [site.deposit(pkg(n), 0).code for n in "ABC"]
        site.pick_up(codes[1], 1)
        site.pick_up(codes[0], 2)
        self.assertEqual(site.deposit(pkg("D"), 3).compartment_id, "z")
        self.assertEqual(site.deposit(pkg("E"), 3).compartment_id, "b")

    def test_never_uses_a_smaller_compartment(self):
        site = LockerSystem([("S1", S), ("M1", M)], 100)
        with self.assertRaises(NoCompartmentAvailable):
            site.deposit(pkg("A", L), 0)
        self.assertEqual(site.deposit(pkg("B", M), 0).compartment_id, "M1")
        with self.assertRaises(NoCompartmentAvailable):
            site.deposit(pkg("C", M), 0)
        self.assertEqual(site.free_counts(), {S: 1, M: 0, L: 0})

    def test_empty_site(self):
        site = LockerSystem([], 1)
        with self.assertRaises(NoCompartmentAvailable):
            site.deposit(pkg("A"), 0)
        self.assertEqual(site.mark_overdue(0), [])

    def test_duplicate_package(self):
        site = LockerSystem(SITE, 5)
        site.deposit(pkg("A"), 0)
        with self.assertRaises(DuplicatePackage):
            site.deposit(pkg("A", L), 0)
        site.mark_overdue(9)
        with self.assertRaises(DuplicatePackage):
            site.deposit(pkg("A"), 9)

    def test_validation(self):
        for compartments in ([("", S)], [("a", S), ("a", M)], [("a", 1)], [(3, S)]):
            with self.subTest(c=compartments), self.assertRaises(ValueError):
                LockerSystem(compartments, 5)
        for window in (0, -1, True, 1.5):
            with self.subTest(w=window), self.assertRaises(ValueError):
                LockerSystem(SITE, window)
        for args in (("", S, "r"), ("p", S, ""), ("p", 1, "r"), ("p", 0, "r")):
            with self.subTest(a=args), self.assertRaises(ValueError):
                Package(*args)
        site = LockerSystem(SITE, 5)
        for now in (-1, True, 1.0):
            with self.subTest(n=now), self.assertRaises(ValueError):
                site.deposit(pkg("A"), now)
        with self.assertRaises(ValueError):
            site.deposit("A", 0)
        with self.assertRaises(ValueError):
            site.state_of("nope")
        site.deposit(pkg("A"), 5)
        with self.assertRaises(ValueError):
            site.mark_overdue(4)

    def test_threads_never_share_a_compartment(self):
        site = LockerSystem([(f"c{i}", S) for i in range(50)], 100)
        barrier = threading.Barrier(8)
        placed, refused = [], []

        def courier(worker):
            barrier.wait()
            for i in range(10):
                try:
                    placed.append(site.deposit(pkg(f"{worker}-{i}"), 0).compartment_id)
                except NoCompartmentAvailable:
                    refused.append(1)

        threads = [threading.Thread(target=courier, args=(w,)) for w in range(8)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        self.assertEqual((len(placed), len(set(placed)), len(refused)), (50, 50, 30))


class SharedTests(unittest.TestCase):
    def test_same_recipient_shares_up_to_limit(self):
        site = SharedLockerSystem([("L1", L), ("L2", L)], 100, 2)
        tickets = [site.deposit(pkg(n), 0) for n in "ABC"]
        self.assertEqual([t.compartment_id for t in tickets], ["L1", "L1", "L2"])
        self.assertEqual(len({t.code for t in tickets}), 3)
        site.pick_up(tickets[0].code, 1)
        self.assertEqual(site.state_of("L1"), OCCUPIED)
        self.assertEqual(site.free_counts()[L], 0)
        site.pick_up(tickets[1].code, 1)
        self.assertEqual(site.state_of("L1"), FREE)
        # L2 is already shared by ann and has room, so it is joined before L1 is opened.
        self.assertEqual(site.deposit(pkg("D"), 2).compartment_id, "L2")

    def test_other_recipient_or_size_does_not_share(self):
        site = SharedLockerSystem([("L1", L)], 100, 5)
        site.deposit(pkg("A"), 0)
        for other in (pkg("B", S, "bob"), pkg("C", M), pkg("D", L)):
            with self.subTest(p=other), self.assertRaises(NoCompartmentAvailable):
                site.deposit(other, 0)

    def test_medium_package_in_large_is_not_shared(self):
        site = SharedLockerSystem([("L1", L)], 100, 5)
        site.deposit(pkg("A", M), 0)
        with self.assertRaises(NoCompartmentAvailable):
            site.deposit(pkg("B"), 0)

    def test_joining_comes_before_a_free_small(self):
        site = SharedLockerSystem([("S1", S), ("L1", L)], 100, 3)
        first = site.deposit(pkg("A"), 0)
        self.assertEqual(site.deposit(pkg("B"), 0).compartment_id, "L1")
        site.pick_up(first.code, 0)
        self.assertEqual(site.deposit(pkg("C"), 0).compartment_id, "L1")
        self.assertEqual(site.state_of("S1"), FREE)

    def test_overdue_state_with_mixed_content(self):
        site = SharedLockerSystem([("L1", L)], 10, 3)
        site.deposit(pkg("A"), 0)
        code_b = site.deposit(pkg("B"), 5).code
        self.assertEqual(site.mark_overdue(10), ["A"])
        self.assertEqual(site.state_of("L1"), OVERDUE)
        self.assertEqual(site.remove_overdue("A", 11), "L1")
        self.assertEqual(site.state_of("L1"), OCCUPIED)
        self.assertEqual(site.pick_up(code_b, 12), "B")
        self.assertEqual(site.state_of("L1"), FREE)

    def test_nothing_joins_an_expired_package(self):
        for report_first in (False, True):
            site = SharedLockerSystem([("L1", L), ("L2", L)], 10, 3)
            site.deposit(pkg("A"), 0)
            self.assertEqual(site.deposit(pkg("B"), 9).compartment_id, "L1")
            if report_first:
                site.mark_overdue(10)
            self.assertEqual(site.deposit(pkg("C"), 10).compartment_id, "L2")
            # Joining is possible again once staff took the expired package out.
            site.remove_overdue("A", 11)
            self.assertEqual(site.deposit(pkg("D"), 11).compartment_id, "L1")

    def test_bad_limit(self):
        for limit in (0, -1, True):
            with self.subTest(limit=limit), self.assertRaises(ValueError):
                SharedLockerSystem(SITE, 5, limit)


class VipTests(unittest.TestCase):
    def test_holdback(self):
        site = VipLockerSystem([("S1", S), ("S2", S), ("M1", M)], 100, {S: 1, M: 1})
        self.assertEqual(site.deposit(pkg("A"), 0).compartment_id, "S1")
        with self.assertRaises(NoCompartmentAvailable):
            site.deposit(pkg("B"), 0)
        self.assertEqual(site.deposit(pkg("V", vip=True), 0).compartment_id, "S2")
        self.assertEqual(site.deposit(pkg("W", vip=True), 0).compartment_id, "M1")

    def test_regular_skips_a_held_size(self):
        site = VipLockerSystem([("S1", S), ("M1", M)], 100, {S: 1})
        self.assertEqual(site.deposit(pkg("A"), 0).compartment_id, "M1")

    def test_bad_holdback(self):
        for holdback in ({S: -1}, {S: True}, {1: 1}, {S: 0.5}):
            with self.subTest(h=holdback), self.assertRaises(ValueError):
                VipLockerSystem(SITE, 5, holdback)


class WaitlistTests(unittest.TestCase):
    def test_oldest_that_fits_goes_first(self):
        site = WaitlistLockerSystem([("M1", M)], 10)
        code = site.deposit_or_wait(pkg("A"), 0).code
        for name, size in (("big", L), ("mid", M), ("small", S)):
            self.assertIsNone(site.deposit_or_wait(pkg(name, size), 1))
        self.assertEqual(site.waiting(), ["big", "mid", "small"])
        with self.assertRaises(DuplicatePackage):
            site.deposit_or_wait(pkg("mid", M), 1)
        self.assertEqual(site.pick_up(code, 4), "A")
        (ticket,) = site.take_assignments()
        self.assertEqual(
            (ticket.package_id, ticket.compartment_id, ticket.expires_at), ("mid", "M1", 14)
        )
        self.assertEqual(site.take_assignments(), [])
        self.assertEqual(site.waiting(), ["big", "small"])
        # A staff removal also frees the compartment for the queue.
        site.remove_overdue("mid", 14)
        self.assertEqual([t.package_id for t in site.take_assignments()], ["small"])

    def test_waiting_package_does_not_block_a_later_one_that_fits(self):
        site = WaitlistLockerSystem([("S1", S)], 10)
        self.assertIsNone(site.deposit_or_wait(pkg("big", L), 0))
        self.assertEqual(site.deposit_or_wait(pkg("A"), 0).compartment_id, "S1")


class WorkflowTests(unittest.TestCase):
    def setUp(self):
        self.replies = {}
        self.commands = []

    def door(self, compartment_id, operation_id):
        self.commands.append((compartment_id, operation_id))
        reply = self.replies.pop(len(self.commands), DoorResult.OPENED)
        if isinstance(reply, Exception):
            raise reply
        return reply

    def make(self, compartments=(("S1", S),)):
        return LockerWorkflow(list(compartments), 10, 100, self.door, counting_codes())

    def stored(self, flow, name="A", now=0):
        """Deliver one package and return its ticket."""
        res = flow.reserve(pkg(name), "res-" + name, now)
        op = flow.begin_deposit(res.reservation_id, "dep-" + name, now)
        return flow.confirm_deposit(op.operation_id, now)

    def test_happy_path_and_notifications(self):
        flow = self.make()
        res = flow.reserve(pkg("A"), "r", 0)
        self.assertEqual(flow.state_of("S1"), RESERVED)
        op = flow.begin_deposit(res.reservation_id, "d", 1)
        self.assertIs(op.status, OperationStatus.OPEN)
        self.assertEqual(flow.pending_notifications(), [])
        ticket = flow.confirm_deposit(op.operation_id, 2)
        self.assertEqual(flow.confirm_deposit(op.operation_id, 3), ticket)
        (note,) = flow.pending_notifications()
        self.assertEqual((note.recipient_id, note.package_id, note.code), ("ann", "A", ticket.code))
        flow.acknowledge_notification(note.notification_id)
        self.assertEqual(flow.pending_notifications(), [])
        with self.assertRaises(NotFound):
            flow.acknowledge_notification(note.notification_id)
        pick = flow.begin_pickup(ticket.code, "p", 4)
        self.assertEqual(flow.state_of("S1"), OCCUPIED)
        receipt = flow.confirm_pickup(pick.operation_id, 5)
        self.assertEqual((receipt.package_id, receipt.picked_up_at), ("A", 5))
        self.assertEqual(flow.state_of("S1"), FREE)
        # Late retries return the old outcome and move nothing.
        self.assertEqual(flow.confirm_pickup(pick.operation_id, 9), receipt)
        again = flow.begin_pickup(ticket.code, "p", 9)
        self.assertIs(again.status, OperationStatus.COMPLETED)
        self.assertEqual(len(self.commands), 2)
        with self.assertRaises(InvalidCode):
            flow.begin_pickup(ticket.code, "other", 9)
        with self.assertRaises(OperationNotActive):
            flow.begin_deposit(res.reservation_id, "other", 9)

    def test_reserve_retry_and_conflict(self):
        flow = self.make([("S1", S), ("S2", S)])
        first = flow.reserve(pkg("A"), "r", 0)
        self.assertEqual(flow.reserve(pkg("A"), "r", 1), first)
        self.assertEqual(flow.state_of("S2"), FREE)
        with self.assertRaises(ValueError):
            flow.reserve(pkg("B"), "r", 1)
        with self.assertRaises(DuplicatePackage):
            flow.reserve(pkg("A"), "r2", 1)
        with self.assertRaises(ValueError):
            flow.reserve(pkg("B"), "", 1)

    def test_reservation_boundary(self):
        flow = self.make()
        first = flow.reserve(pkg("A"), "a", 0)
        self.assertEqual(flow.expire_reservations(9), [])
        with self.assertRaises(NoCompartmentAvailable):
            flow.reserve(pkg("B"), "b", 9)
        with self.assertRaises(ReservationExpired):
            flow.begin_deposit(first.reservation_id, "d", 10)
        # The refused request id works later, and reserve itself frees the old hold.
        self.assertEqual(flow.reserve(pkg("B"), "b", 10).compartment_id, "S1")
        self.assertEqual(flow.expire_reservations(10), [])
        self.assertEqual(len(flow.expire_reservations(20)), 1)
        self.assertEqual(flow.state_of("S1"), FREE)

    def test_deposit_can_begin_in_last_second(self):
        flow = self.make()
        res = flow.reserve(pkg("A"), "a", 0)
        op = flow.begin_deposit(res.reservation_id, "d", 9)
        self.assertIs(op.status, OperationStatus.OPEN)

    def test_door_failure_allows_a_new_request(self):
        self.replies = {1: DoorResult.FAILED, 3: DoorResult.FAILED}
        flow = self.make()
        res = flow.reserve(pkg("A"), "a", 0)
        failed = flow.begin_deposit(res.reservation_id, "d1", 0)
        self.assertIs(failed.status, OperationStatus.FAILED)
        with self.assertRaises(OperationNotActive):
            flow.confirm_deposit(failed.operation_id, 0)
        with self.assertRaises(OperationNotActive):
            flow.abort_operation(failed.operation_id, 0)
        op = flow.begin_deposit(res.reservation_id, "d2", 1)
        ticket = flow.confirm_deposit(op.operation_id, 1)
        failed = flow.begin_pickup(ticket.code, "p1", 2)
        self.assertIs(failed.status, OperationStatus.FAILED)
        self.assertEqual(flow.state_of("S1"), OCCUPIED)
        op = flow.begin_pickup(ticket.code, "p2", 3)
        self.assertEqual(flow.confirm_pickup(op.operation_id, 3).package_id, "A")

    def test_door_exception_counts_as_unknown(self):
        self.replies = {1: OSError("timeout")}
        flow = self.make()
        res = flow.reserve(pkg("A"), "a", 0)
        op = flow.begin_deposit(res.reservation_id, "d", 0)
        self.assertIs(op.status, OperationStatus.UNKNOWN)
        with self.assertRaises(OperationInProgress):
            flow.begin_deposit(res.reservation_id, "d2", 0)
        self.assertEqual(flow.expire_reservations(50), [])
        self.assertEqual(flow.state_of("S1"), RESERVED)
        aborted = flow.abort_operation(op.operation_id, 50)
        self.assertIs(aborted.status, OperationStatus.ABORTED)
        self.assertEqual(flow.abort_operation(op.operation_id, 50), aborted)
        with self.assertRaises(OperationNotActive):
            flow.confirm_deposit(op.operation_id, 50)
        self.assertEqual(flow.expire_reservations(50), [res.reservation_id])

    def test_unreadable_door_reply_counts_as_unknown(self):
        for reply in (["OPENED"], None, "OPENED", {}):
            flow = LockerWorkflow([("S1", S)], 10, 100, lambda _c, _o, reply=reply: reply)
            res = flow.reserve(pkg("A"), "r", 0)
            op = flow.begin_deposit(res.reservation_id, "d", 0)
            with self.subTest(reply=reply):
                self.assertIs(op.status, OperationStatus.UNKNOWN)
                # Staff can still settle it, so the compartment is not stuck.
                flow.abort_operation(op.operation_id, 10)
                self.assertEqual(flow.expire_reservations(10), [res.reservation_id])

    def test_lost_pickup_confirmation_keeps_compartment(self):
        self.replies = {2: DoorResult.UNKNOWN}
        flow = self.make()
        ticket = self.stored(flow)
        op = flow.begin_pickup(ticket.code, "p", 99)
        with self.assertRaises(OperationInProgress):
            flow.begin_pickup(ticket.code, "p2", 99)
        self.assertEqual(flow.mark_overdue(100), [])
        with self.assertRaises(NoCompartmentAvailable):
            flow.reserve(pkg("B"), "b", 100)
        # The pickup began in time, so a late confirmation is accepted.
        self.assertEqual(flow.confirm_pickup(op.operation_id, 150).picked_up_at, 150)
        with self.assertRaises(OperationNotActive):
            flow.abort_operation(op.operation_id, 150)

    def test_aborted_pickup_can_become_overdue(self):
        flow = self.make()
        ticket = self.stored(flow)
        op = flow.begin_pickup(ticket.code, "p", 99)
        flow.abort_operation(op.operation_id, 99)
        self.assertEqual(flow.mark_overdue(99), [])
        with self.assertRaises(NotOverdue):
            flow.confirm_overdue_removal("A", 100)
        with self.assertRaises(CodeExpired):
            flow.begin_pickup(ticket.code, "p2", 100)
        self.assertEqual(flow.mark_overdue(100), ["A"])
        self.assertEqual(flow.mark_overdue(100), [])
        self.assertEqual(flow.state_of("S1"), OVERDUE)
        with self.assertRaises(NoCompartmentAvailable):
            flow.reserve(pkg("B"), "b", 101)
        self.assertEqual(flow.confirm_overdue_removal("A", 101), "S1")
        self.assertEqual(flow.state_of("S1"), FREE)

    def test_overdue_order(self):
        flow = self.make([("S1", S), ("S2", S), ("S3", S)])
        self.stored(flow, "C", 0)
        self.stored(flow, "B", 1)
        self.stored(flow, "A", 1)
        self.assertEqual(flow.mark_overdue(101), ["C", "A", "B"])

    def test_calls_during_the_door_command(self):
        seen = []

        def door(compartment_id, operation_id):
            if not seen:
                seen.append(flow.begin_deposit(res.reservation_id, "d", 0).status)
                for call in (
                    lambda: flow.begin_deposit(res.reservation_id, "d2", 0),
                    lambda: flow.abort_operation(operation_id, 0),
                ):
                    with self.assertRaises(OperationInProgress):
                        call()
                # Another thread must not wait for the slow hardware.
                worker = threading.Thread(target=lambda: seen.append(flow.state_of("S1")))
                worker.daemon = True
                worker.start()
                worker.join(2)
                flow.confirm_deposit(operation_id, 0)
            return DoorResult.UNKNOWN

        flow = LockerWorkflow([("S1", S)], 10, 100, door)
        res = flow.reserve(pkg("A"), "r", 0)
        op = flow.begin_deposit(res.reservation_id, "d", 0)
        self.assertEqual(seen, [OperationStatus.PENDING, RESERVED])
        self.assertIs(op.status, OperationStatus.COMPLETED)

    def test_unknown_ids_and_wrong_kind(self):
        flow = self.make()
        res = flow.reserve(pkg("A"), "r", 0)
        op = flow.begin_deposit(res.reservation_id, "d", 0)
        for call in (
            lambda: flow.begin_deposit("nope", "x", 0),
            lambda: flow.confirm_deposit("nope", 0),
            lambda: flow.confirm_pickup(op.operation_id, 0),
            lambda: flow.abort_operation("nope", 0),
        ):
            with self.assertRaises(NotFound):
                call()
        with self.assertRaises(InvalidCode):
            flow.begin_pickup("999999", "p", 0)
        with self.assertRaises(ValueError):
            flow.state_of("nope")
        for windows in ((0, 5), (5, 0)):
            with self.assertRaises(ValueError):
                LockerWorkflow([], *windows, self.door)


# ----------------------------------------------------------------------------
# Randomized tests against a model that rescans everything on every call
# ----------------------------------------------------------------------------


class SlowSite:
    """Direct reading of the rules. Every question is answered by scanning lists."""

    def __init__(self, compartments, window, share=1, holdback=None, queueing=False):
        self.compartments = compartments
        self.window = window
        self.share = share
        self.holdback = holdback or {}
        self.queueing = queueing
        self.inside = []  # [package, compartment id, expiry, reported]
        self.line = []
        self.assigned = []

    def contents(self, cid):
        return [row for row in self.inside if row[1] == cid]

    def choose(self, package, now):
        if self.share > 1 and package.size == S:
            for cid, size in self.compartments:
                rows = self.contents(cid)
                if size == L and 0 < len(rows) < self.share and all(
                    r[0].size == S and r[0].recipient_id == package.recipient_id and now < r[2]
                    for r in rows
                ):
                    return cid
        for want in (S, M, L):
            free = [c for c, size in self.compartments if size == want and not self.contents(c)]
            held = 0 if package.is_vip else self.holdback.get(want, 0)
            if want >= package.size and len(free) > held:
                return free[0]
        return None

    def add(self, package, now):
        ids = [r[0].package_id for r in self.inside] + [p.package_id for p in self.line]
        if package.package_id in ids:
            return "duplicate"
        cid = self.choose(package, now)
        if cid is None:
            if self.queueing:
                self.line.append(package)
            return None
        self.inside.append([package, cid, now + self.window, False])
        return (cid, now + self.window)

    def row(self, package_id):
        return next((r for r in self.inside if r[0].package_id == package_id), None)

    def leave(self, row, now):
        self.inside.remove(row)
        for package in list(self.line):
            cid = self.choose(package, now)
            if cid is not None:
                self.line.remove(package)
                self.inside.append([package, cid, now + self.window, False])
                self.assigned.append((package.package_id, cid, now + self.window))

    def report(self, now):
        late = [r for r in self.inside if now >= r[2] and not r[3]]
        for r in late:
            r[3] = True
        return [r[0].package_id for r in late]

    def state(self, cid):
        rows = self.contents(cid)
        if not rows:
            return FREE
        return OVERDUE if any(r[3] for r in rows) else OCCUPIED


class RandomizedAgainstModel(unittest.TestCase):
    def run_case(self, rng, kind):
        compartments = [(f"c{i}", rng.choice([S, M, L])) for i in range(rng.randint(0, 6))]
        rng.shuffle(compartments)
        window = rng.randint(1, 8)
        if kind == "shared":
            share = rng.randint(2, 3)
            site = SharedLockerSystem(compartments, window, share)
            model = SlowSite(compartments, window, share=share)
        elif kind == "vip":
            holdback = {size: rng.randint(0, 2) for size in Size}
            site = VipLockerSystem(compartments, window, holdback)
            model = SlowSite(compartments, window, holdback=holdback)
        elif kind == "waitlist":
            site = WaitlistLockerSystem(compartments, window)
            model = SlowSite(compartments, window, queueing=True)
        else:
            site = LockerSystem(compartments, window)
            model = SlowSite(compartments, window)
        codes = {}
        now = 0
        for _ in range(40):
            now += rng.choice([0, 0, 1, 2])
            name = f"p{rng.randint(0, 11)}"
            action = rng.random()
            if action < 0.5:
                package = Package(name, rng.choice(list(Size)), rng.choice("xy"), rng.random() < 0.3)
                expected = model.add(package, now)
                try:
                    if kind == "waitlist":
                        ticket = site.deposit_or_wait(package, now)
                    else:
                        ticket = site.deposit(package, now)
                    got = ticket and (ticket.compartment_id, ticket.expires_at)
                    if ticket:
                        codes[name] = ticket.code
                except DuplicatePackage:
                    got = "duplicate"
                except NoCompartmentAvailable:
                    got = None
                self.assertEqual(got, expected)
            elif action < 0.75 and model.row(name):
                row = model.row(name)
                if now >= row[2]:
                    with self.assertRaises(CodeExpired):
                        site.pick_up(codes[name], now)
                else:
                    self.assertEqual(site.pick_up(codes[name], now), name)
                    model.leave(row, now)
            elif action < 0.85:
                self.assertEqual(site.mark_overdue(now), model.report(now))
            else:
                row = model.row(name)
                if row and now >= row[2]:
                    self.assertEqual(site.remove_overdue(name, now), row[1])
                    model.leave(row, now)
                else:
                    with self.assertRaises(NotOverdue):
                        site.remove_overdue(name, now)
            if kind == "waitlist":
                got = site.take_assignments()
                codes.update((t.package_id, t.code) for t in got)
                self.assertEqual(
                    [(t.package_id, t.compartment_id, t.expires_at) for t in got], model.assigned
                )
                model.assigned = []
                self.assertEqual(site.waiting(), [p.package_id for p in model.line])
            for cid, _ in compartments:
                self.assertEqual(site.state_of(cid), model.state(cid))
            self.assertEqual(
                site.free_counts(),
                {s: sum(z == s and not model.contents(c) for c, z in compartments) for s in Size},
            )

    def test_all_variants(self):
        for kind in ("base", "shared", "vip", "waitlist"):
            rng = random.Random(f"a005-{kind}")
            for case in range(250):
                with self.subTest(kind=kind, case=case):
                    self.run_case(rng, kind)

    def test_smallest_fit_places_every_batch_that_can_be_placed(self):
        def can_place(sizes, rooms):
            if not sizes:
                return True
            return any(
                room >= sizes[0] and can_place(sizes[1:], rooms[:i] + rooms[i + 1:])
                for i, room in enumerate(rooms)
            )

        rng = random.Random(5005)
        feasible = 0
        for _ in range(400):
            rooms = [rng.choice(list(Size)) for _ in range(rng.randint(1, 5))]
            sizes = [rng.choice(list(Size)) for _ in range(rng.randint(1, len(rooms)))]
            if not can_place(sizes, rooms):
                continue
            feasible += 1
            site = LockerSystem([(f"c{i}", room) for i, room in enumerate(rooms)], 9)
            for i, size in enumerate(sizes):
                site.deposit(pkg(f"p{i}", size), 0)
        self.assertGreater(feasible, 100)

    def test_workflow_invariants(self):
        """Random retries and door faults: the workflow agrees with a small model."""
        rng = random.Random(99)
        for _ in range(150):
            sizes = [rng.choice(list(Size)) for _ in range(rng.randint(1, 4))]
            compartments = [(f"c{i}", size) for i, size in enumerate(sizes)]

            def door(_cid, _op):
                return rng.choice(list(DoorResult))

            flow = LockerWorkflow(compartments, 4, 6, door)
            model = {}  # compartment id -> [name, state, expiry, open op, reservation, code]
            now = 0
            for step in range(50):
                now += rng.choice([0, 1])
                cid = rng.choice(compartments)[0]
                row = model.get(cid)
                action = rng.randrange(4)
                if action == 0:
                    size = rng.choice(list(Size))
                    model = {
                        c: r for c, r in model.items()
                        if not (r[1] is RESERVED and r[3] is None and now >= r[2])
                    }
                    fits = [(z, i) for i, (c, z) in enumerate(compartments) if z >= size and c not in model]
                    name = f"p{step}"
                    if fits:
                        res = flow.reserve(pkg(name, size), name, now)
                        self.assertEqual(res.compartment_id, f"c{min(fits)[1]}")
                        model[res.compartment_id] = [
                            name, RESERVED, now + 4, None, res.reservation_id, None,
                        ]
                    else:
                        with self.assertRaises(NoCompartmentAvailable):
                            flow.reserve(pkg(name, size), name, now)
                elif action == 1 and row:
                    if row[1] is RESERVED:
                        begin, key, late = flow.begin_deposit, row[4], ReservationExpired
                    else:
                        begin, key, late = flow.begin_pickup, row[5], CodeExpired
                    if row[3]:
                        with self.assertRaises(OperationInProgress):
                            begin(key, f"q{step}", now)
                    elif now >= row[2]:
                        with self.assertRaises(late):
                            begin(key, f"q{step}", now)
                    else:
                        op = begin(key, f"q{step}", now)
                        self.assertEqual(op, begin(key, f"q{step}", now))
                        if op.status is not OperationStatus.FAILED:
                            row[3] = op.operation_id
                elif action == 2 and row and row[3]:
                    if rng.random() < 0.4:
                        flow.abort_operation(row[3], now)
                        row[3] = None
                    elif row[1] is RESERVED:
                        ticket = flow.confirm_deposit(row[3], now)
                        row[1:4] = [OCCUPIED, now + 6, None]
                        row[5] = ticket.code
                    else:
                        self.assertEqual(flow.confirm_pickup(row[3], now).package_id, row[0])
                        del model[cid]
                elif action == 3:
                    stale = {
                        c for c, r in model.items()
                        if r[1] is RESERVED and r[3] is None and now >= r[2]
                    }
                    expected = {model[c][4] for c in stale}
                    self.assertEqual(set(flow.expire_reservations(now)), expected)
                    for c in stale:
                        del model[c]
                    late_rows = [
                        r for r in model.values()
                        if r[1] is OCCUPIED and r[3] is None and now >= r[2]
                    ]
                    self.assertEqual(set(flow.mark_overdue(now)), {r[0] for r in late_rows})
                    for r in late_rows:
                        r[1] = OVERDUE
                    if row and row[1] is OVERDUE:
                        self.assertEqual(flow.confirm_overdue_removal(row[0], now), cid)
                        del model[cid]
                for c, _ in compartments:
                    self.assertEqual(flow.state_of(c), model[c][1] if c in model else FREE)


if __name__ == "__main__":
    unittest.main()
