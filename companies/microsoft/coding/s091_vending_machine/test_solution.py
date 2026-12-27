import itertools
import random
import unittest

from solution import (
    CannotMakeChange,
    CardGateway,
    DispenseFailed,
    Dispenser,
    InsufficientFunds,
    PaymentDeclined,
    Product,
    Receipt,
    SoldOut,
    State,
    VendingError,
    VendingMachine,
    WrongState,
    make_change,
)


class FakeMotor(Dispenser):
    """Drops the item unless told otherwise, and can run a hook meanwhile."""

    def __init__(self, result=True, hook=None):
        self.result = result
        self.hook = hook
        self.calls = []

    def release(self, slot):
        self.calls.append(slot)
        if self.hook:
            self.hook()
        if isinstance(self.result, Exception):
            raise self.result
        return self.result


class FakeGateway(CardGateway):
    def __init__(self, approve=True, capture_error=None):
        self.approve = approve
        self.capture_error = capture_error
        self.log = []

    def authorize(self, card_id, cents):
        self.log.append(("authorize", card_id, cents))
        return "t1" if self.approve else None

    def capture(self, token):
        self.log.append(("capture", token))
        if self.capture_error:
            raise self.capture_error

    def void(self, token):
        self.log.append(("void", token))


def cents(coins):
    return sum(value * count for value, count in coins.items())


def build(motor=None, gateway=None):
    slots = {
        "A1": (Product("Cola", 150), 1),
        "A2": (Product("Chips", 125), 2),
        "B1": (Product("Gum", 30), 0),
    }
    coins = {100: 2, 25: 4, 10: 5, 5: 2}
    return VendingMachine(slots, coins, motor or FakeMotor(), gateway)


def candy(price, coins, count=3, motor=None):
    slots = {"C1": (Product("Candy", price), count)}
    return VendingMachine(slots, coins, motor or FakeMotor())


def brute_change(amount, available):
    """Try every group of coins, with the tie rule from the question."""
    values = sorted(available, reverse=True)
    best = None
    for counts in itertools.product(*(range(available[v] + 1) for v in values)):
        if sum(v * c for v, c in zip(values, counts)) == amount:
            key = (sum(counts), tuple(-c for c in counts))
            if best is None or key < best[0]:
                best = (key, {v: c for v, c in zip(values, counts) if c})
    return None if best is None else best[1]


class Examples(unittest.TestCase):
    def test_example_1_and_2(self):
        machine = build()
        self.assertEqual(machine.state, State.IDLE)
        machine.insert(100)
        self.assertEqual(machine.state, State.HAS_MONEY)
        machine.insert(100)
        self.assertEqual(machine.balance, 200)
        self.assertEqual(machine.select("A1"), Receipt("A1", Product("Cola", 150), {25: 2}))
        self.assertEqual(machine.state, State.IDLE)
        self.assertEqual(machine.balance, 0)
        self.assertEqual(machine.stock("A1"), 0)
        self.assertEqual(machine.coins(), {100: 4, 25: 2, 10: 5, 5: 2})

        machine.insert(100)
        with self.assertRaises(SoldOut):
            machine.select("A1")
        with self.assertRaises(InsufficientFunds) as caught:
            machine.select("A2")
        self.assertEqual(caught.exception.missing, 25)
        self.assertEqual((machine.balance, machine.state), (100, State.HAS_MONEY))
        machine.insert(25)
        self.assertEqual(machine.select("A2"), Receipt("A2", Product("Chips", 125), {}))
        self.assertEqual(machine.stock("A2"), 1)

    def test_example_3_cancel(self):
        machine = build()
        for coin in (25, 10, 25):
            machine.insert(coin)
        self.assertEqual(machine.cancel(), {25: 2, 10: 1})
        self.assertEqual((machine.state, machine.balance), (State.IDLE, 0))
        self.assertEqual(machine.coins(), {100: 2, 25: 4, 10: 5, 5: 2})

    def test_example_4_change(self):
        machine = candy(70, {100: 0, 25: 1, 10: 3})
        machine.insert(100)
        self.assertEqual(machine.select("C1").change, {10: 3})
        self.assertEqual(machine.coins(), {100: 1, 25: 1, 10: 0})

        machine = candy(60, {100: 0, 25: 1, 10: 3})
        machine.insert(100)
        with self.assertRaises(CannotMakeChange):
            machine.select("C1")
        self.assertEqual((machine.balance, machine.state), (100, State.HAS_MONEY))
        self.assertEqual(machine.stock("C1"), 3)
        self.assertEqual(machine.cancel(), {100: 1})

    def test_example_5_motor_fault(self):
        for result in (False, None, 1, RuntimeError("jam")):
            with self.subTest(result=result):
                machine = build(FakeMotor(result))
                machine.insert(100)
                machine.insert(100)
                with self.assertRaises(DispenseFailed) as caught:
                    machine.select("A1")
                self.assertEqual(caught.exception.refund, {100: 2})
                self.assertEqual(caught.exception.slot, "A1")
                self.assertEqual(machine.state, State.OUT_OF_SERVICE)
                self.assertEqual((machine.balance, machine.stock("A1")), (0, 1))
                self.assertEqual(machine.coins(), {100: 2, 25: 4, 10: 5, 5: 2})


class CashRules(unittest.TestCase):
    def test_customer_coins_can_be_change(self):
        machine = candy(5, {10: 0, 5: 0})
        for coin in (5, 10, 5):
            machine.insert(coin)
        # 15 cents of change can only come from the coins just inserted.
        self.assertEqual(machine.select("C1").change, {10: 1, 5: 1})
        self.assertEqual(machine.coins(), {10: 0, 5: 1})

    def test_exact_price_needs_no_change(self):
        machine = candy(25, {25: 0})
        machine.insert(25)
        self.assertEqual(machine.select("C1").change, {})
        self.assertEqual(machine.coins(), {25: 1})

    def test_one_cent_short(self):
        machine = candy(26, {25: 0, 1: 0})
        machine.insert(25)
        with self.assertRaises(InsufficientFunds) as caught:
            machine.select("C1")
        self.assertEqual(caught.exception.missing, 1)

    def test_check_order(self):
        machine = build()
        with self.assertRaises(WrongState):
            machine.select("ZZ")  # The state is checked before the slot.
        machine.insert(5)
        with self.assertRaises(ValueError):
            machine.select("ZZ")
        with self.assertRaises(SoldOut):
            machine.select("B1")  # Empty and too expensive: SoldOut wins.

    def test_rejected_coin_changes_nothing(self):
        machine = build()
        for coin in (0, -5, 7, True, 5.0, "5", None):
            with self.subTest(coin=coin), self.assertRaises(ValueError):
                machine.insert(coin)
        self.assertEqual((machine.state, machine.balance), (State.IDLE, 0))

    def test_last_item(self):
        machine = candy(25, {25: 0}, count=1)
        machine.insert(25)
        machine.select("C1")
        machine.insert(25)
        with self.assertRaises(SoldOut):
            machine.select("C1")
        self.assertEqual(machine.cancel(), {25: 1})

    def test_returned_views_are_copies(self):
        machine = build()
        machine.coins()[100] = 99
        self.assertEqual(machine.coins()[100], 2)
        start = {25: 1}
        machine = candy(25, start)
        start[25] = 50
        self.assertEqual(machine.coins(), {25: 1})


class StateRules(unittest.TestCase):
    def requests(self, machine):
        return {
            "insert": lambda: machine.insert(25),
            "select": lambda: machine.select("A2"),
            "cancel": machine.cancel,
            "pay_by_card": lambda: machine.pay_by_card("A2", "c"),
            "begin_service": machine.begin_service,
            "end_service": machine.end_service,
            "restock": lambda: machine.restock("A2", 1),
            "load_coins": lambda: machine.load_coins({5: 1}),
        }

    def snapshot(self, machine):
        return (machine.state, machine.balance, machine.coins(), machine.stock("A2"))

    def refused(self, prepare):
        names = set()
        for name in self.requests(build()):
            machine = build(gateway=FakeGateway())
            prepare(machine)
            before = self.snapshot(machine)
            try:
                self.requests(machine)[name]()
            except WrongState:
                names.add(name)
                self.assertEqual(before, self.snapshot(machine))
            except VendingError:
                pass
        return names

    def test_refused_requests_per_state(self):
        service = {"end_service", "restock", "load_coins"}
        self.assertEqual(self.refused(lambda m: None), service | {"select"})
        self.assertEqual(
            self.refused(lambda m: m.insert(100)),
            service | {"pay_by_card", "begin_service"},
        )
        self.assertEqual(
            self.refused(lambda m: m.begin_service()),
            {"insert", "select", "cancel", "pay_by_card", "begin_service"},
        )

    def test_everything_is_refused_while_dispensing(self):
        refused = []
        seen = []

        def hook():
            seen.append(machine.state)
            for name, call in self.requests(machine).items():
                try:
                    call()
                except WrongState:
                    refused.append(name)

        machine = build(FakeMotor(hook=hook), FakeGateway())
        machine.insert(100)
        machine.insert(25)
        self.assertEqual(machine.select("A2").change, {})
        self.assertEqual(seen, [State.DISPENSING])
        self.assertEqual(len(refused), 8)
        self.assertEqual((machine.state, machine.stock("A2")), (State.IDLE, 1))

    def test_cancel_when_idle(self):
        machine = build()
        self.assertEqual(machine.cancel(), {})
        machine.insert(5)
        self.assertEqual(machine.cancel(), {5: 1})
        self.assertEqual(machine.cancel(), {})
        self.assertEqual(machine.state, State.IDLE)


class CardVariant(unittest.TestCase):
    def test_sale(self):
        gateway = FakeGateway()
        machine = build(gateway=gateway)
        self.assertEqual(machine.pay_by_card("A1", "c9"), Receipt("A1", Product("Cola", 150), {}))
        self.assertEqual(gateway.log, [("authorize", "c9", 150), ("capture", "t1")])
        self.assertEqual((machine.stock("A1"), machine.state), (0, State.IDLE))
        self.assertEqual(machine.coins(), {100: 2, 25: 4, 10: 5, 5: 2})

    def test_declined_or_no_reader(self):
        for gateway in (FakeGateway(approve=False), None):
            motor = FakeMotor()
            machine = build(motor, gateway)
            with self.assertRaises(PaymentDeclined):
                machine.pay_by_card("A1", "c9")
            self.assertEqual((machine.stock("A1"), machine.state), (1, State.IDLE))
            self.assertEqual(motor.calls, [])

    def test_bad_request_never_touches_the_card(self):
        gateway = FakeGateway()
        machine = build(gateway=gateway)
        with self.assertRaises(SoldOut):
            machine.pay_by_card("B1", "c9")
        with self.assertRaises(ValueError):
            machine.pay_by_card("ZZ", "c9")
        with self.assertRaises(ValueError):
            machine.pay_by_card("A1", "")
        self.assertEqual(gateway.log, [])

    def test_fault_releases_the_hold(self):
        gateway = FakeGateway()
        machine = build(FakeMotor(False), gateway)
        with self.assertRaises(DispenseFailed) as caught:
            machine.pay_by_card("A1", "c9")
        self.assertEqual(caught.exception.refund, {})
        self.assertEqual(gateway.log, [("authorize", "c9", 150), ("void", "t1")])
        self.assertEqual((machine.stock("A1"), machine.state), (1, State.OUT_OF_SERVICE))

    def test_failed_capture_does_not_lock_the_machine(self):
        machine = build(gateway=FakeGateway(capture_error=ConnectionError("down")))
        with self.assertRaises(ConnectionError):
            machine.pay_by_card("A1", "c9")
        self.assertEqual((machine.stock("A1"), machine.state), (0, State.IDLE))


class ServiceVariant(unittest.TestCase):
    def test_round_trip(self):
        machine = build()
        machine.begin_service()
        machine.restock("B1", 4)
        machine.load_coins({5: 3, 100: 0})
        machine.end_service()
        self.assertEqual((machine.stock("B1"), machine.coins()[5]), (4, 5))
        self.assertEqual(machine.state, State.IDLE)

    def test_recovery_after_a_fault(self):
        motor = FakeMotor(False)
        machine = candy(25, {25: 0}, motor=motor)
        machine.insert(25)
        with self.assertRaises(DispenseFailed):
            machine.select("C1")
        motor.result = True
        machine.end_service()
        machine.insert(25)
        self.assertEqual(machine.select("C1").change, {})
        self.assertEqual(machine.stock("C1"), 2)

    def test_bad_input(self):
        machine = build()
        machine.begin_service()
        for slot, count in (("ZZ", 1), ("A1", 0), ("A1", -1), ("A1", True)):
            with self.subTest(slot=slot, count=count), self.assertRaises(ValueError):
                machine.restock(slot, count)
        for coins in ({5: 1, 7: 1}, {5: 1, 10: -1}):
            with self.subTest(coins=coins), self.assertRaises(ValueError):
                machine.load_coins(coins)
        self.assertEqual(machine.coins(), {100: 2, 25: 4, 10: 5, 5: 2})
        self.assertEqual(machine.stock("A1"), 1)


class Construction(unittest.TestCase):
    def test_bad_values(self):
        for name, price in (("", 5), ("x", 0), ("x", -1), ("x", 1.5), ("x", True)):
            with self.subTest(name=name, price=price), self.assertRaises(ValueError):
                Product(name, price)
        good = Product("x", 5)
        for slots in ({"": (good, 1)}, {1: (good, 1)}, {"A": (good, -1)}, {"A": ("x", 1)}):
            with self.subTest(slots=slots), self.assertRaises(ValueError):
                VendingMachine(slots, {5: 1}, FakeMotor())
        for coins in ({0: 1}, {-5: 1}, {5: -1}, {True: 1}):
            with self.subTest(coins=coins), self.assertRaises(ValueError):
                VendingMachine({"A": (good, 1)}, coins, FakeMotor())

    def test_unknown_stock(self):
        with self.assertRaises(ValueError):
            build().stock("ZZ")


class AwkwardCases(unittest.TestCase):
    def test_slot_codes_of_a_wrong_type(self):
        machine = build(gateway=FakeGateway())
        for slot in (None, 1, ["A1"], {}, ""):
            with self.subTest(slot=slot):
                with self.assertRaises(ValueError):
                    machine.stock(slot)
                with self.assertRaises(ValueError):
                    machine.pay_by_card(slot, "c9")
        machine.insert(100)
        with self.assertRaises(ValueError):
            machine.select(["A1"])
        self.assertEqual((machine.balance, machine.state), (100, State.HAS_MONEY))

    def test_card_network_errors(self):
        class Broken(FakeGateway):
            def authorize(self, card_id, cents):
                if card_id == "down":
                    raise ConnectionError("authorize")
                return super().authorize(card_id, cents)

            def void(self, token):
                raise ConnectionError("void")

        motor = FakeMotor(False)
        machine = build(motor, Broken())
        with self.assertRaises(ConnectionError):
            machine.pay_by_card("A1", "down")
        self.assertEqual((motor.calls, machine.state), ([], State.IDLE))
        with self.assertRaises(ConnectionError):
            machine.pay_by_card("A1", "c9")
        # The item is still there, and a technician must look at the machine.
        self.assertEqual((machine.stock("A1"), machine.state), (1, State.OUT_OF_SERVICE))

    def test_change_at_the_stated_limits(self):
        # Largest-first takes 9999 and then lacks a coin of 1.
        self.assertEqual(make_change(10000, {9999: 1, 5000: 2, 3: 4000}), {5000: 2})
        coins = {value: 2000 for value in (1, 2, 5, 10, 20, 25, 50, 100, 200, 500)}
        self.assertEqual(make_change(10000, coins), {500: 20})
        coins[500] = 19
        self.assertEqual(make_change(10000, coins), {500: 19, 200: 2, 100: 1})


class MakeChange(unittest.TestCase):
    def test_small_cases(self):
        self.assertEqual(make_change(0, {}), {})
        self.assertEqual(make_change(0, {5: 2}), {})
        self.assertIsNone(make_change(5, {}))
        self.assertIsNone(make_change(5, {5: 0}))
        self.assertEqual(make_change(30, {25: 1, 10: 3}), {10: 3})
        self.assertIsNone(make_change(40, {25: 1, 10: 3}))

    def test_tie_rule(self):
        # 5+1 and 3+3 both use two coins, and the larger coin wins.
        self.assertEqual(make_change(6, {3: 2, 5: 1, 1: 1}), {5: 1, 1: 1})
        # 9+2+2 and 7+5+1 both use three coins.
        self.assertEqual(make_change(13, {9: 1, 7: 1, 5: 1, 2: 2, 1: 1}), {9: 1, 2: 2})

    def test_bad_input(self):
        for amount, coins in ((-1, {}), (True, {}), (5, {0: 1}), (5, {5: -1})):
            with self.subTest(amount=amount, coins=coins), self.assertRaises(ValueError):
                make_change(amount, coins)

    def test_input_is_not_changed(self):
        coins = {25: 1, 10: 3}
        make_change(30, coins)
        self.assertEqual(coins, {25: 1, 10: 3})

    def test_random_against_brute_force(self):
        rng = random.Random(91)
        for _ in range(1500):
            values = rng.sample(range(1, 13), rng.randint(0, 5))
            coins = {value: rng.randint(0, 3) for value in values}
            amount = rng.randint(0, 45)
            self.assertEqual(make_change(amount, coins), brute_change(amount, coins))


class RandomSessions(unittest.TestCase):
    """Replay random requests against a small independent model."""

    def test_random_sessions(self):
        rng = random.Random(2026)
        seen = set()
        for _ in range(250):
            prices = {"A": rng.randint(1, 12) * 5, "B": rng.randint(1, 12) * 5}
            stock = {"A": rng.randint(0, 3), "B": rng.randint(0, 3)}
            box = {value: rng.randint(0, 2) for value in (5, 10, 25, 50)}
            motor = FakeMotor()
            machine = VendingMachine(
                {s: (Product(s, prices[s]), stock[s]) for s in prices}, box, motor
            )
            held, broken = {}, False
            for _ in range(30):
                action = rng.choice(["insert"] * 3 + ["select"] * 3 + ["cancel", "end"])
                slot = rng.choice("AB")
                coin = rng.choice([5, 10, 25, 50])
                motor.result = rng.random() > 0.1
                expected = None
                if action == "insert":
                    if broken:
                        expected = WrongState
                    else:
                        held[coin] = held.get(coin, 0) + 1
                    call = lambda: machine.insert(coin)
                elif action == "cancel":
                    if broken:
                        expected = WrongState
                    else:
                        expected, held = held, {}
                    call = machine.cancel
                elif action == "end":
                    if broken:
                        broken = False
                    else:
                        expected = WrongState
                    call = machine.end_service
                else:
                    call = lambda: machine.select(slot).change
                    pool = {v: box[v] + held.get(v, 0) for v in box}
                    due = cents(held) - prices[slot]
                    change = brute_change(due, pool) if due >= 0 else None
                    if broken or not held:
                        expected = WrongState
                    elif stock[slot] == 0:
                        expected = SoldOut
                    elif due < 0:
                        expected = InsufficientFunds
                    elif change is None:
                        expected = CannotMakeChange
                    elif not motor.result:
                        expected, held, broken = DispenseFailed, {}, True
                    else:
                        expected, held = change, {}
                        stock[slot] -= 1
                        box = {v: pool[v] - change.get(v, 0) for v in pool}
                try:
                    got = call()
                except VendingError as error:
                    got = type(error)
                seen.add(got if isinstance(got, type) else action)
                self.assertEqual(got, expected)
                self.assertEqual(machine.coins(), box)
                self.assertEqual(machine.balance, cents(held))
                self.assertEqual({s: machine.stock(s) for s in stock}, stock)
                state = (State.OUT_OF_SERVICE if broken
                         else State.HAS_MONEY if held else State.IDLE)
                self.assertEqual(machine.state, state)
        # Every outcome must really have happened.
        self.assertEqual(seen, {
            "insert", "select", "cancel", "end", WrongState, SoldOut,
            InsufficientFunds, CannotMakeChange, DispenseFailed,
        })


if __name__ == "__main__":
    unittest.main()
