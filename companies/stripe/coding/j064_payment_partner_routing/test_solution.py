"""Tests for j064, payment partner routing."""
import json
import random
import unittest

from solution import (
    PartnerRouter,
    ResetOnChangeRouter,
    RotatingRouter,
    route_requests,
    run,
)

PARTNERS = {
    "US": {"USD": ["chase", "bank_of_america"], "EUR": ["wells", "bank_of_america"]},
    "UK": {"USD": ["symphony", "tello"], "EUR": ["bakn2", "bank9"]},
}
US_USD = ["US", "USD"]


def one_group(*banks):
    return {"US": {"USD": list(banks)}}


def pct(partners, shares, count, availability=None):
    return route_requests(
        partners, availability or {}, [US_USD] * count, "percentage", {"US:USD": shares}
    )


def brute_pick(banks, mode, shares, history):
    """Apply the rule by recounting the whole history of one group."""
    counts = [history.count(b) for b in banks]
    wanted = [shares.get(b, 0) if mode == "percentage" else 0 for b in banks]
    total = sum(wanted)
    best = 0
    for i in range(1, len(banks)):
        if total == 0:
            better = counts[i] < counts[best]
        else:
            n = len(history) + 1
            better = wanted[i] * n - counts[i] * total > wanted[best] * n - counts[best] * total
        if better:
            best = i
    return banks[best]


def random_setup(rng):
    pool = [f"b{i}" for i in range(6)]
    partners, weights, keys = {}, {}, []
    for country in ("US", "UK"):
        partners[country] = {}
        for currency in ("USD", "EUR"):
            banks = rng.sample(pool, rng.randint(0, 5))
            partners[country][currency] = banks
            keys.append((country, currency))
            if rng.random() < 0.8:
                weights[f"{country}:{currency}"] = {
                    b: rng.choice([0, 0, 1, 2, 3, 5, 10]) for b in banks if rng.random() < 0.8
                }
    availability = {b: rng.random() < 0.7 for b in pool if rng.random() < 0.6}
    keys.append(("FR", "EUR"))
    return partners, availability, weights, keys


class SourceExample(unittest.TestCase):
    def test_round_robin_example(self):
        document = {
            "partners": PARTNERS,
            "availability": {},
            "mode": "round_robin",
            "weights": {},
            "requests": [US_USD] * 4,
        }
        self.assertEqual(run(json.dumps(document)), "chase bank_of_america chase bank_of_america")


class RoundRobin(unittest.TestCase):
    def test_counts_are_kept_per_group(self):
        requests = [US_USD, ["US", "EUR"], US_USD, ["US", "EUR"], ["UK", "USD"]]
        self.assertEqual(
            route_requests(PARTNERS, {}, requests),
            ["chase", "wells", "bank_of_america", "bank_of_america", "symphony"],
        )

    def test_unavailable_bank_is_skipped(self):
        got = route_requests(one_group("a", "b", "c"), {"b": False, "c": True}, [US_USD] * 4)
        self.assertEqual(got, ["a", "c", "a", "c"])

    def test_no_bank(self):
        requests = [US_USD, ["US", "GBP"], ["FR", "EUR"]]
        got = route_requests(PARTNERS, {"chase": False, "bank_of_america": False}, requests)
        self.assertEqual(got, ["NONE", "NONE", "NONE"])
        self.assertEqual(route_requests(one_group(), {}, [US_USD]), ["NONE"])

    def test_weights_are_ignored(self):
        got = route_requests(
            one_group("a", "b"), {}, [US_USD] * 2, "round_robin", {"US:USD": {"b": 9}}
        )
        self.assertEqual(got, ["a", "b"])

    def test_empty_requests(self):
        self.assertEqual(route_requests(PARTNERS, {}, []), [])
        self.assertEqual(run(json.dumps({"partners": {}, "mode": "percentage", "requests": []})), "")


class Percentage(unittest.TestCase):
    def test_seventy_thirty(self):
        got = pct(one_group("a", "b"), {"a": 70, "b": 30}, 20)
        self.assertEqual(got[:10], list("abaaabaaba"))
        self.assertEqual(got[10:], got[:10])

    def test_tie_goes_to_earlier_bank(self):
        self.assertEqual(pct(one_group("z", "a"), {"z": 1, "a": 1}, 4), ["z", "a", "z", "a"])

    def test_weights_of_unavailable_banks_drop_out(self):
        got = pct(one_group("a", "b", "c"), {"a": 50, "b": 25, "c": 25}, 4, {"a": False})
        self.assertEqual(got, ["b", "c", "b", "c"])

    def test_zero_weight_bank_gets_nothing(self):
        self.assertEqual(pct(one_group("a", "b"), {"b": 4}, 5), ["b"] * 5)

    def test_zero_total_falls_back_to_fewest(self):
        for shares in ({}, {"a": 0, "b": 0}, {"other": 5}):
            self.assertEqual(pct(one_group("a", "b"), shares, 3), ["a", "b", "a"])
        got = pct(one_group("a", "b", "c"), {"a": 10}, 3, {"a": False})
        self.assertEqual(got, ["b", "c", "b"])

    def test_missing_group_in_weights(self):
        got = route_requests(one_group("a", "b"), {}, [US_USD] * 2, "percentage", None)
        self.assertEqual(got, ["a", "b"])

    def test_counts_match_weights_after_one_period(self):
        got = pct(one_group("a", "b", "c"), {"a": 5, "b": 3, "c": 2}, 30)
        for start in (0, 10, 20):
            block = got[start:start + 10]
            self.assertEqual([block.count(x) for x in "abc"], [5, 3, 2])

    def test_huge_weights(self):
        big = 10**18
        got = pct(one_group("a", "b"), {"a": big, "b": big + 1}, 4)
        self.assertEqual(got, ["b", "a", "b", "a"])


class ChangingAvailability(unittest.TestCase):
    def test_returning_bank_catches_up(self):
        router = PartnerRouter(one_group("a", "b"), {"b": False})
        self.assertEqual([router.route("US", "USD") for _ in range(3)], ["a"] * 3)
        router.set_available("b", True)
        self.assertEqual([router.route("US", "USD") for _ in range(4)], ["b", "b", "b", "a"])

    def test_reset_router_does_not_catch_up(self):
        router = ResetOnChangeRouter(one_group("a", "b"), {"b": False})
        for _ in range(3):
            router.route("US", "USD")
        router.set_available("b", True)
        self.assertEqual([router.route("US", "USD") for _ in range(4)], ["a", "b", "a", "b"])

    def test_reset_router_keeps_history_without_a_change(self):
        partners = {"US": {"USD": ["a", "b"], "EUR": ["c", "d"]}}
        router = ResetOnChangeRouter(partners)
        self.assertEqual(router.route("US", "USD"), "a")
        self.assertEqual(router.route("US", "EUR"), "c")
        router.set_available("a", True)  # already available
        self.assertEqual(router.route("US", "USD"), "b")
        router.set_available("a", False)
        self.assertEqual(router.route("US", "EUR"), "d")  # other group untouched

    def test_none_requests_leave_no_count(self):
        router = PartnerRouter(one_group("a", "b"), {"a": False, "b": False}, "percentage",
                               {"US:USD": {"a": 1, "b": 1}})
        self.assertEqual(router.route("US", "USD"), "NONE")
        router.set_available("a", True)
        router.set_available("b", True)
        self.assertEqual(router.route("US", "USD"), "a")

    def test_none_requests_do_not_advance_the_history(self):
        router = PartnerRouter(one_group("a", "b"), {}, "percentage",
                               {"US:USD": {"a": 70, "b": 30}})
        self.assertEqual(router.route("US", "USD"), "a")
        router.set_available("a", False)
        router.set_available("b", False)
        self.assertEqual([router.route("US", "USD") for _ in range(3)], ["NONE"] * 3)
        router.set_available("a", True)
        router.set_available("b", True)
        # This is request 2 of the group. Counting the NONE answers would give "a".
        self.assertEqual(router.route("US", "USD"), "b")

    def test_rotation(self):
        router = RotatingRouter(one_group("a", "b", "c"))
        self.assertEqual(router.route("US", "USD"), "a")
        router.set_available("b", False)
        self.assertEqual(router.route("US", "USD"), "c")
        router.set_available("b", True)
        self.assertEqual([router.route("US", "USD") for _ in range(4)], ["a", "b", "c", "a"])
        for bank in "abc":
            router.set_available(bank, False)
        self.assertEqual(router.route("US", "USD"), "NONE")
        self.assertEqual(router.route("US", "GBP"), "NONE")


class BadInput(unittest.TestCase):
    def test_rejected_values(self):
        good = one_group("a")
        cases = [
            (good, {}, [], "random", {}),
            (good, {"a": "false"}, [], "round_robin", {}),
            (good, {"a": 0}, [], "round_robin", {}),
            (good, [], [], "round_robin", {}),
            (good, {}, [], "percentage", {"US:USD": {"a": -1}}),
            (good, {}, [], "percentage", {"US:USD": {"a": 1.5}}),
            (good, {}, [], "percentage", {"US:USD": {"a": True}}),
            (good, {}, [], "percentage", {"US:USD": [1]}),
            (good, {}, [["US"]], "round_robin", {}),
            (good, {}, ["US"], "round_robin", {}),
            (good, {}, [["US:X", "USD"]], "round_robin", {}),
            (good, {}, [["", "USD"]], "round_robin", {}),
            (one_group("a", "a"), {}, [], "round_robin", {}),
            (one_group("a b"), {}, [], "round_robin", {}),
            (one_group(""), {}, [], "round_robin", {}),
            (one_group("NONE"), {}, [], "round_robin", {}),
            ({"US": {"USD": "chase"}}, {}, [], "round_robin", {}),
            ({"US": ["chase"]}, {}, [], "round_robin", {}),
        ]
        for partners, availability, requests, mode, weights in cases:
            with self.subTest(partners=partners, availability=availability,
                              requests=requests, mode=mode, weights=weights):
                with self.assertRaises(ValueError):
                    route_requests(partners, availability, requests, mode, weights)

    def test_bad_documents(self):
        for text in ("[]", "{}", "not json", '{"partners": {}, "requests": []}'):
            with self.subTest(text=text), self.assertRaises(ValueError):
                run(text)

    def test_set_available_needs_a_boolean(self):
        for router in (PartnerRouter({}), ResetOnChangeRouter({}), RotatingRouter({})):
            with self.assertRaises(ValueError):
                router.set_available("a", "no")


class Randomized(unittest.TestCase):
    def test_batch_and_online_match_recounting(self):
        rng = random.Random(64)
        for trial in range(600):
            partners, availability, weights, keys = random_setup(rng)
            mode = rng.choice(["round_robin", "percentage"])
            requests = [list(rng.choice(keys)) for _ in range(rng.randint(0, 80))]
            history, expected = {}, []
            for country, currency in requests:
                banks = [b for b in partners.get(country, {}).get(currency, [])
                         if availability.get(b, True)]
                if not banks:
                    expected.append("NONE")
                    continue
                past = history.setdefault((country, currency), [])
                past.append(brute_pick(banks, mode, weights.get(f"{country}:{currency}", {}), past))
                expected.append(past[-1])
            with self.subTest(trial=trial, mode=mode):
                got = route_requests(partners, availability, requests, mode, weights)
                self.assertEqual(got, expected)
                router = PartnerRouter(partners, availability, mode, weights)
                self.assertEqual([router.route(*r) for r in requests], expected)

    def test_changing_availability_matches_recounting(self):
        rng = random.Random(640)
        for trial in range(300):
            partners, availability, weights, keys = random_setup(rng)
            mode = rng.choice(["round_robin", "percentage"])
            router = PartnerRouter(partners, availability, mode, weights)
            flags, history = dict(availability), {}
            for _ in range(60):
                if rng.random() < 0.25:
                    bank, up = f"b{rng.randrange(6)}", rng.random() < 0.5
                    flags[bank] = up
                    router.set_available(bank, up)
                country, currency = rng.choice(keys)
                banks = [b for b in partners.get(country, {}).get(currency, [])
                         if flags.get(b, True)]
                expected = "NONE"
                if banks:
                    past = history.setdefault((country, currency), [])
                    shares = weights.get(f"{country}:{currency}", {})
                    expected = brute_pick(banks, mode, shares, past)
                    past.append(expected)
                with self.subTest(trial=trial):
                    self.assertEqual(router.route(country, currency), expected)


class Scale(unittest.TestCase):
    def test_largest_input(self):
        banks = [f"b{i}" for i in range(1000)]
        partners = one_group(*banks)
        got = route_requests(partners, {}, [US_USD] * 100_000)
        self.assertEqual(got, banks * 100)
        got = pct(partners, {b: 7 for b in banks}, 100_000)
        self.assertEqual(got, banks * 100)


class Adversarial(unittest.TestCase):
    def test_requests_of_the_wrong_type(self):
        for requests in ("5", "null", '""', "{}", "true"):
            text = '{"partners": {}, "mode": "round_robin", "requests": %s}' % requests
            with self.subTest(requests=requests), self.assertRaises(ValueError):
                run(text)

    def test_deeply_nested_document(self):
        with self.assertRaises(ValueError):
            run("[" * 100_000)

    def test_no_bank_is_a_full_request_ahead_of_its_share(self):
        shares = {"a": 7, "b": 5, "c": 1, "d": 0}
        got = pct(one_group("a", "b", "c", "d"), shares, 60)
        seen = dict.fromkeys(shares, 0)
        for n, bank in enumerate(got, 1):
            seen[bank] += 1
            for name, weight in shares.items():
                self.assertLess(seen[name] * 13 - n * weight, 13)
        self.assertEqual(seen["d"], 0)


if __name__ == "__main__":
    unittest.main()
