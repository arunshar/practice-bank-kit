"""j002: Bikemap integration. Load a ride, call a map API, and draw the route."""

from __future__ import annotations

import csv
import http.client
import io
import json
import math
import os
import re
import time
import urllib.error
import urllib.request
from typing import Any, Callable, NamedTuple, Optional, Sequence

EARTH_RADIUS_METERS = 6_371_000.0
TILE_SIZE = 256
MAX_MERCATOR_LATITUDE = 85.05112878

_ASCII_NUMBER = re.compile(r"[+-]?([0-9]+(\.[0-9]*)?|\.[0-9]+)([eE][+-]?[0-9]+)?")
_IMAGE_SIGNATURES = (b"\x89PNG\r\n\x1a\n", b"\xff\xd8\xff")  # PNG, JPEG


class Point(NamedTuple):
    """One position in degrees. The latitude is always the first field."""

    lat: float
    lon: float


class Landmark(NamedTuple):
    """A named place."""

    name: str
    point: Point


class Nearest(NamedTuple):
    """The position of a track point in the route, and its distance in meters."""

    index: int
    meters: float


class HttpRequest(NamedTuple):
    """What a transport receives."""

    method: str
    url: str
    headers: dict[str, str]
    body: Optional[bytes]


class HttpResponse(NamedTuple):
    """What a transport returns for every HTTP status, including error statuses."""

    status: int
    body: bytes


class RouteFileError(ValueError):
    """An input file is missing, unreadable or badly formed."""


class MapApiError(Exception):
    """The map API gave no usable image. `status` is None when no reply arrived."""

    def __init__(self, message: str, status: Optional[int] = None) -> None:
        super().__init__(message)
        self.status = status


# A transport takes a request and a timeout in seconds. It raises OSError when
# no reply arrives.
Transport = Callable[[HttpRequest, float], HttpResponse]


# --------------------------------------------------------------------------
# Task 1: read the ride
# --------------------------------------------------------------------------


def make_point(lat: Any, lon: Any) -> Point:
    """Return a Point of two floats.

    Raise ValueError unless both values are finite int or float numbers (bool is
    refused), with lat in [-90, 90] and lon in [-180, 180].
    """
    for name, value, limit in (("lat", lat, 90), ("lon", lon, 180)):
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError(f"{name} must be a number, got {value!r}")
        # This single comparison also refuses NaN, both infinities and huge ints.
        if not -limit <= value <= limit:
            raise ValueError(f"{name} is outside [-{limit}, {limit}]")
    return Point(float(lat), float(lon))


def _point_from_pair(pair: Any, order: str) -> Point:
    if not isinstance(pair, list) or len(pair) < 2:
        raise ValueError("a coordinate must be a list of at least two numbers")
    first, second = pair[0], pair[1]  # GeoJSON allows a third value, altitude
    return make_point(second, first) if order == "lonlat" else make_point(first, second)


def _read_json(path: str) -> Any:
    try:
        with open(path, encoding="utf-8") as handle:
            return json.load(handle)
    except OSError as error:
        raise RouteFileError(f"cannot read {path}: {error}") from error
    except (ValueError, RecursionError) as error:  # bad JSON or bad UTF-8
        raise RouteFileError(f"{path} is not valid JSON: {error}") from error


def load_route(path: str, order: str = "lonlat") -> list[Point]:
    """Return every track point of a JSON file, in file order.

    Two layouts are accepted. A FeatureCollection holds the track at
    features[0].geometry.coordinates, its type must be LineString, and its pairs
    are always longitude first. A plain object holds a "coordinates" list whose
    pairs follow `order`, which is "lonlat" or "latlon". Values after the second
    one in a pair are ignored. Raise ValueError for an unknown order, and
    RouteFileError for a missing or badly formed file.
    """
    if order not in ("lonlat", "latlon"):
        raise ValueError("order must be 'lonlat' or 'latlon'")
    data = _read_json(path)
    try:
        if data.get("type") == "FeatureCollection":
            geometry = data["features"][0]["geometry"]
            if geometry["type"] != "LineString":
                raise ValueError("the first feature is not a LineString")
            pairs, order = geometry["coordinates"], "lonlat"
        else:
            pairs = data["coordinates"]
        if not isinstance(pairs, list):
            raise ValueError("coordinates must be a list")
        return [_point_from_pair(pair, order) for pair in pairs]
    except (AttributeError, KeyError, IndexError, TypeError, ValueError) as error:
        raise RouteFileError(f"{path} has a bad layout: {error!r}") from error


def load_route_csv(path: str, lat_column: str = "lat", lon_column: str = "lon") -> list[Point]:
    """Return every track point of a CSV file with a header row, in file order.

    Other columns are ignored and blank lines are skipped. Raise RouteFileError
    for a missing file, a missing column, or a value that is not a plain decimal
    number written with ASCII digits. The message names the line of a bad row.
    """
    points: list[Point] = []
    try:
        # utf-8-sig drops the byte order mark that spreadsheets like to add.
        with open(path, encoding="utf-8-sig", newline="") as handle:
            reader = csv.DictReader(handle)
            header = [name.strip() for name in (reader.fieldnames or [])]
            if lat_column not in header or lon_column not in header:
                raise RouteFileError(f"{path} needs columns {lat_column} and {lon_column}")
            reader.fieldnames = header
            for row in reader:
                try:
                    lat, lon = (_ascii_float(row[c]) for c in (lat_column, lon_column))
                    points.append(make_point(lat, lon))
                except ValueError as error:
                    raise RouteFileError(f"{path} line {reader.line_num}: {error}") from error
    except OSError as error:
        raise RouteFileError(f"cannot read {path}: {error}") from error
    except (UnicodeDecodeError, csv.Error) as error:
        raise RouteFileError(f"{path} is not valid CSV: {error}") from error
    return points


def _ascii_float(text: Optional[str]) -> float:
    cleaned = (text or "").strip()
    if not _ASCII_NUMBER.fullmatch(cleaned):
        raise ValueError(f"not a number: {text!r}")
    return float(cleaned)


def first_points(points: Sequence[Point], count: int = 10) -> list[Point]:
    """Return the first `count` points, or all of them when there are fewer.

    Raise ValueError when count is negative.
    """
    if count < 0:
        raise ValueError("count must not be negative")
    return list(points[:count])


# --------------------------------------------------------------------------
# Task 2: call the map API and save the image
# --------------------------------------------------------------------------


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """Report a 3xx reply as it is.

    By default urllib turns a redirected POST into a GET without the body, and
    it sends the Authorization header on to the new address.
    """

    def redirect_request(self, *args: Any, **kwargs: Any) -> None:
        return None


def urllib_transport(request: HttpRequest, timeout: float) -> HttpResponse:
    """Send one real HTTP request and return its status and body.

    An error status is returned like any other status, and a redirect is not
    followed. Raise OSError when no complete reply arrives, and ValueError
    for a URL that is not HTTP or HTTPS.
    """
    if not request.url.lower().startswith(("http://", "https://")):
        raise ValueError("the URL must start with http:// or https://")
    opener = urllib.request.build_opener(_NoRedirect)
    raw = urllib.request.Request(
        request.url, data=request.body, headers=request.headers, method=request.method
    )
    try:
        try:
            with opener.open(raw, timeout=timeout) as reply:
                return HttpResponse(reply.status, reply.read())
        except urllib.error.HTTPError as error:  # urllib raises on 3xx, 4xx and 5xx
            with error:
                return HttpResponse(error.code, error.read())
    except http.client.HTTPException as error:  # for example a truncated body
        raise ConnectionError(f"broken reply: {error!r}") from error


def request_image(
    url: str,
    payload: Optional[dict[str, Any]] = None,
    token: Optional[str] = None,
    transport: Transport = urllib_transport,
    timeout: float = 10.0,
    max_attempts: int = 3,
    base_delay: float = 0.5,
    sleep: Callable[[float], None] = time.sleep,
) -> bytes:
    """Return the image bytes that the map API sends back.

    Send a POST with the payload as a JSON body, or a GET with no body when the
    payload is None. Send "Authorization: Bearer <token>" when a token is given.
    An OSError, status 429 and any 5xx status are retried until `max_attempts`
    requests have been sent. Before retry number k (from 0), sleep for
    base_delay * 2**k seconds. Raise MapApiError when the attempts run out, at
    once for any other status that is not 2xx, and at once for a 2xx body that
    is not a PNG or JPEG. Raise ValueError when max_attempts is below 1, or when
    the token is blank, holds a line break or is not ASCII.
    """
    if max_attempts < 1:
        raise ValueError("max_attempts must be at least 1")
    if token is not None and (
        not token.strip() or not token.isascii() or "\n" in token or "\r" in token
    ):
        # The HTTP client would put such a token in its own error.
        raise ValueError("the token is blank, not ASCII, or holds a line break")
    headers = {"Accept": "image/png, image/jpeg"}
    body = None
    if payload is not None:
        headers["Content-Type"] = "application/json"
        body = json.dumps(payload, allow_nan=False).encode("utf-8")
    if token is not None:
        headers["Authorization"] = f"Bearer {token}"
    request = HttpRequest("GET" if payload is None else "POST", url, headers, body)

    failure = MapApiError("no request was sent")
    for attempt in range(max_attempts):
        if attempt:
            sleep(base_delay * 2 ** (attempt - 1))
        try:
            response = transport(request, timeout)
        except OSError as error:  # timeouts and refused connections
            failure = MapApiError(f"no reply from the map API: {error}")
            continue
        if 200 <= response.status < 300:
            if not response.body.startswith(_IMAGE_SIGNATURES):
                raise MapApiError("the reply is not an image", response.status)
            return response.body
        # The start of an error body usually says which field was wrong.
        detail = response.body.decode("utf-8", "replace")
        if token is not None:  # some servers repeat the token that they refuse
            detail = detail.replace(token, "[token]")
        detail = detail[:200]
        failure = MapApiError(f"map API status {response.status}: {detail}", response.status)
        if response.status != 429 and response.status < 500:
            break  # the same bad request would fail again
    raise failure


def save_image(path: str, data: bytes) -> None:
    """Write the bytes to path. An older file stays whole if the write fails."""
    temporary = f"{path}.part"
    try:
        with open(temporary, "wb") as handle:  # "wb", because an image is bytes
            handle.write(data)
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):  # only true when a step above failed
            os.remove(temporary)


# --------------------------------------------------------------------------
# Task 3: markers and alternating paths
# --------------------------------------------------------------------------


def format_position(point: Point, shape: str = "object") -> Any:
    """Return the point as the API wants it.

    "object" gives {"lat": ..., "lon": ...} and "pair" gives [lon, lat]. Raise
    ValueError for any other shape.
    """
    if shape == "object":
        return {"lat": point.lat, "lon": point.lon}
    if shape == "pair":
        return [point.lon, point.lat]
    raise ValueError("shape must be 'object' or 'pair'")


def route_markers(points: Sequence[Point], shape: str = "object") -> list[dict[str, Any]]:
    """Return a white marker "Start" on the first point and a blue marker
    "Stripe" on the last one, in that order.

    Each marker has the keys color, label and coord. Raise ValueError when there
    are no points.
    """
    if not points:
        raise ValueError("a route needs at least one point")
    return [
        {"color": "white", "label": "Start", "coord": format_position(points[0], shape)},
        {"color": "blue", "label": "Stripe", "coord": format_position(points[-1], shape)},
    ]


def alternating_paths(
    points: Sequence[Point],
    segments_per_path: int = 10,
    colors: Sequence[str] = ("blue", "brown"),
    shape: str = "object",
) -> list[dict[str, Any]]:
    """Return paths that together draw every line segment once, in route order.

    Each path has the keys color and positions, and covers `segments_per_path`
    segments, except that the last one may cover fewer. Colors repeat in the
    given order. Fewer than two points give an empty list. Raise ValueError when
    segments_per_path is below 1 or colors is empty.
    """
    if segments_per_path < 1:
        raise ValueError("segments_per_path must be at least 1")
    if not colors:
        raise ValueError("at least one color is needed")
    paths = []
    # Segment i joins points i and i + 1, so there are len(points) - 1 of them.
    for number, start in enumerate(range(0, len(points) - 1, segments_per_path)):
        # Ten segments need eleven points. The next path starts on the last one.
        chunk = points[start : start + segments_per_path + 1]
        paths.append(
            {
                "color": colors[number % len(colors)],
                "positions": [format_position(point, shape) for point in chunk],
            }
        )
    return paths


def build_route_payload(
    base: dict[str, Any], points: Sequence[Point], shape: str = "object"
) -> dict[str, Any]:
    """Return a copy of base with "markers" and "paths" set for this route.

    The base dictionary is not changed.
    """
    return {
        **base,
        "markers": route_markers(points, shape),
        "paths": alternating_paths(points, shape=shape),
    }


def project_to_pixel(
    point: Point, center: Point, zoom: int, width: int, height: int
) -> tuple[float, float]:
    """Return the (x, y) pixel of a point on a Web Mercator map image.

    The center of the map is at (width / 2, height / 2), x grows to the east and
    y grows to the south. The whole world is TILE_SIZE * 2**zoom pixels wide. The
    copy of the point that is nearest to the center in x is used. A pixel can lie
    outside the image. Raise ValueError when zoom is negative, a size is below 1,
    or a latitude is beyond MAX_MERCATOR_LATITUDE in either direction.
    """
    if zoom < 0 or width < 1 or height < 1:
        raise ValueError("zoom must not be negative and sizes must be positive")
    if max(abs(point.lat), abs(center.lat)) > MAX_MERCATOR_LATITUDE:
        raise ValueError("latitude is outside the Web Mercator range")
    world = TILE_SIZE * 2**zoom

    def mercator_y(lat: float) -> float:
        # asinh(tan(lat)) runs from -pi to pi over the allowed latitudes.
        return (0.5 - math.asinh(math.tan(math.radians(lat))) / (2 * math.pi)) * world

    x = width / 2 + _wrap_degrees(point.lon - center.lon) / 360 * world
    y = height / 2 + mercator_y(point.lat) - mercator_y(center.lat)
    return x, y


# --------------------------------------------------------------------------
# Task 4: landmarks
# --------------------------------------------------------------------------


def load_landmarks(path: str) -> list[Landmark]:
    """Return the landmarks of a JSON file, in file order.

    The file holds a list of objects with the keys name (a string), lat and lon.
    Raise RouteFileError for a missing or badly formed file.
    """
    data = _read_json(path)
    if not isinstance(data, list):
        raise RouteFileError(f"{path} must hold a list of landmarks")
    landmarks = []
    for position, item in enumerate(data):
        try:
            if not isinstance(item["name"], str):
                raise ValueError("name must be a string")
            landmarks.append(Landmark(item["name"], make_point(item["lat"], item["lon"])))
        except (KeyError, TypeError, ValueError) as error:
            raise RouteFileError(f"{path} landmark {position} is bad: {error!r}") from error
    return landmarks


def haversine_meters(a: Point, b: Point) -> float:
    """Return the great-circle distance between two points in meters, on a
    sphere of radius EARTH_RADIUS_METERS."""
    lat_a, lat_b = math.radians(a.lat), math.radians(b.lat)
    half_lat = (lat_b - lat_a) / 2
    half_lon = math.radians(b.lon - a.lon) / 2
    h = math.sin(half_lat) ** 2 + math.cos(lat_a) * math.cos(lat_b) * math.sin(half_lon) ** 2
    # Rounding can push h just past 1 for opposite points, so clamp it for asin.
    return 2 * EARTH_RADIUS_METERS * math.asin(math.sqrt(min(1.0, h)))


def nearest_track_point(place: Point, points: Sequence[Point]) -> Nearest:
    """Return the track point with the smallest great-circle distance to place.

    The smallest index wins a tie. Raise ValueError when there are no points.
    """
    if not points:
        raise ValueError("a route needs at least one point")
    # Tuples compare by distance first and by index second.
    meters, index = min((haversine_meters(place, p), i) for i, p in enumerate(points))
    return Nearest(index, meters)


def add_landmark_markers(
    payload: dict[str, Any],
    landmarks: Sequence[Landmark],
    points: Sequence[Point],
    shape: str = "object",
) -> dict[str, Any]:
    """Return a copy of payload with two more markers for each landmark.

    A red marker labeled with the landmark name sits on the landmark. A green
    marker labeled "Near <name>" sits on its nearest track point. They follow the
    existing markers, in landmark order. The input payload is not changed.
    """
    markers = list(payload.get("markers", []))
    for name, place in landmarks:
        closest = points[nearest_track_point(place, points).index]
        markers.append({"color": "red", "label": name, "coord": format_position(place, shape)})
        markers.append(
            {"color": "green", "label": f"Near {name}", "coord": format_position(closest, shape)}
        )
    return {**payload, "markers": markers}


def _wrap_degrees(delta: float) -> float:
    """Move a longitude difference into [-180, 180)."""
    return (delta + 180) % 360 - 180


def _segment_distance(place: Point, a: Point, b: Point) -> float:
    """Distance in meters from place to the short segment from a to b."""
    # Use a flat map around `place`, where one degree of longitude is shorter
    # than one degree of latitude by the factor cos(latitude).
    scale = math.cos(math.radians(place.lat))
    a_lon = _wrap_degrees(a.lon - place.lon)
    step_lon = _wrap_degrees(b.lon - a.lon)
    step_lat = b.lat - a.lat
    ax, ay = a_lon * scale, a.lat - place.lat
    dx, dy = step_lon * scale, step_lat
    length_squared = dx * dx + dy * dy
    if length_squared == 0:
        return haversine_meters(place, a)
    # Fraction of the way from a to b, held inside the segment.
    t = min(1.0, max(0.0, -(ax * dx + ay * dy) / length_squared))
    closest = Point(a.lat + t * step_lat, a.lon + t * step_lon)
    return haversine_meters(place, closest)


def distance_to_path_meters(place: Point, points: Sequence[Point]) -> float:
    """Return the distance in meters from place to the drawn line, which
    includes the inside of every segment.

    One point gives the distance to that point. Segments are taken to be short
    (a few kilometers) and away from the poles. Raise ValueError when there are
    no points.
    """
    if not points:
        raise ValueError("a route needs at least one point")
    if len(points) == 1:
        return haversine_meters(place, points[0])
    return min(_segment_distance(place, a, b) for a, b in zip(points, points[1:]))


# --------------------------------------------------------------------------
# Task 5: speed
# --------------------------------------------------------------------------


def leg_speeds_kmh(points: Sequence[Point], times: Sequence[float]) -> list[float]:
    """Return the speed in km/h of each leg between neighboring points.

    times holds one Unix time in seconds for each point. Raise ValueError when
    the lengths differ, there are fewer than two points, or the times are not
    strictly increasing.
    """
    _check_times(points, times)
    return [
        haversine_meters(points[i], points[i + 1]) / (times[i + 1] - times[i]) * 3.6
        for i in range(len(points) - 1)
    ]


def average_speed_kmh(points: Sequence[Point], times: Sequence[float]) -> float:
    """Return the total distance over the total time, in km/h.

    The inputs and errors are the same as for leg_speeds_kmh.
    """
    _check_times(points, times)
    meters = sum(haversine_meters(a, b) for a, b in zip(points, points[1:]))
    return meters / (times[-1] - times[0]) * 3.6


def _check_times(points: Sequence[Point], times: Sequence[float]) -> None:
    if len(points) != len(times):
        raise ValueError("points and times must have the same length")
    if len(points) < 2:
        raise ValueError("speed needs at least two points")
    if not all(earlier < later for earlier, later in zip(times, times[1:])):
        raise ValueError("times must be strictly increasing")


# --------------------------------------------------------------------------
# Follow-up: thousands of points
# --------------------------------------------------------------------------


def simplify_route(points: Sequence[Point], tolerance_meters: float) -> list[Point]:
    """Return a shorter route that keeps the shape.

    The result is a subsequence of points with the first and last one kept.
    Every dropped point lies within tolerance_meters of the segment that joins
    the kept points on either side of it. Raise ValueError when the tolerance is
    negative or NaN.
    """
    if not tolerance_meters >= 0:
        raise ValueError("tolerance must not be negative")
    if len(points) < 3:
        return list(points)
    keep = [False] * len(points)
    keep[0] = keep[-1] = True
    stack = [(0, len(points) - 1)]  # a stack, because recursion could go too deep
    while stack:
        first, last = stack.pop()
        if last - first < 2:
            continue
        worst, index = max(
            (_segment_distance(points[i], points[first], points[last]), i)
            for i in range(first + 1, last)
        )
        if worst > tolerance_meters:
            keep[index] = True
            stack += [(first, index), (index, last)]
    return [point for point, kept in zip(points, keep) if kept]


# --------------------------------------------------------------------------
# The whole script
# --------------------------------------------------------------------------


def make_route_map(
    route_path: str,
    output_path: str,
    url: str,
    base: dict[str, Any],
    token: Optional[str] = None,
    landmarks_path: Optional[str] = None,
    shape: str = "object",
    transport: Transport = urllib_transport,
) -> dict[str, Any]:
    """Load a JSON route, request its map, save the image, and return the payload.

    Landmark markers are added when landmarks_path is given. Nothing is written
    to output_path when a step fails.
    """
    points = load_route(route_path)
    payload = build_route_payload(base, points, shape)
    if landmarks_path is not None:
        payload = add_landmark_markers(payload, load_landmarks(landmarks_path), points, shape)
    save_image(output_path, request_image(url, payload, token, transport))
    return payload

# --------------------------------------------------------------------------
# Variants 7 to 9: fixed input and output forms of single parts
# --------------------------------------------------------------------------

MAX_REQUEST_POINTS = 100_000


def build_geojson_request(data: dict[str, Any]) -> dict[str, Any]:
    """Return the request body {"paths": [...]} for a GeoJSON route.

    data["geojson"] is a LineString, or a Feature that holds one. data["colors"]
    lists 1 to 100 color strings and defaults to ["red", "blue"]. Each path has
    the keys color and points, covers 10 segments (the last may cover fewer),
    and lists its points as {"lat", "lon"} objects. Fewer than two points give
    no paths. Raise ValueError for a bad layout, more than 100000 points, or a
    coordinate that is not exactly two numbers inside their ranges.
    """
    if not isinstance(data, dict):
        raise ValueError("the input must be an object")
    geometry = data.get("geojson")
    if isinstance(geometry, dict) and geometry.get("type") == "Feature":
        geometry = geometry.get("geometry")
    if not isinstance(geometry, dict) or geometry.get("type") != "LineString":
        raise ValueError("geojson must be a LineString or a Feature with one")
    pairs = geometry.get("coordinates")
    if not isinstance(pairs, list) or len(pairs) > MAX_REQUEST_POINTS:
        raise ValueError("coordinates must be a list of at most 100000 pairs")
    colors = data.get("colors", ["red", "blue"])
    if not isinstance(colors, list) or not 1 <= len(colors) <= 100:
        raise ValueError("colors must be a list of 1 to 100 strings")
    if not all(isinstance(color, str) for color in colors):
        raise ValueError("every color must be a string")
    points = [_exact_pair(pair, "lonlat") for pair in pairs]
    paths = alternating_paths(points, colors=colors)
    return {"paths": [{"color": p["color"], "points": p["positions"]} for p in paths]}


def render_geojson_request(
    data: dict[str, Any], transport: Transport = urllib_transport
) -> dict[str, Any]:
    """Return the request body of build_geojson_request, and fetch the map when asked.

    When data holds both "api_url" and "output_file", also POST the body with a
    30 second timeout and save the image. Otherwise send nothing. Raise
    ValueError for bad input and MapApiError when no image comes back.
    """
    payload = build_geojson_request(data)
    url, output = data.get("api_url"), data.get("output_file")
    if not all(value is None or isinstance(value, str) for value in (url, output)):
        raise ValueError("api_url and output_file must be strings")
    if url is not None and output is not None:
        save_image(output, request_image(url, payload, transport=transport, timeout=30))
    return payload


def landmark_distance_lines(data: dict[str, Any]) -> list[str]:
    """Return one line for each landmark: the kilometers to its closest route point.

    data has the lists "path" and "landmarks", and every entry is [lat, lon].
    Each line has six decimals, and the lines follow the landmark order. Only
    the listed route points count. Raise ValueError unless the path has 1 to
    10000 points, there are at most 10000 landmarks, the product of the two
    sizes is at most 1000000, and every coordinate is valid.
    """
    if not isinstance(data, dict):
        raise ValueError("the input must be an object")
    path, landmarks = data.get("path"), data.get("landmarks")
    if not isinstance(path, list) or not isinstance(landmarks, list):
        raise ValueError("path and landmarks must be lists")
    if not (1 <= len(path) <= 10_000 and len(landmarks) <= 10_000):
        raise ValueError("path needs 1 to 10000 points, landmarks at most 10000")
    if len(path) * len(landmarks) > 1_000_000:
        raise ValueError("too many point and landmark pairs")
    points = [_exact_pair(pair, "latlon") for pair in path]
    places = [_exact_pair(pair, "latlon") for pair in landmarks]
    return [f"{nearest_track_point(place, points).meters / 1000:.6f}" for place in places]


def parse_coordinate_csv(text: str) -> list[list[float]]:
    """Return [latitude, longitude] for every record of CSV text, as it comes.

    The header names exactly the columns latitude and longitude, in either
    sequence. Lines that are empty or hold only spaces are skipped. Raise
    ValueError for a missing or different header, a record without exactly two
    valid numbers, broken quoting, or more than 100000 records.
    """
    # newline="" ends a line at CR or LF only. str.splitlines also splits at form feeds.
    lines = io.StringIO(text.removeprefix("\ufeff"), newline="")
    header: list[str] = []
    result: list[list[float]] = []
    try:
        for row in csv.reader(lines, strict=True):
            if not row or (len(row) == 1 and not row[0].strip()):
                continue
            if not header:
                header = [name.strip() for name in row]
                if sorted(header) != ["latitude", "longitude"]:
                    raise ValueError("the header must name latitude and longitude")
                continue
            if len(row) != 2 or len(result) == MAX_REQUEST_POINTS:
                raise ValueError("a record needs two values, and at most 100000 records")
            values = dict(zip(header, row))
            point = make_point(
                _ascii_float(values["latitude"]), _ascii_float(values["longitude"])
            )
            result.append(list(point))
    except csv.Error as error:
        raise ValueError(f"broken CSV: {error}") from error
    if not header:
        raise ValueError("the header is missing")
    return result


def _exact_pair(pair: Any, order: str) -> Point:
    if not isinstance(pair, list) or len(pair) != 2:
        raise ValueError("a coordinate must be a list of exactly two numbers")
    return _point_from_pair(pair, order)
