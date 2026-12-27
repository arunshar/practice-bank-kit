"""d028: a local real-time prediction system made of three HTTP services.

Run the whole system with demo data:      python3 solution.py run
Run one service per process:              python3 solution.py feature-store --port 8001
                                          python3 solution.py registry --port 8002
                                          python3 solution.py inference --port 8003 \
                                              --features-url http://127.0.0.1:8001 \
                                              --registry-url http://127.0.0.1:8002
"""

from __future__ import annotations

import argparse
import hashlib
import http.client
import json
import logging
import math
import signal
import socketserver
import threading
import time
from collections import Counter
from dataclasses import asdict, dataclass
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Callable, Mapping, NamedTuple, Optional, Sequence
from urllib.parse import quote, unquote, urlsplit

MODEL_NAME = "late-delivery"
MAX_BATCH = 100
MAX_BODY_BYTES = 1_000_000
MAX_ABS_NUMBER = 1e12
MAX_ID_LENGTH = 200

_LOG = logging.getLogger("prediction-system")
_ASCII_DIGITS = frozenset("0123456789")


# --------------------------------------------------------------------------
# Errors and input checks
# --------------------------------------------------------------------------


class NotFound(LookupError):
    """The named delivery, model, version, deployment or route does not exist."""


class Unavailable(RuntimeError):
    """A service that this call depends on cannot give a usable answer now."""


def _check_id(value: Any, what: str) -> str:
    if not isinstance(value, str) or not value or len(value) > MAX_ID_LENGTH:
        raise ValueError(f"{what} must be a string of 1 to {MAX_ID_LENGTH} characters")
    try:
        value.encode("utf-8")  # JSON can carry half of a surrogate pair.
    except UnicodeEncodeError:
        raise ValueError(f"{what} is not valid Unicode text") from None
    return value


def _check_number(value: Any, what: str) -> float:
    # bool is a subclass of int, so it needs its own check. NaN fails the comparison.
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{what} must be a number")
    if not abs(value) <= MAX_ABS_NUMBER:
        raise ValueError(f"{what} must be finite and at most {MAX_ABS_NUMBER} in size")
    return float(value)


def _check_version(value: Any) -> None:
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise ValueError("version must be a positive integer")


def _check_number_map(value: Any, what: str) -> dict[str, float]:
    if not isinstance(value, Mapping) or not value:
        raise ValueError(f"{what} must be a non-empty object")
    return {
        _check_id(name, f"a name in {what}"): _check_number(number, f"{what}[{name!r}]")
        for name, number in value.items()
    }


def _check_id_list(value: Any, what: str) -> list[str]:
    if isinstance(value, (str, bytes)) or not isinstance(value, Sequence):
        raise ValueError(f"{what} must be a list")
    return [_check_id(item, f"an item of {what}") for item in value]


# --------------------------------------------------------------------------
# Part 1: the feature store
# --------------------------------------------------------------------------


class FeatureValue(NamedTuple):
    """One feature reading and the time, in epoch seconds, that it describes."""

    value: float
    event_time: float


class FeatureStore:
    """Holds the current reading of every feature of every delivery."""

    def __init__(self) -> None:
        self._rows: dict[str, dict[str, FeatureValue]] = {}
        self._lock = threading.Lock()

    def put(
        self, delivery_id: str, features: Mapping[str, float], event_time: float
    ) -> list[str]:
        """Record readings and return the sorted names that were stored.

        A reading older than the stored one is left out. A reading with the same
        event time replaces the stored one. Bad input raises ValueError and
        changes nothing.
        """
        _check_id(delivery_id, "delivery_id")
        checked = _check_number_map(features, "features")
        event_time = _check_number(event_time, "event_time")
        stored = []
        with self._lock:
            row = self._rows.setdefault(delivery_id, {})
            for name, value in checked.items():
                current = row.get(name)
                if current is None or event_time >= current.event_time:
                    row[name] = FeatureValue(value, event_time)
                    stored.append(name)
        return sorted(stored)

    def lookup(
        self, delivery_ids: Sequence[str], names: Sequence[str]
    ) -> list[Optional[dict[str, FeatureValue]]]:
        """Return one entry per requested delivery, in the requested order.

        The entry is None for an unknown delivery. Otherwise it maps each
        requested name that has a reading to that reading.
        """
        ids = _check_id_list(delivery_ids, "delivery_ids")
        wanted = _check_id_list(names, "names")
        with self._lock:
            result: list[Optional[dict[str, FeatureValue]]] = []
            for delivery_id in ids:
                row = self._rows.get(delivery_id)
                result.append(
                    None if row is None else {n: row[n] for n in wanted if n in row}
                )
            return result


# --------------------------------------------------------------------------
# Part 2: the model and the model registry
# --------------------------------------------------------------------------


@dataclass(frozen=True)
class ModelArtifact:
    """The mock late-delivery classifier, stored as plain data.

    defaults holds the value to use when a reading is missing or too old, and it
    has the same names as weights. Invalid fields raise ValueError.
    """

    weights: Mapping[str, float]
    defaults: Mapping[str, float]
    bias: float
    threshold: float
    max_age_seconds: float

    def __post_init__(self) -> None:
        # Copies keep a stored version safe from later edits by the caller. The names
        # are sorted once here, so scoring does not sort them for every row.
        weights = _check_number_map(self.weights, "weights")
        object.__setattr__(self, "weights", dict(sorted(weights.items())))
        object.__setattr__(self, "defaults", _check_number_map(self.defaults, "defaults"))
        for name in ("bias", "threshold", "max_age_seconds"):
            object.__setattr__(self, name, _check_number(getattr(self, name), name))
        if self.weights.keys() != self.defaults.keys():
            raise ValueError("weights and defaults must have the same names")
        if not 0 <= self.threshold <= 1:
            raise ValueError("threshold must be between 0 and 1")
        if self.max_age_seconds < 0:
            raise ValueError("max_age_seconds must not be negative")

    @classmethod
    def from_dict(cls, data: Any) -> "ModelArtifact":
        """Build an artifact from a dictionary that has exactly the five fields."""
        fields = set(cls.__dataclass_fields__)
        if not isinstance(data, Mapping) or set(data) != fields:
            raise ValueError(f"a model needs exactly these fields: {sorted(fields)}")
        return cls(**data)

    def to_dict(self) -> dict[str, Any]:
        """Return the five fields as a new dictionary of plain values."""
        return asdict(self)

    def probability(self, values: Mapping[str, float]) -> float:
        """Return the probability of a late delivery, given a value for every name.

        It is 1 / (1 + e^(-s)), where s is the bias plus the weighted values.
        """
        # fsum makes the result independent of the order of the names.
        score = math.fsum(
            [self.bias, *(weight * values[name] for name, weight in self.weights.items())]
        )
        if score >= 0:
            return 1.0 / (1.0 + math.exp(-score))
        grown = math.exp(score)  # This form avoids overflow for a very negative score.
        return grown / (1.0 + grown)


@dataclass(frozen=True)
class Deployment:
    """The version that serves traffic, plus an optional trial version.

    canary_percent of the traffic buckets go to canary_version.
    """

    version: int
    canary_version: Optional[int] = None
    canary_percent: int = 0

    def __post_init__(self) -> None:
        for name in ("version", "canary_version"):
            value = getattr(self, name)
            if value is None and name == "canary_version":
                continue
            if isinstance(value, bool) or not isinstance(value, int) or value < 1:
                raise ValueError(f"{name} must be a positive integer")
        percent = self.canary_percent
        if isinstance(percent, bool) or not isinstance(percent, int) or not 0 <= percent <= 100:
            raise ValueError("canary_percent must be an integer from 0 to 100")
        if self.canary_version is None:
            if percent:
                raise ValueError("canary_percent needs a canary_version")
        elif self.canary_version == self.version:
            raise ValueError("canary_version must differ from version")


class ModelRegistry:
    """Holds the versions of each model and says which version is deployed."""

    def __init__(self) -> None:
        self._versions: dict[str, list[ModelArtifact]] = {}
        self._deployments: dict[str, Deployment] = {}
        self._lock = threading.Lock()

    def register(self, name: str, artifact: ModelArtifact) -> int:
        """Store a new version and return its number. Numbers start at 1.

        A new version is not deployed until deploy names it.
        """
        _check_id(name, "model name")
        with self._lock:
            versions = self._versions.setdefault(name, [])
            versions.append(artifact)
            return len(versions)

    def get_version(self, name: str, version: int) -> ModelArtifact:
        """Return one stored version, or raise NotFound."""
        _check_version(version)
        with self._lock:
            return self._find(name, version)

    def deploy(self, name: str, deployment: Deployment) -> None:
        """Replace the deployment of a model. An unknown version raises NotFound."""
        with self._lock:
            self._find(name, deployment.version)
            if deployment.canary_version is not None:
                self._find(name, deployment.canary_version)
            self._deployments[name] = deployment

    def get_deployment(self, name: str) -> Deployment:
        """Return the current deployment, or raise NotFound when there is none."""
        with self._lock:
            if name not in self._deployments:
                raise NotFound(f"model {name!r} has no deployment")
            return self._deployments[name]

    def _find(self, name: str, version: int) -> ModelArtifact:
        versions = self._versions.get(name, [])
        if not 1 <= version <= len(versions):  # Index -1 would return a wrong version.
            raise NotFound(f"model {name!r} has no version {version}")
        return versions[version - 1]


# --------------------------------------------------------------------------
# Part 3: inference
# --------------------------------------------------------------------------


def traffic_bucket(delivery_id: str) -> int:
    """Return the traffic bucket of a delivery, an integer from 0 to 99.

    It is the first 8 bytes of the SHA-256 digest of the UTF-8 id, read as a
    big-endian integer, modulo 100.
    """
    digest = hashlib.sha256(delivery_id.encode("utf-8")).digest()
    return int.from_bytes(digest[:8], "big") % 100


class _ModelState(NamedTuple):
    """Everything about the loaded models. It is replaced as a whole, never edited."""

    deployment: Deployment
    artifacts: dict[int, ModelArtifact]
    stale: bool
    refresh_at: float


class InferenceService:
    """Scores deliveries with the deployed model and the current features.

    features needs a lookup method like FeatureStore. registry needs get_deployment
    and get_version like ModelRegistry. now returns epoch seconds. monotonic
    returns seconds that never go backwards.
    """

    def __init__(
        self,
        features: Any,
        registry: Any,
        model_name: str = MODEL_NAME,
        refresh_seconds: float = 5.0,
        now: Callable[[], float] = time.time,
        monotonic: Callable[[], float] = time.monotonic,
    ) -> None:
        if not refresh_seconds >= 0:  # NaN fails this test too.
            raise ValueError("refresh_seconds must be 0 or more")
        self._features = features
        self._registry = registry
        self._model_name = _check_id(model_name, "model name")
        self._refresh_seconds = refresh_seconds
        self._now = now
        self._monotonic = monotonic
        self._state: Optional[_ModelState] = None
        self._refresh_lock = threading.Lock()
        self._metrics_lock = threading.Lock()
        self._counts: Counter[str] = Counter()
        self._by_version: Counter[int] = Counter()

    def predict(self, delivery_id: str) -> dict[str, Any]:
        """Return the prediction for one delivery.

        The keys are delivery_id, model_version, probability, is_late,
        defaulted_features (sorted names) and model_stale. An unknown delivery
        raises NotFound. A dependency problem raises Unavailable.
        """
        row = self.predict_batch([delivery_id])[0]
        if "error" in row:
            raise NotFound(f"delivery {delivery_id!r} is unknown")
        return row

    def predict_batch(self, delivery_ids: Sequence[str]) -> list[dict[str, Any]]:
        """Return one row per delivery, in the requested order.

        A known delivery gets the same row as predict. An unknown one gets
        {"delivery_id": id, "error": "unknown_delivery"}. The list must hold
        1 to MAX_BATCH ids, or ValueError is raised.
        """
        ids = _check_id_list(delivery_ids, "delivery_ids")
        if not 1 <= len(ids) <= MAX_BATCH:
            raise ValueError(f"a batch must hold 1 to {MAX_BATCH} deliveries")
        state = self._models()  # One state serves the whole batch.
        names = sorted({n for model in state.artifacts.values() for n in model.weights})
        try:
            rows = self._features.lookup(ids, names)
        except (NotFound, ValueError) as error:
            # Our own request was valid, so this is a fault between services.
            raise Unavailable(f"feature store rejected the lookup: {error}") from error
        now = self._now()
        result = [self._score(i, row, state, now) for i, row in zip(ids, rows, strict=True)]
        self._record(result)
        return result

    def ready(self) -> bool:
        """Return True when a model is loaded or can be loaded now."""
        try:
            self._models()
        except Unavailable:
            return False
        return True

    def metrics(self) -> dict[str, Any]:
        """Return the counts since the start.

        The keys are predictions, unknown_deliveries, defaulted_features,
        failed_refreshes and by_version (version number as text to count).
        """
        keys = ("predictions", "unknown_deliveries", "defaulted_features", "failed_refreshes")
        with self._metrics_lock:
            counts: dict[str, Any] = {key: self._counts[key] for key in keys}
            counts["by_version"] = {str(v): n for v, n in sorted(self._by_version.items())}
            return counts

    def _score(
        self,
        delivery_id: str,
        row: Optional[Mapping[str, FeatureValue]],
        state: _ModelState,
        now: float,
    ) -> dict[str, Any]:
        if row is None:
            return {"delivery_id": delivery_id, "error": "unknown_delivery"}
        deployment = state.deployment
        version = deployment.version
        if (
            deployment.canary_version is not None
            and traffic_bucket(delivery_id) < deployment.canary_percent
        ):
            version = deployment.canary_version
        model = state.artifacts[version]
        values, defaulted = {}, []
        for name in model.weights:  # already in sorted order
            reading = row.get(name)
            if reading is None or now - reading.event_time > model.max_age_seconds:
                values[name] = model.defaults[name]
                defaulted.append(name)
            else:
                values[name] = reading.value
        probability = model.probability(values)
        return {
            "delivery_id": delivery_id,
            "model_version": version,
            "probability": probability,
            "is_late": probability >= model.threshold,
            "defaulted_features": defaulted,
            "model_stale": state.stale,
        }

    def _models(self) -> _ModelState:
        """Return the loaded models, after a refresh when one is due."""
        state = self._state
        if state is not None and self._monotonic() < state.refresh_at:
            return state
        # Without a model every caller waits. With one, a single caller refreshes
        # and the others keep serving the model that they already have.
        if not self._refresh_lock.acquire(blocking=state is None):
            return state  # type: ignore[return-value]
        try:
            state = self._state
            if state is None or self._monotonic() >= state.refresh_at:
                state = self._state = self._refresh(state)
            return state
        finally:
            self._refresh_lock.release()

    def _refresh(self, old: Optional[_ModelState]) -> _ModelState:
        try:
            deployment = self._registry.get_deployment(self._model_name)
            known = old.artifacts if old else {}
            artifacts = {}
            for version in (deployment.version, deployment.canary_version):
                if version is not None:
                    # A version never changes, so a loaded one can be reused.
                    artifacts[version] = known.get(version) or self._registry.get_version(
                        self._model_name, version
                    )
            stale = False
        except (NotFound, Unavailable, ValueError) as error:
            with self._metrics_lock:
                self._counts["failed_refreshes"] += 1
            if old is None:
                raise Unavailable(f"no model is loaded: {error}") from error
            _LOG.warning("model refresh failed, so the loaded model stays: %s", error)
            deployment, artifacts, stale = old.deployment, old.artifacts, True
        return _ModelState(
            deployment, artifacts, stale, self._monotonic() + self._refresh_seconds
        )

    def _record(self, rows: list[dict[str, Any]]) -> None:
        with self._metrics_lock:
            for row in rows:
                if "error" in row:
                    self._counts["unknown_deliveries"] += 1
                else:
                    self._counts["predictions"] += 1
                    self._counts["defaulted_features"] += len(row["defaulted_features"])
                    self._by_version[row["model_version"]] += 1


# --------------------------------------------------------------------------
# HTTP server side
# --------------------------------------------------------------------------

# A route function takes (method, path segments, JSON body or None).
Routes = Callable[[str, list[str], Any], tuple[int, dict[str, Any]]]


def _need(body: Any, required: set[str], optional: frozenset[str] = frozenset()) -> dict:
    if not isinstance(body, dict):
        raise ValueError("the body must be a JSON object")
    if not required <= body.keys() <= required | optional:
        raise ValueError(f"the body needs {sorted(required)} and allows {sorted(optional)}")
    return body


def feature_store_routes(store: FeatureStore) -> Routes:
    """Return the route function of the feature store API."""

    def handle(method: str, path: list[str], body: Any) -> tuple[int, dict[str, Any]]:
        match method, path:
            case "GET", ["health"]:
                return 200, {"status": "ok"}
            case "PUT", ["features", delivery_id]:
                data = _need(body, {"event_time", "features"})
                stored = store.put(delivery_id, data["features"], data["event_time"])
                return 200, {"stored": stored}
            case "POST", ["features:lookup"]:
                data = _need(body, {"delivery_ids", "names"})
                return 200, {"rows": store.lookup(data["delivery_ids"], data["names"])}
        raise NotFound("no such route")

    return handle


def registry_routes(registry: ModelRegistry) -> Routes:
    """Return the route function of the model registry API."""

    def handle(method: str, path: list[str], body: Any) -> tuple[int, dict[str, Any]]:
        match method, path:
            case "GET", ["health"]:
                return 200, {"status": "ok"}
            case "POST", ["models", name, "versions"]:
                return 201, {"version": registry.register(name, ModelArtifact.from_dict(body))}
            case "GET", ["models", name, "versions", text]:
                # str.isdigit would also accept digits from other scripts.
                if not set(text) <= _ASCII_DIGITS or len(text) > 9:
                    raise ValueError("version must be a positive integer")
                return 200, registry.get_version(name, int(text or 0)).to_dict()
            case "PUT", ["models", name, "deployment"]:
                data = _need(body, {"version"}, frozenset({"canary_version", "canary_percent"}))
                deployment = Deployment(**data)
                registry.deploy(name, deployment)
                return 200, asdict(deployment)
            case "GET", ["models", name, "deployment"]:
                return 200, asdict(registry.get_deployment(name))
        raise NotFound("no such route")

    return handle


def inference_routes(service: InferenceService) -> Routes:
    """Return the route function of the inference API."""

    def handle(method: str, path: list[str], body: Any) -> tuple[int, dict[str, Any]]:
        match method, path:
            case "GET", ["health"]:
                return 200, {"status": "ok"}
            case "GET", ["ready"]:
                ready = service.ready()
                return (200 if ready else 503), {"ready": ready}
            case "GET", ["metrics"]:
                return 200, service.metrics()
            case "POST", ["predictions"]:
                return 200, service.predict(_need(body, {"delivery_id"})["delivery_id"])
            case "POST", ["predictions:batch"]:
                ids = _need(body, {"delivery_ids"})["delivery_ids"]
                return 200, {"predictions": service.predict_batch(ids)}
        raise NotFound("no such route")

    return handle


def _reject_constant(text: str) -> None:
    raise ValueError(f"{text} is not valid JSON")


class _Server(ThreadingHTTPServer):
    request_queue_size = 128  # The default of 5 can drop a burst of connections.
    daemon_threads = False  # server_close then waits for requests in progress.
    allow_reuse_port = False  # A second copy on the same port must fail loudly.

    def server_bind(self) -> None:
        # The parent class looks up the host name here, which can be slow.
        socketserver.TCPServer.server_bind(self)
        self.server_name, self.server_port = self.server_address[:2]


def _make_handler(routes: Routes) -> type[BaseHTTPRequestHandler]:
    class Handler(BaseHTTPRequestHandler):
        timeout = 5  # A client that sends nothing cannot hold a thread forever.

        def _serve(self) -> None:
            try:
                status, payload = self._dispatch()
            except ValueError as error:
                status, payload = 400, _error("invalid_request", error)
            except NotFound as error:
                status, payload = 404, _error("not_found", error)
            except Unavailable as error:
                status, payload = 503, _error("unavailable", error)
            except OSError:
                raise  # The connection itself failed, so nobody can read a reply.
            except Exception:  # One bad request must not stop the service.
                _LOG.exception("unexpected error")
                status, payload = 500, _error("internal", "unexpected error")
            data = json.dumps(payload, allow_nan=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def _dispatch(self) -> tuple[int, dict[str, Any]]:
            text = self.headers.get("Content-Length", "0")
            if not text or not set(text) <= _ASCII_DIGITS or len(text) > 12:
                raise ValueError("Content-Length must be a non-negative integer")
            if int(text) > MAX_BODY_BYTES:
                return 413, _error("too_large", f"the limit is {MAX_BODY_BYTES} bytes")
            raw = self.rfile.read(int(text))
            try:
                body = json.loads(raw, parse_constant=_reject_constant) if raw else None
            except RecursionError:
                raise ValueError("the body is nested too deeply") from None
            # Split before decoding, so an encoded slash stays inside its segment.
            # Bytes that are not UTF-8 raise here. The default would turn them all into
            # one replacement character, and different ids would share a row.
            segments = urlsplit(self.path).path.split("/")[1:]
            path = [unquote(part, errors="strict") for part in segments]
            return routes(self.command, path, body)

        do_GET = do_POST = do_PUT = do_PATCH = do_DELETE = _serve

        def log_message(self, format: str, *args: Any) -> None:
            _LOG.info("%s " + format, self.address_string(), *args)

    return Handler


def _error(code: str, message: object) -> dict[str, Any]:
    return {"error": {"code": code, "message": str(message)}}


class RunningService:
    """One HTTP service on 127.0.0.1. Port 0 asks the system for a free port.

    The service answers requests as soon as the constructor returns. url holds
    its base address. stop lets requests in progress finish and frees the port.
    """

    def __init__(self, routes: Routes, port: int = 0) -> None:
        self._server = _Server(("127.0.0.1", port), _make_handler(routes))
        self.url = f"http://127.0.0.1:{self._server.server_address[1]}"
        self._thread = threading.Thread(
            target=self._server.serve_forever, kwargs={"poll_interval": 0.02}, daemon=True
        )
        self._thread.start()

    def stop(self) -> None:
        """Stop the service. A second call does nothing."""
        if self._thread.is_alive():
            self._server.shutdown()
            self._thread.join()
            self._server.server_close()

    def __enter__(self) -> "RunningService":
        return self

    def __exit__(self, *unused: object) -> None:
        self.stop()


# --------------------------------------------------------------------------
# HTTP client side
# --------------------------------------------------------------------------


def call_json(
    method: str, url: str, body: Any = None, timeout: float = 1.0
) -> tuple[int, Any]:
    """Send one JSON request and return (status, decoded JSON body).

    Any status is returned as it is. Unavailable is raised when no complete JSON
    answer arrives. timeout limits each network step, in seconds.
    """
    parts = urlsplit(url)
    # http.client ignores proxy settings, which must not apply to local calls.
    connection = http.client.HTTPConnection(parts.hostname, parts.port, timeout=timeout)
    try:
        data = None if body is None else json.dumps(body).encode("utf-8")
        connection.request(method, parts.path, data, {"Content-Type": "application/json"})
        response = connection.getresponse()
        return response.status, json.loads(response.read())
    except (OSError, http.client.HTTPException, ValueError) as error:
        raise Unavailable(f"{method} {url} failed: {error}") from error
    finally:
        connection.close()


class _Reader:
    """Shared rules for the read calls of the inference service."""

    def __init__(self, base_url: str, timeout: float = 0.5, attempts: int = 2) -> None:
        if attempts < 1:
            raise ValueError("attempts must be at least 1")
        self._base_url = base_url.rstrip("/")
        self._timeout = timeout
        self._attempts = attempts

    def read(self, method: str, path: str, body: Any = None) -> Any:
        """Repeat only failures that may pass. Every call here only reads."""
        failure = "no attempt was made"
        for _ in range(self._attempts):
            try:
                status, answer = call_json(method, self._base_url + path, body, self._timeout)
            except Unavailable as error:
                failure = str(error)
                continue
            if status == 200:
                return answer
            if status == 404:
                raise NotFound(f"{path} was not found")
            if status < 500:
                raise ValueError(f"{path} answered with status {status}")
            failure = f"{path} answered with status {status}"
        raise Unavailable(failure)


def _reading(pair: Any) -> FeatureValue:
    value, event_time = pair
    return FeatureValue(_check_number(value, "value"), _check_number(event_time, "event_time"))


class FeatureStoreClient:
    """Offers FeatureStore.lookup over HTTP.

    A failed connection, a timeout or a 5xx answer is tried again, up to attempts
    calls in total. Then Unavailable is raised.
    """

    def __init__(self, base_url: str, timeout: float = 0.5, attempts: int = 2) -> None:
        self._reader = _Reader(base_url, timeout, attempts)

    def lookup(
        self, delivery_ids: Sequence[str], names: Sequence[str]
    ) -> list[Optional[dict[str, FeatureValue]]]:
        """Return the same result as FeatureStore.lookup."""
        body = {"delivery_ids": list(delivery_ids), "names": list(names)}
        answer = self._reader.read("POST", "/features:lookup", body)
        try:
            rows = [
                None if row is None else {n: _reading(pair) for n, pair in row.items()}
                for row in answer["rows"]
            ]
        except (KeyError, TypeError, AttributeError, ValueError) as error:
            raise Unavailable("the feature store sent an unknown format") from error
        if len(rows) != len(delivery_ids):
            raise Unavailable("the feature store sent the wrong number of rows")
        return rows


class ModelRegistryClient:
    """Offers the two read methods of ModelRegistry over HTTP.

    A failed connection, a timeout or a 5xx answer is tried again, up to attempts
    calls in total. Then Unavailable is raised.
    """

    def __init__(self, base_url: str, timeout: float = 0.5, attempts: int = 2) -> None:
        self._reader = _Reader(base_url, timeout, attempts)

    def get_deployment(self, name: str) -> Deployment:
        """Return the same result as ModelRegistry.get_deployment."""
        answer = self._reader.read("GET", f"/models/{quote(name, safe='')}/deployment")
        try:
            return Deployment(**answer)
        except TypeError as error:
            raise Unavailable("the registry sent an unknown format") from error

    def get_version(self, name: str, version: int) -> ModelArtifact:
        """Return the same result as ModelRegistry.get_version."""
        path = f"/models/{quote(name, safe='')}/versions/{version}"
        return ModelArtifact.from_dict(self._reader.read("GET", path))


# --------------------------------------------------------------------------
# The whole system, and the command line
# --------------------------------------------------------------------------


class LocalSystem:
    """Starts the three services on three ports of this machine.

    The attributes features, registry and inference are RunningService objects.
    The inference service reaches the other two only over HTTP.
    """

    def __init__(self, ports: Sequence[int] = (0, 0, 0), refresh_seconds: float = 5.0) -> None:
        started: list[RunningService] = []
        try:
            started.append(RunningService(feature_store_routes(FeatureStore()), ports[0]))
            started.append(RunningService(registry_routes(ModelRegistry()), ports[1]))
            service = InferenceService(
                FeatureStoreClient(started[0].url),
                ModelRegistryClient(started[1].url),
                refresh_seconds=refresh_seconds,
            )
            started.append(RunningService(inference_routes(service), ports[2]))
        except BaseException:
            for running in started:
                running.stop()
            raise
        self.features, self.registry, self.inference = started

    def stop(self) -> None:
        """Stop the three services, starting with the one that calls the others."""
        for running in (self.inference, self.registry, self.features):
            running.stop()

    def __enter__(self) -> "LocalSystem":
        return self

    def __exit__(self, *unused: object) -> None:
        self.stop()


def _load_demo(system: LocalSystem) -> None:
    model = {
        "weights": {"prep_minutes": 0.1, "distance_km": 0.2},
        "defaults": {"prep_minutes": 15, "distance_km": 4},
        "bias": -3,
        "threshold": 0.5,
        "max_age_seconds": 3600,
    }
    base = f"{system.registry.url}/models/{MODEL_NAME}"
    call_json("POST", base + "/versions", model)
    call_json("PUT", base + "/deployment", {"version": 1})
    for delivery_id, prep in (("d1", 20), ("d2", 10)):
        features = {"prep_minutes": prep, "distance_km": 5}
        body = {"event_time": time.time(), "features": features}
        call_json("PUT", f"{system.features.url}/features/{delivery_id}", body)


def main(argv: Optional[Sequence[str]] = None) -> None:
    """Run the command line until SIGINT or SIGTERM arrives."""
    parser = argparse.ArgumentParser(description="Local real-time prediction system")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("run", help="all three services on ports 8001 to 8003 with demo data")
    for name in ("feature-store", "registry", "inference"):
        command = commands.add_parser(name)
        command.add_argument("--port", type=int, default=0)
        if name == "inference":
            command.add_argument("--features-url", required=True)
            command.add_argument("--registry-url", required=True)
            command.add_argument("--refresh-seconds", type=float, default=5.0)
    options = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO)

    # Install the handlers first, so an early signal still stops the service cleanly.
    finished = threading.Event()
    for number in (signal.SIGINT, signal.SIGTERM):
        signal.signal(number, lambda *unused: finished.set())

    running: Any
    if options.command == "run":
        running = LocalSystem(ports=(8001, 8002, 8003))
        _load_demo(running)
        print(f"listening {running.inference.url}", flush=True)
        print(
            f"try: curl -s {running.inference.url}/predictions "
            """-d '{"delivery_id": "d1"}'""",
            flush=True,
        )
    else:
        if options.command == "feature-store":
            routes = feature_store_routes(FeatureStore())
        elif options.command == "registry":
            routes = registry_routes(ModelRegistry())
        else:
            routes = inference_routes(
                InferenceService(
                    FeatureStoreClient(options.features_url),
                    ModelRegistryClient(options.registry_url),
                    refresh_seconds=options.refresh_seconds,
                )
            )
        running = RunningService(routes, options.port)
        print(f"listening {running.url}", flush=True)
    finished.wait()
    running.stop()


if __name__ == "__main__":
    main()
