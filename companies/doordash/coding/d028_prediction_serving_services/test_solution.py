"""Tests for d028. Network tests use only 127.0.0.1 and free ports."""

import hashlib
import http.client
import logging
import math
import os
import random
import signal
import subprocess
import sys
import threading
import time
import unittest
from urllib.parse import urlsplit

import solution as solution_module
from solution import (
    MAX_BATCH,
    MAX_BODY_BYTES,
    MODEL_NAME,
    Deployment,
    FeatureStore,
    FeatureStoreClient,
    FeatureValue,
    InferenceService,
    LocalSystem,
    ModelArtifact,
    ModelRegistry,
    ModelRegistryClient,
    NotFound,
    RunningService,
    Unavailable,
    call_json,
    feature_store_routes,
    inference_routes,
    registry_routes,
    traffic_bucket,
)

NOW = 10_000.0


def setUpModule():
    logging.disable(logging.CRITICAL)


def tearDownModule():
    logging.disable(logging.NOTSET)


def model_dict(**changes):
    data = {
        "weights": {"prep_minutes": 0.1, "distance_km": 0.2},
        "defaults": {"prep_minutes": 15, "distance_km": 4},
        "bias": -3,
        "threshold": 0.5,
        "max_age_seconds": 600,
    }
    data.update(changes)
    return data


def model(**changes):
    return ModelArtifact(**model_dict(**changes))


def slow_bucket(delivery_id):
    digest = hashlib.sha256(delivery_id.encode("utf-8")).hexdigest()
    return int(digest[:16], 16) % 100


class Clock:
    def __init__(self, value=0.0):
        self.value = value

    def __call__(self):
        return self.value


class FlakyRegistry:
    """Wraps a registry, counts calls and fails on demand."""

    def __init__(self, inner):
        self.inner = inner
        self.failure = None
        self.version_failure = None
        self.deployment_calls = 0
        self.version_calls = 0

    def get_deployment(self, name):
        self.deployment_calls += 1
        if self.failure:
            raise self.failure
        return self.inner.get_deployment(name)

    def get_version(self, name, version):
        self.version_calls += 1
        if self.version_failure:
            raise self.version_failure
        return self.inner.get_version(name, version)


class FeatureStoreTest(unittest.TestCase):
    def setUp(self):
        self.store = FeatureStore()

    def test_newer_tie_and_older_event_times(self):
        self.assertEqual(self.store.put("d1", {"b": 1, "a": 2}, 100), ["a", "b"])
        self.assertEqual(self.store.put("d1", {"a": 3}, 100), ["a"])  # a tie replaces
        self.assertEqual(self.store.put("d1", {"a": 9, "c": 5}, 99), ["c"])
        self.assertEqual(
            self.store.lookup(["d1"], ["a", "b", "c"]),
            [{"a": FeatureValue(3, 100), "b": FeatureValue(1, 100), "c": FeatureValue(5, 99)}],
        )

    def test_lookup_order_repeats_unknown_and_missing(self):
        self.store.put("d1", {"a": 1}, 1)
        self.store.put("d2", {"b": 2}, 1)
        self.assertEqual(
            self.store.lookup(["d2", "nope", "d1", "d2"], ["b"]),
            [{"b": (2, 1)}, None, {}, {"b": (2, 1)}],
        )
        self.assertEqual(self.store.lookup([], ["a"]), [])

    def test_bad_input_changes_nothing(self):
        bad = [
            ("", {"a": 1}, 1),
            (7, {"a": 1}, 1),
            ("\ud800", {"a": 1}, 1),
            ("x" * 201, {"a": 1}, 1),
            ("d", {}, 1),
            ("d", [1], 1),
            ("d", {"": 1}, 1),
            ("d", {"ok": 1, "a": True}, 1),
            ("d", {"ok": 1, "a": "1"}, 1),
            ("d", {"ok": 1, "a": math.nan}, 1),
            ("d", {"ok": 1, "a": math.inf}, 1),
            ("d", {"ok": 1, "a": 10**400}, 1),
            ("d", {"a": 1}, math.nan),
            ("d", {"a": 1}, None),
        ]
        for delivery_id, features, event_time in bad:
            with self.subTest(delivery_id=delivery_id[:5] if isinstance(delivery_id, str) else 7):
                with self.assertRaises(ValueError):
                    self.store.put(delivery_id, features, event_time)
        self.assertEqual(self.store.lookup(["d"], ["ok", "a"]), [None])
        with self.assertRaises(ValueError):
            self.store.lookup("d1", ["a"])  # one string is not a list of ids

    def test_random_writes_match_a_full_replay(self):
        rng = random.Random(28)
        for _ in range(60):
            store, log = FeatureStore(), []
            for _ in range(rng.randint(0, 40)):
                write = (
                    rng.choice("xyz"),
                    {n: rng.randint(-5, 5) for n in rng.sample("abc", rng.randint(1, 3))},
                    rng.randint(0, 6),
                )
                store.put(*write)
                log.append(write)
            ids, names = ["z", "x", "y"], ["c", "a"]
            expected = []
            for delivery_id in ids:
                mine = [w for w in log if w[0] == delivery_id]
                row = {}
                for name in names:
                    # The winner has the largest time, and then the latest arrival.
                    options = [(t, i, f[name]) for i, (_, f, t) in enumerate(mine) if name in f]
                    if options:
                        best = max(options)
                        row[name] = (best[2], best[0])
                expected.append(row if mine else None)
            self.assertEqual(store.lookup(ids, names), expected)


class ModelTest(unittest.TestCase):
    def test_probability(self):
        m = model()
        self.assertEqual(m.probability({"prep_minutes": 20, "distance_km": 5}), 0.5)
        self.assertAlmostEqual(
            m.probability({"prep_minutes": 10, "distance_km": 5}), 0.2689414213699951
        )

    def test_extreme_scores_do_not_overflow(self):
        m = model(weights={"a": 1e12}, defaults={"a": 0})
        self.assertEqual(m.probability({"a": 1e12}), 1.0)
        self.assertEqual(m.probability({"a": -1e12}), 0.0)

    def test_validation(self):
        bad = [
            {"weights": {}},
            {"weights": {"prep_minutes": 1}},
            {"weights": {"prep_minutes": "1", "distance_km": 1}},
            {"bias": math.nan},
            {"bias": True},
            {"threshold": 1.01},
            {"threshold": -0.01},
            {"max_age_seconds": -1},
        ]
        for change in bad:
            with self.subTest(change=change), self.assertRaises(ValueError):
                model(**change)
        for data in (None, [], {}, model_dict(extra=1)):
            with self.subTest(data=data), self.assertRaises(ValueError):
                ModelArtifact.from_dict(data)
        for threshold in (0, 1):
            self.assertEqual(model(threshold=threshold).threshold, threshold)

    def test_round_trip_and_copy(self):
        weights = {"a": 1.0}
        m = ModelArtifact(weights, {"a": 0.0}, 0.0, 0.5, 1.0)
        weights["a"] = 99.0
        m.to_dict()["weights"]["a"] = 98.0
        self.assertEqual(m.weights["a"], 1.0)
        self.assertEqual(ModelArtifact.from_dict(m.to_dict()), m)


class RegistryTest(unittest.TestCase):
    def setUp(self):
        self.registry = ModelRegistry()

    def test_versions_are_numbered_per_model(self):
        self.assertEqual(self.registry.register("m", model(bias=1)), 1)
        self.assertEqual(self.registry.register("m", model(bias=2)), 2)
        self.assertEqual(self.registry.register("other", model(bias=3)), 1)
        self.assertEqual(self.registry.get_version("m", 1).bias, 1)
        self.assertEqual(self.registry.get_version("m", 2).bias, 2)

    def test_bad_versions(self):
        self.registry.register("m", model())
        for version in (0, -1, True, "1", 1.0, None):
            with self.subTest(version=version), self.assertRaises(ValueError):
                self.registry.get_version("m", version)
        for name, version in (("m", 2), ("none", 1)):
            with self.assertRaises(NotFound):
                self.registry.get_version(name, version)

    def test_deploy_is_explicit_and_checked(self):
        self.registry.register("m", model())
        with self.assertRaises(NotFound):
            self.registry.get_deployment("m")
        self.registry.deploy("m", Deployment(1))
        for bad in (Deployment(2), Deployment(1, 2, 10)):
            with self.assertRaises(NotFound):
                self.registry.deploy("m", bad)
        self.assertEqual(self.registry.get_deployment("m"), Deployment(1))

    def test_deployment_validation(self):
        for args in ((0,), (-1,), (True,), (1, 1, 5), (1, 0, 5), (1, 2, 101), (1, 2, -1),
                     (1, 2, 5.0), (1, 2, True), (1, None, 5)):
            with self.subTest(args=args), self.assertRaises(ValueError):
                Deployment(*args)

    def test_parallel_registration_gives_unique_numbers(self):
        got = []

        def work():
            for _ in range(50):
                got.append(self.registry.register("m", model()))

        threads = [threading.Thread(target=work) for _ in range(8)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.assertEqual(sorted(got), list(range(1, 401)))


class InferenceTest(unittest.TestCase):
    """Uses the store and the registry in memory, with clocks set by hand."""

    def setUp(self):
        self.store = FeatureStore()
        self.inner = ModelRegistry()
        self.registry = FlakyRegistry(self.inner)
        self.ticks = Clock()
        self.service = InferenceService(
            self.store, self.registry, refresh_seconds=5, now=lambda: NOW, monotonic=self.ticks
        )

    def deploy(self, *deployment, **changes):
        version = self.inner.register(MODEL_NAME, model(**changes))
        self.inner.deploy(MODEL_NAME, Deployment(*(deployment or (version,))))

    def test_probability_equal_to_threshold_is_late(self):
        self.deploy()
        self.store.put("d1", {"prep_minutes": 20, "distance_km": 5}, NOW)
        self.assertEqual(
            self.service.predict("d1"),
            {
                "delivery_id": "d1",
                "model_version": 1,
                "probability": 0.5,
                "is_late": True,
                "defaulted_features": [],
                "model_stale": False,
            },
        )

    def test_missing_feature_uses_its_default(self):
        self.deploy()
        self.store.put("d3", {"prep_minutes": 20}, NOW)
        row = self.service.predict("d3")
        self.assertAlmostEqual(row["probability"], 0.4501660026875221)
        self.assertFalse(row["is_late"])
        self.assertEqual(row["defaulted_features"], ["distance_km"])

    def test_age_limit_is_inclusive(self):
        self.deploy()
        self.store.put("d", {"prep_minutes": 50}, NOW - 600)
        self.store.put("d", {"distance_km": 50}, NOW - 600.5)
        self.assertEqual(self.service.predict("d")["defaulted_features"], ["distance_km"])
        self.store.put("future", {"prep_minutes": 1, "distance_km": 1}, NOW + 99)
        self.assertEqual(self.service.predict("future")["defaulted_features"], [])

    def test_unknown_delivery(self):
        self.deploy()
        with self.assertRaises(NotFound):
            self.service.predict("nope")
        self.assertEqual(
            self.service.predict_batch(["nope"]),
            [{"delivery_id": "nope", "error": "unknown_delivery"}],
        )

    def test_batch_limits_order_and_repeats(self):
        self.deploy()
        self.store.put("a", {"prep_minutes": 1}, NOW)
        self.store.put("b", {"prep_minutes": 2}, NOW)
        rows = self.service.predict_batch(["b", "nope", "a", "b"])
        self.assertEqual([r["delivery_id"] for r in rows], ["b", "nope", "a", "b"])
        self.assertEqual(rows[0], rows[3])
        self.assertEqual(rows[2], self.service.predict("a"))
        self.assertEqual(len(self.service.predict_batch(["a"] * MAX_BATCH)), MAX_BATCH)
        for bad in ([], ["a"] * (MAX_BATCH + 1), "a", None, [1], [""]):
            with self.assertRaises(ValueError):
                self.service.predict_batch(bad)

    def test_a_new_version_appears_when_the_refresh_is_due(self):
        self.deploy()
        self.store.put("d", {"prep_minutes": 1}, NOW)
        self.assertEqual(self.service.predict("d")["model_version"], 1)
        self.deploy()
        self.ticks.value = 4.99
        self.assertEqual(self.service.predict("d")["model_version"], 1)
        self.assertEqual(self.registry.deployment_calls, 1)
        self.ticks.value = 5
        self.assertEqual(self.service.predict("d")["model_version"], 2)
        self.inner.deploy(MODEL_NAME, Deployment(1))  # rollback
        self.ticks.value = 10
        self.assertEqual(self.service.predict("d")["model_version"], 1)

    def test_a_loaded_version_is_not_fetched_again(self):
        self.deploy()
        for tick in (0, 5, 10):
            self.ticks.value = tick
            self.assertTrue(self.service.ready())
        self.assertEqual(self.registry.deployment_calls, 3)
        self.assertEqual(self.registry.version_calls, 1)

    def test_registry_outage_keeps_the_loaded_model(self):
        self.deploy()
        self.store.put("d", {"prep_minutes": 1}, NOW)
        before = self.service.predict("d")
        self.registry.failure = Unavailable("down")
        self.ticks.value = 5
        self.assertEqual(self.service.predict("d"), {**before, "model_stale": True})
        self.ticks.value = 9  # The next attempt waits for the next refresh time.
        self.assertTrue(self.service.predict("d")["model_stale"])
        self.assertEqual(self.registry.deployment_calls, 2)
        self.registry.failure = None
        self.ticks.value = 10
        self.assertEqual(self.service.predict("d"), before)
        self.assertEqual(self.service.metrics()["failed_refreshes"], 1)

    def test_a_half_loaded_deployment_is_never_used(self):
        self.deploy()
        self.store.put("d", {"prep_minutes": 1}, NOW)
        self.service.predict("d")
        self.deploy()
        for failure in (Unavailable("down"), NotFound("gone"), ValueError("bad model")):
            self.registry.version_failure = failure
            self.ticks.value += 5
            row = self.service.predict("d")
            self.assertEqual((row["model_version"], row["model_stale"]), (1, True))

    def test_no_model_yet(self):
        self.store.put("d", {"prep_minutes": 1}, NOW)
        self.assertFalse(self.service.ready())
        with self.assertRaises(Unavailable):
            self.service.predict("d")
        self.deploy()  # The first load has no waiting time.
        self.assertTrue(self.service.ready())
        self.assertEqual(self.service.predict("d")["model_version"], 1)

    def test_feature_store_faults_become_unavailable(self):
        self.deploy()

        class Broken:
            def __init__(self, error):
                self.error = error

            def lookup(self, ids, names):
                raise self.error

        for error in (Unavailable("x"), NotFound("x"), ValueError("x")):
            service = InferenceService(Broken(error), self.inner)
            with self.assertRaises(Unavailable):
                service.predict("d")

    def test_bucket_rule(self):
        ids = [f"d{i}" for i in range(500)] + ["\u00e9"]
        self.assertEqual([traffic_bucket(i) for i in ids], [slow_bucket(i) for i in ids])

    def test_canary_split(self):
        ids = [f"d{i}" for i in range(MAX_BATCH)]
        for i in ids:
            self.store.put(i, {"prep_minutes": 1, "rain": 1}, NOW)
        self.deploy()
        # The trial version reads a feature that the main version does not know.
        self.inner.register(MODEL_NAME, model(weights={"rain": 9}, defaults={"rain": 0}))
        # Take a real bucket as the edge, so both sides of the limit are covered.
        edge = slow_bucket("d0")
        for percent in (0, edge, edge + 1, 100):
            self.inner.deploy(MODEL_NAME, Deployment(1, 2, percent))
            self.ticks.value += 5
            rows = self.service.predict_batch(ids)
            self.assertEqual(
                [r["model_version"] for r in rows],
                [2 if slow_bucket(i) < percent else 1 for i in ids],
            )
            for row in rows:
                expected = [] if row["model_version"] == 2 else ["distance_km"]
                self.assertEqual(row["defaulted_features"], expected)

    def test_metrics(self):
        self.deploy()
        self.store.put("a", {"prep_minutes": 1}, NOW)
        self.service.predict_batch(["a", "nope", "a"])
        self.assertEqual(
            self.service.metrics(),
            {
                "predictions": 2,
                "unknown_deliveries": 1,
                "defaulted_features": 2,
                "failed_refreshes": 0,
                "by_version": {"1": 2},
            },
        )

    def test_a_slow_refresh_does_not_block_other_requests(self):
        self.deploy()
        self.store.put("d", {"prep_minutes": 1}, NOW)
        self.service.predict("d")
        entered, release = threading.Event(), threading.Event()
        real = self.inner.get_deployment

        def slow(name):
            entered.set()
            release.wait(5)
            return real(name)

        self.registry.get_deployment = slow
        self.ticks.value = 5
        refresher = threading.Thread(target=self.service.predict, args=("d",))
        refresher.start()
        self.assertTrue(entered.wait(5))
        done = threading.Event()
        other = threading.Thread(target=lambda: (self.service.predict("d"), done.set()))
        other.start()
        finished_early = done.wait(2)
        release.set()
        refresher.join()
        other.join()
        self.assertTrue(finished_early)

    def test_bad_refresh_time_is_rejected(self):
        for seconds in (-1, math.nan):
            with self.subTest(seconds=seconds), self.assertRaises(ValueError):
                InferenceService(self.store, self.registry, refresh_seconds=seconds)

    def test_defaulted_names_are_sorted_for_any_model_order(self):
        names = ["m", "z", "a", "k"]
        self.deploy(weights={n: 1 for n in names}, defaults={n: 0 for n in names})
        self.store.put("d", {"other": 1}, NOW)
        self.assertEqual(self.service.predict("d")["defaulted_features"], sorted(names))

    def test_threshold_ends_and_zero_age_limit(self):
        # A threshold of 0 marks everything late, even when the probability is 0.
        self.deploy(threshold=0, bias=-1e6, max_age_seconds=0)
        self.store.put("d", {"prep_minutes": 1}, NOW)
        self.store.put("d", {"distance_km": 1}, NOW - 0.001)
        row = self.service.predict("d")
        self.assertEqual((row["probability"], row["is_late"]), (0.0, True))
        self.assertEqual(row["defaulted_features"], ["distance_km"])


class HttpTest(unittest.TestCase):
    """Runs the three services on real ports."""

    def setUp(self):
        self.system = LocalSystem(refresh_seconds=0)
        self.addCleanup(self.system.stop)
        self.models = f"{self.system.registry.url}/models/{MODEL_NAME}"

    def put_features(self, path_id, features, event_time=None):
        body = {"features": features, "event_time": time.time() if event_time is None else event_time}
        return call_json("PUT", f"{self.system.features.url}/features/{path_id}", body)

    def predict(self, delivery_id):
        return call_json(
            "POST", self.system.inference.url + "/predictions", {"delivery_id": delivery_id}
        )

    def deploy(self, **changes):
        status, answer = call_json("POST", self.models + "/versions", model_dict(**changes))
        self.assertEqual(status, 201)
        status, _ = call_json("PUT", self.models + "/deployment", answer)
        self.assertEqual(status, 200)
        return answer["version"]

    def test_examples_from_the_question(self):
        self.assertEqual(self.deploy(), 1)
        self.assertEqual(
            self.put_features("d1", {"prep_minutes": 20, "distance_km": 5}),
            (200, {"stored": ["distance_km", "prep_minutes"]}),
        )
        self.put_features("d2", {"prep_minutes": 10, "distance_km": 5})
        self.put_features("d3", {"prep_minutes": 20})
        status, row = self.predict("d1")
        self.assertEqual((status, row["probability"], row["is_late"]), (200, 0.5, True))
        status, row = self.predict("d2")
        self.assertAlmostEqual(row["probability"], 0.2689414213699951)
        self.assertFalse(row["is_late"])
        status, row = self.predict("d3")
        self.assertAlmostEqual(row["probability"], 0.4501660026875221)
        self.assertEqual(row["defaulted_features"], ["distance_km"])
        status, answer = self.predict("d9")
        self.assertEqual((status, answer["error"]["code"]), (404, "not_found"))

    def test_deploy_rollback_and_reads(self):
        self.deploy()
        self.deploy(bias=0)
        self.put_features("d", {"prep_minutes": 1})
        self.assertEqual(self.predict("d")[1]["model_version"], 2)
        call_json("PUT", self.models + "/deployment", {"version": 1})
        self.assertEqual(self.predict("d")[1]["model_version"], 1)
        self.assertEqual(
            call_json("GET", self.models + "/deployment"),
            (200, {"version": 1, "canary_version": None, "canary_percent": 0}),
        )
        self.assertEqual(call_json("GET", self.models + "/versions/2")[1]["bias"], 0)

    def test_outages(self):
        self.deploy()
        self.put_features("d", {"prep_minutes": 1})
        self.assertEqual(self.predict("d")[0], 200)
        self.system.registry.stop()
        status, row = self.predict("d")
        self.assertEqual((status, row["model_stale"]), (200, True))
        self.system.features.stop()
        status, answer = self.predict("d")
        self.assertEqual((status, answer["error"]["code"]), (503, "unavailable"))
        self.assertEqual(
            call_json("GET", self.system.inference.url + "/health"), (200, {"status": "ok"})
        )

    def test_readiness(self):
        url = self.system.inference.url + "/ready"
        self.assertEqual(call_json("GET", url), (503, {"ready": False}))
        self.deploy()
        self.assertEqual(call_json("GET", url), (200, {"ready": True}))

    def test_ids_with_special_characters(self):
        self.deploy()
        self.assertEqual(self.put_features("a%2Fb%20%C3%A9", {"prep_minutes": 1})[0], 200)
        self.assertEqual(self.predict("a/b \u00e9")[0], 200)

    def test_bytes_that_are_not_utf8_do_not_merge_ids(self):
        for path_id in ("%FF", "%FE", "%ED%A0%80"):
            with self.subTest(path_id=path_id):
                status, answer = self.put_features(path_id, {"prep_minutes": 1})
                self.assertEqual((status, answer["error"]["code"]), (400, "invalid_request"))
        self.deploy()
        self.assertEqual(self.predict("\ufffd")[0], 404)

    def test_bad_requests_leave_the_services_up(self):
        features, registry, inference = (
            self.system.features.url, self.system.registry.url, self.system.inference.url,
        )
        cases = [
            ("PUT", features + "/features/d", None, 400),
            ("PUT", features + "/features/d", [], 400),
            ("PUT", features + "/features/d", {"features": {"a": 1}}, 400),
            ("PUT", features + "/features/", {"features": {"a": 1}, "event_time": 1}, 400),
            ("PUT", features + "/features/d", {"features": {"a": math.nan}, "event_time": 1}, 400),
            ("GET", features + "/features/d", None, 404),
            ("DELETE", features + "/features/d", None, 404),
            ("PATCH", features + "/features/d", {}, 404),
            ("POST", self.models + "/versions", {"bias": 1}, 400),
            ("PUT", self.models + "/deployment", {"version": 1}, 404),
            ("PUT", self.models + "/deployment", {"version": 0}, 400),
            ("PUT", self.models + "/deployment", {"version": 1, "extra": 1}, 400),
            ("GET", self.models + "/versions/-1", None, 400),
            ("GET", self.models + "/versions/0", None, 400),
            ("GET", self.models + "/versions/", None, 400),
            ("GET", self.models + "/versions/%C2%B2", None, 400),  # superscript two
            ("GET", self.models + "/versions/7", None, 404),
            ("POST", inference + "/predictions", {"delivery_id": 5}, 400),
            ("POST", inference + "/predictions", {"delivery_id": "\ud800"}, 400),
            ("POST", inference + "/predictions", {}, 400),
            ("POST", inference + "/predictions:batch", {"delivery_ids": []}, 400),
            ("GET", inference + "/", None, 404),
        ]
        for method, url, body, expected in cases:
            with self.subTest(method=method, url=urlsplit(url).path, body=body):
                status, answer = call_json(method, url, body)
                self.assertEqual(status, expected)
                self.assertIn("error", answer)
        for url in (features, registry, inference):
            self.assertEqual(call_json("GET", url + "/health")[0], 200)

    def raw_status(self, headers, body=b""):
        parts = urlsplit(self.system.inference.url)
        connection = http.client.HTTPConnection(parts.hostname, parts.port, timeout=5)
        try:
            connection.putrequest("POST", "/predictions")
            for name, value in headers:
                connection.putheader(name, value)
            connection.endheaders(body)
            return connection.getresponse().status
        finally:
            connection.close()

    def test_raw_bodies(self):
        self.assertEqual(self.raw_status([("Content-Length", str(MAX_BODY_BYTES + 1))]), 413)
        self.assertEqual(self.raw_status([("Content-Length", "-5")]), 400)
        self.assertEqual(self.raw_status([("Content-Length", "9")], b"not json!"), 400)
        self.assertEqual(self.raw_status([("Content-Length", "2")], b"\xff\xfe"), 400)
        deep = b"[" * 200_000
        self.assertEqual(self.raw_status([("Content-Length", str(len(deep)))], deep), 400)

    def test_parallel_requests(self):
        self.deploy()
        for i in range(8):
            self.put_features(f"d{i}", {"prep_minutes": i})
        results = []

        def work(i):
            for _ in range(10):
                status, row = self.predict(f"d{i}")
                results.append((status, row.get("delivery_id") == f"d{i}"))

        threads = [threading.Thread(target=work, args=(i,)) for i in range(8)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.assertEqual(results, [(200, True)] * 80)
        metrics = call_json("GET", self.system.inference.url + "/metrics")[1]
        self.assertEqual(metrics["predictions"], 80)

    def test_random_predictions_match_a_direct_calculation(self):
        rng = random.Random(2028)
        names = ["a", "b", "c"]
        now = time.time()
        for _ in range(8):
            versions = []
            for _ in range(2):
                chosen = rng.sample(names, rng.randint(1, 3))
                data = {
                    "weights": {n: rng.uniform(-1, 1) for n in chosen},
                    "defaults": {n: rng.uniform(-1, 1) for n in chosen},
                    "bias": rng.uniform(-1, 1),
                    "threshold": rng.random(),
                    "max_age_seconds": 1000,
                }
                versions.append((self.deploy(**data), data))
            percent = rng.randint(0, 100)
            call_json("PUT", self.models + "/deployment", {
                "version": versions[0][0],
                "canary_version": versions[1][0],
                "canary_percent": percent,
            })
            ids = [f"r{rng.randrange(10**9)}" for _ in range(12)]
            truth = {}
            for delivery_id in ids[:-1]:  # The last one stays unknown.
                truth[delivery_id] = {}
                for name in rng.sample(names, rng.randint(1, 3)):
                    value, age = rng.uniform(-9, 9), rng.choice([0, 500, 1500])
                    self.put_features(delivery_id, {name: value}, now - age)
                    truth[delivery_id][name] = (value, age)
            status, answer = call_json(
                "POST", self.system.inference.url + "/predictions:batch", {"delivery_ids": ids}
            )
            self.assertEqual(status, 200)
            for delivery_id, row in zip(ids, answer["predictions"], strict=True):
                if delivery_id not in truth:
                    self.assertEqual(row["error"], "unknown_delivery")
                    continue
                version, data = versions[1 if slow_bucket(delivery_id) < percent else 0]
                score, defaulted = data["bias"], []
                for name, weight in data["weights"].items():
                    value, age = truth[delivery_id].get(name, (0, 9999))
                    if age > 1000:
                        value = data["defaults"][name]
                        defaulted.append(name)
                    score += weight * value
                probability = 1 / (1 + math.exp(-score))
                self.assertEqual(row["model_version"], version)
                self.assertAlmostEqual(row["probability"], probability, places=12)
                self.assertEqual(row["is_late"], probability >= data["threshold"])
                self.assertEqual(row["defaulted_features"], sorted(defaulted))


class ClientTest(unittest.TestCase):
    def serve(self, answers):
        """Start a service that gives the listed answers and repeats the last one."""
        calls = []

        def routes(method, path, body):
            calls.append(path)
            answer = answers[min(len(calls), len(answers)) - 1]
            if isinstance(answer, Exception):
                raise answer
            return answer

        running = RunningService(routes)
        self.addCleanup(running.stop)
        return running.url, calls

    def test_retry_only_failures_that_may_pass(self):
        good = (200, {"rows": [None]})
        url, calls = self.serve([Unavailable("x"), good])
        self.assertEqual(FeatureStoreClient(url).lookup(["d"], ["a"]), [None])
        self.assertEqual(len(calls), 2)
        url, calls = self.serve([RuntimeError("crash")])  # becomes a 500
        with self.assertRaises(Unavailable):
            FeatureStoreClient(url, attempts=3).lookup(["d"], ["a"])
        self.assertEqual(len(calls), 3)
        for error, expected in ((NotFound("x"), NotFound), (ValueError("x"), ValueError)):
            url, calls = self.serve([error, good])
            with self.assertRaises(expected):
                FeatureStoreClient(url).lookup(["d"], ["a"])
            self.assertEqual(len(calls), 1)

    def test_wrong_formats(self):
        for answer in ({}, {"rows": []}, {"rows": [5]}, {"rows": [{"a": 1}]}, {"rows": [{"a": [1]}]},
                       {"rows": [{"a": ["1", 1]}]}, {"rows": [{"a": [1, None]}]},
                       {"rows": [{"a": [1, 2, 3]}]}, {"rows": [{"a": "12"}]}):
            url, _ = self.serve([(200, answer)])
            with self.subTest(answer=answer), self.assertRaises(Unavailable):
                FeatureStoreClient(url).lookup(["d"], ["a"])
        url, _ = self.serve([(200, {"other": 1})])
        with self.assertRaises(Unavailable):
            ModelRegistryClient(url).get_deployment("m")
        with self.assertRaises(ValueError):
            ModelRegistryClient(url).get_version("m", 1)

    def test_timeout(self):
        release = threading.Event()

        def routes(method, path, body):
            release.wait(5)
            return 200, {}

        with RunningService(routes) as running:
            try:
                with self.assertRaises(Unavailable):
                    FeatureStoreClient(running.url, timeout=0.05, attempts=1).lookup(["d"], ["a"])
            finally:
                release.set()

    def test_attempts_must_be_positive(self):
        with self.assertRaises(ValueError):
            FeatureStoreClient("http://127.0.0.1:1", attempts=0)

    def test_stop_waits_and_frees_the_port(self):
        entered, release, got = threading.Event(), threading.Event(), []

        def routes(method, path, body):
            entered.set()
            release.wait(5)
            return 200, {"done": True}

        running = RunningService(routes)
        port = urlsplit(running.url).port
        caller = threading.Thread(target=lambda: got.append(call_json("GET", running.url + "/x", timeout=5)))
        caller.start()
        self.assertTrue(entered.wait(5))
        threading.Timer(0.1, release.set).start()
        running.stop()
        self.assertTrue(release.is_set(), "stop returned before the request finished")
        running.stop()
        caller.join()
        self.assertEqual(got, [(200, {"done": True})])
        again = RunningService(feature_store_routes(FeatureStore()), port)
        with self.assertRaises(OSError):  # A used port is an error, not a silent share.
            RunningService(feature_store_routes(FeatureStore()), port)
        again.stop()


class ProcessTest(unittest.TestCase):
    def start(self, *arguments):
        process = subprocess.Popen(
            [sys.executable, os.path.abspath(solution_module.__file__), *arguments],
            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True,
        )
        self.addCleanup(process.stdout.close)
        self.addCleanup(process.wait)
        self.addCleanup(process.kill)
        line = process.stdout.readline()
        self.assertTrue(line.startswith("listening "), line)
        return process, line.split()[1]

    def test_three_separate_processes(self):
        store, store_url = self.start("feature-store")
        registry, registry_url = self.start("registry")
        inference, url = self.start(
            "inference", "--features-url", store_url, "--registry-url", registry_url,
            "--refresh-seconds", "0",
        )
        base = f"{registry_url}/models/{MODEL_NAME}"
        call_json("POST", base + "/versions", model_dict())
        call_json("PUT", base + "/deployment", {"version": 1})
        call_json("PUT", store_url + "/features/d1", {
            "event_time": time.time(), "features": {"prep_minutes": 20, "distance_km": 5},
        })
        status, row = call_json("POST", url + "/predictions", {"delivery_id": "d1"})
        self.assertEqual((status, row["probability"], row["is_late"]), (200, 0.5, True))
        registry.kill()  # A crash of one process leaves the others running.
        registry.wait()
        status, row = call_json("POST", url + "/predictions", {"delivery_id": "d1"}, timeout=5)
        self.assertEqual((status, row["model_stale"]), (200, True))
        for process in (inference, store):
            process.send_signal(signal.SIGTERM)
            self.assertEqual(process.wait(timeout=5), 0)


if __name__ == "__main__":
    unittest.main()
