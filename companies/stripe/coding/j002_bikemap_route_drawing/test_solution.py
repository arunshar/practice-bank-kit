"""Tests for j002. No test needs the network, because a fake API stands in for it."""

import io
import json
import math
import os
import random
import tempfile
import unittest
from unittest import mock

from solution import (
    HttpResponse,
    Landmark,
    MapApiError,
    Point,
    RouteFileError,
    add_landmark_markers,
    alternating_paths,
    average_speed_kmh,
    build_geojson_request,
    build_route_payload,
    distance_to_path_meters,
    first_points,
    format_position,
    haversine_meters,
    landmark_distance_lines,
    leg_speeds_kmh,
    load_landmarks,
    load_route,
    load_route_csv,
    make_point,
    make_route_map,
    nearest_track_point,
    parse_coordinate_csv,
    project_to_pixel,
    render_geojson_request,
    request_image,
    route_markers,
    save_image,
    simplify_route,
    urllib_transport,
)

PNG = b"\x89PNG\r\n\x1a\n" + b"pretend image \x00\xff\r\n"
URL = "http://map.test/staticmap"
RADIUS = 6_371_000.0
DEGREE = RADIUS * math.pi / 180  # meters in one degree of latitude
BASE = {"center": {"lat": 47.579, "lon": -122.31}, "width": 400, "height": 600, "zoom": 13}


def line(count):
    """Points that go north from the map center, 0.001 degrees apart."""
    return [Point(47.5 + i / 1000, -122.3) for i in range(count)]


def geojson(pairs, kind="LineString"):
    return {
        "type": "FeatureCollection",
        "features": [
            {"type": "Feature", "properties": {}, "geometry": {"type": kind, "coordinates": pairs}}
        ],
    }


class FakeApi:
    """A transport that plays back a script and records what it was sent."""

    def __init__(self, *script):
        self.script = list(script)
        self.requests = []
        self.timeouts = []

    def __call__(self, request, timeout):
        self.requests.append(request)
        self.timeouts.append(timeout)
        step = self.script.pop(0)
        if isinstance(step, Exception):
            raise step
        return step


class FolderCase(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = folder.name

    def path(self, name):
        return os.path.join(self.folder, name)

    def write(self, name, content):
        if not isinstance(content, (str, bytes)):
            content = json.dumps(content)
        if isinstance(content, str):
            content = content.encode("utf-8")
        with open(self.path(name), "wb") as handle:
            handle.write(content)
        return self.path(name)


class LoadRouteTests(FolderCase):
    def test_plain_file_and_first_ten(self):
        pairs = [[-122.31 + i / 1000, 47.57 + i / 1000] for i in range(12)]
        points = load_route(self.write("coordinates.json", {"coordinates": pairs}))
        self.assertEqual(len(points), 12)
        self.assertEqual(points[0], Point(lat=47.57, lon=-122.31))
        self.assertEqual(first_points(points), points[:10])

    def test_latitude_first_order(self):
        path = self.write("a.json", {"coordinates": [[47.57, -122.31]]})
        self.assertEqual(load_route(path, order="latlon"), [Point(47.57, -122.31)])
        with self.assertRaises(RouteFileError):  # -122.31 cannot be a latitude
            load_route(path)

    def test_geojson_is_longitude_first_even_when_told_otherwise(self):
        path = self.write("ride-simple.json", geojson([[-122.31, 47.57, 12.5], [-122.30, 47.58]]))
        expected = [Point(47.57, -122.31), Point(47.58, -122.30)]
        self.assertEqual(load_route(path), expected)
        self.assertEqual(load_route(path, order="latlon"), expected)

    def test_unknown_order(self):
        path = self.write("a.json", {"coordinates": []})
        with self.assertRaises(ValueError):
            load_route(path, order="xy")

    def test_empty_track_is_allowed(self):
        self.assertEqual(load_route(self.write("a.json", {"coordinates": []})), [])

    def test_missing_file(self):
        with self.assertRaises(RouteFileError):
            load_route(self.path("absent.json"))

    def test_bad_files(self):
        bad = [
            "",
            "{",
            b"\xff\xfe\x00",
            [],
            {},
            {"coordinates": None},
            {"coordinates": "ab"},
            {"coordinates": {"0": [1, 2]}},
            {"coordinates": [[1]]},
            {"coordinates": ["12"]},
            {"coordinates": [["1", "2"]]},
            {"coordinates": [[True, 2]]},
            {"coordinates": [[0, 90.01]]},
            {"coordinates": [[180.01, 0]]},
            '{"coordinates": [[0, NaN]]}',
            '{"coordinates": [[Infinity, 0]]}',
            geojson([[0, 0]], kind="Point"),
            {"type": "FeatureCollection", "features": []},
            {"type": "FeatureCollection"},
        ]
        for content in bad:
            with self.subTest(content=content), self.assertRaises(RouteFileError):
                load_route(self.write("bad.json", content))

    def test_first_points_bounds(self):
        points = line(3)
        self.assertEqual(first_points(points, 0), [])
        self.assertEqual(first_points(points, 2), points[:2])
        self.assertEqual(first_points(points, 99), points)
        with self.assertRaises(ValueError):
            first_points(points, -1)

    def test_make_point_limits(self):
        self.assertEqual(make_point(-90, 180), Point(-90.0, 180.0))
        for lat, lon in ((90.0001, 0), (0, -180.0001), (float("nan"), 0), (0, 10**400), (None, 0)):
            with self.subTest(lat=lat), self.assertRaises(ValueError):
                make_point(lat, lon)


class CsvTests(FolderCase):
    def test_reads_named_columns(self):
        path = self.write("r.csv", "\ufefftime, lon ,lat\n1,-122.31,47.57\n\n2, -122.3 ,4.758e1\n")
        self.assertEqual(load_route_csv(path), [Point(47.57, -122.31), Point(47.58, -122.3)])

    def test_other_column_names(self):
        path = self.write("r.csv", "latitude,longitude\n47.57,-122.31\n")
        self.assertEqual(load_route_csv(path, "latitude", "longitude"), [Point(47.57, -122.31)])
        with self.assertRaises(RouteFileError):
            load_route_csv(path)

    def test_header_only(self):
        self.assertEqual(load_route_csv(self.write("r.csv", "lat,lon\n")), [])

    def test_bad_rows_name_the_line(self):
        for row in ("47.5", "47.5,", "x,1", "nan,1", "91,1", "1_0,1", "\u0661,1"):
            path = self.write("r.csv", f"lat,lon\n1,1\n{row}\n")
            with self.subTest(row=row), self.assertRaisesRegex(RouteFileError, "line 3"):
                load_route_csv(path)

    def test_missing_or_empty_file(self):
        with self.assertRaises(RouteFileError):
            load_route_csv(self.path("absent.csv"))
        with self.assertRaises(RouteFileError):
            load_route_csv(self.write("empty.csv", ""))


class RequestTests(unittest.TestCase):
    def setUp(self):
        self.sleeps = []

    def ask(self, api, payload=None, **options):
        return request_image(URL, payload, transport=api, sleep=self.sleeps.append, **options)

    def test_post_sends_json_once_encoded_with_the_token(self):
        api = FakeApi(HttpResponse(200, PNG))
        self.assertEqual(self.ask(api, BASE, token="test-token", timeout=4), PNG)
        (request,) = api.requests
        self.assertEqual((request.method, request.url), ("POST", URL))
        self.assertEqual(json.loads(request.body), BASE)
        self.assertEqual(request.headers["Content-Type"], "application/json")
        self.assertEqual(request.headers["Authorization"], "Bearer test-token")
        self.assertEqual(api.timeouts, [4])
        self.assertEqual(self.sleeps, [])

    def test_get_has_no_body_and_no_token_by_default(self):
        api = FakeApi(HttpResponse(200, b"\xff\xd8\xff jpeg"))
        self.assertEqual(self.ask(api), b"\xff\xd8\xff jpeg")
        self.assertEqual(api.requests[0].method, "GET")
        self.assertIsNone(api.requests[0].body)
        self.assertNotIn("Authorization", api.requests[0].headers)

    def test_retries_then_succeeds(self):
        api = FakeApi(HttpResponse(500, b""), TimeoutError("slow"), HttpResponse(200, PNG))
        self.assertEqual(self.ask(api, BASE, base_delay=0.5), PNG)
        self.assertEqual(self.sleeps, [0.5, 1.0])

    def test_gives_up_after_the_last_attempt(self):
        api = FakeApi(*[HttpResponse(429, b"slow down")] * 3)
        with self.assertRaises(MapApiError) as caught:
            self.ask(api, BASE)
        self.assertEqual(caught.exception.status, 429)
        self.assertEqual(len(api.requests), 3)
        self.assertEqual(len(self.sleeps), 2)

    def test_no_reply_has_no_status(self):
        with self.assertRaises(MapApiError) as caught:
            self.ask(FakeApi(ConnectionRefusedError()), max_attempts=1)
        self.assertIsNone(caught.exception.status)

    def test_other_statuses_are_not_retried(self):
        for status in (302, 400, 401, 404, 499):
            api = FakeApi(HttpResponse(status, b"zoom is required"))
            with self.subTest(status=status), self.assertRaises(MapApiError) as caught:
                self.ask(api, BASE, token="test-token")
            self.assertEqual(caught.exception.status, status)
            self.assertIn("zoom is required", str(caught.exception))
            self.assertNotIn("test-token", str(caught.exception))
            self.assertEqual(len(api.requests), 1)

    def test_success_that_is_not_an_image(self):
        api = FakeApi(HttpResponse(200, b'{"error": "bad path"}'))
        with self.assertRaises(MapApiError):
            self.ask(api, BASE)

    def test_echoed_token_is_hidden(self):
        # The cut at 200 characters must not leave the front half of the token.
        for body in (b"bad token s3cret-value", b"x" * 195 + b"s3cret-value"):
            with self.assertRaises(MapApiError) as caught:
                self.ask(FakeApi(HttpResponse(401, body)), BASE, token="s3cret-value")
            self.assertNotIn("s3cre", str(caught.exception))

    def test_long_error_body_is_cut(self):
        with self.assertRaises(MapApiError) as caught:
            self.ask(FakeApi(HttpResponse(400, b"why " + b"x" * 5000)), BASE)
        self.assertIn("why xxx", str(caught.exception))
        self.assertLess(len(str(caught.exception)), 300)

    def test_unusable_tokens(self):
        for token in ("", "  ", "abc\n", "a\rb"):
            api = FakeApi(HttpResponse(200, PNG))
            with self.subTest(token=token), self.assertRaises(ValueError) as caught:
                self.ask(api, BASE, token=token)
            self.assertNotIn("abc", str(caught.exception))
            self.assertEqual(api.requests, [])

    def test_attempt_count_is_checked(self):
        with self.assertRaises(ValueError):
            self.ask(FakeApi(), max_attempts=0)


class FakeSocket:
    """Stands in for a TCP connection, so the real HTTP client can run offline."""

    def __init__(self, reply):
        self.reply = reply
        self.sent = b""

    def sendall(self, data):
        self.sent += data

    def makefile(self, *args, **kwargs):
        return io.BytesIO(self.reply)

    def setsockopt(self, *args):
        pass

    def settimeout(self, *args):
        pass

    def close(self):
        pass


class RealTransportTests(unittest.TestCase):
    def send(self, reply, payload=BASE):
        connection = FakeSocket(reply)
        with mock.patch("socket.create_connection", return_value=connection), mock.patch.dict(
            os.environ, {"no_proxy": "*"}
        ):
            try:
                data = request_image(
                    URL, payload, token="test-token", transport=urllib_transport, max_attempts=1
                )
            finally:
                self.sent = connection.sent
        return data

    def reply(self, status, body, length=None):
        size = len(body) if length is None else length
        return f"HTTP/1.1 {status} X\r\nContent-Length: {size}\r\n\r\n".encode() + body

    def test_bytes_on_the_wire(self):
        self.assertEqual(self.send(self.reply(200, PNG)), PNG)
        head, body = self.sent.split(b"\r\n\r\n", 1)
        self.assertTrue(head.startswith(b"POST /staticmap HTTP/1.1"))
        self.assertIn(b"authorization: bearer test-token", head.lower())
        self.assertIn(b"content-type: application/json", head.lower())
        self.assertEqual(json.loads(body), BASE)

    def test_error_status_is_reported(self):
        with self.assertRaises(MapApiError) as caught:
            self.send(self.reply(401, b"bad token"))
        self.assertEqual(caught.exception.status, 401)
        self.assertIn("bad token", str(caught.exception))

    def test_truncated_body_is_a_failure(self):
        with self.assertRaises(MapApiError) as caught:
            self.send(self.reply(200, PNG, length=len(PNG) + 5))
        self.assertIsNone(caught.exception.status)


    def test_truncated_error_body_is_a_failure(self):
        with self.assertRaises(MapApiError) as caught:
            self.send(self.reply(500, b"short", length=50))
        self.assertIsNone(caught.exception.status)

    def test_redirect_is_reported_and_not_followed(self):
        for status in (301, 302, 303, 307, 308):
            reply = f"HTTP/1.1 {status} X\r\nLocation: http://other.test/\r\nContent-Length: 0\r\n\r\n"
            with self.subTest(status=status), self.assertRaises(MapApiError) as caught:
                self.send(reply.encode())
            self.assertEqual(caught.exception.status, status)
            self.assertNotIn(b"other.test", self.sent)


class SaveTests(FolderCase):
    def test_bytes_survive_and_old_file_is_replaced(self):
        path = self.write("bikemap2.png", b"a much longer older file than the new one, by far")
        save_image(path, PNG)
        with open(path, "rb") as handle:
            self.assertEqual(handle.read(), PNG)
        self.assertEqual(os.listdir(self.folder), ["bikemap2.png"])

    def test_failed_write_keeps_the_old_file(self):
        path = self.write("map.png", PNG)
        with self.assertRaises(TypeError):
            save_image(path, "text, not bytes")
        with open(path, "rb") as handle:
            self.assertEqual(handle.read(), PNG)
        self.assertEqual(os.listdir(self.folder), ["map.png"])


class DrawTests(unittest.TestCase):
    def test_position_shapes(self):
        self.assertEqual(format_position(Point(47.5, -122.3)), {"lat": 47.5, "lon": -122.3})
        self.assertEqual(format_position(Point(47.5, -122.3), "pair"), [-122.3, 47.5])
        with self.assertRaises(ValueError):
            format_position(Point(0, 0), "tuple")

    def test_markers(self):
        points = line(3)
        self.assertEqual(
            route_markers(points),
            [
                {"color": "white", "label": "Start", "coord": {"lat": 47.5, "lon": -122.3}},
                {"color": "blue", "label": "Stripe", "coord": {"lat": 47.502, "lon": -122.3}},
            ],
        )
        self.assertEqual([m["label"] for m in route_markers(points[:1])], ["Start", "Stripe"])
        with self.assertRaises(ValueError):
            route_markers([])

    def test_twenty_five_segments(self):
        points = line(26)
        paths = alternating_paths(points, shape="pair")
        self.assertEqual([p["color"] for p in paths], ["blue", "brown", "blue"])
        self.assertEqual([len(p["positions"]) for p in paths], [11, 11, 6])
        self.assertEqual(paths[0]["positions"][-1], paths[1]["positions"][0])
        self.assertEqual(paths[2]["positions"][-1], [points[-1].lon, points[-1].lat])

    def test_group_boundaries(self):
        for count, sizes in ((0, []), (1, []), (2, [2]), (10, [10]), (11, [11]), (12, [11, 2])):
            with self.subTest(count=count):
                paths = alternating_paths(line(count))
                self.assertEqual([len(p["positions"]) for p in paths], sizes)

    def test_bad_path_options(self):
        for size in (0, -1):
            with self.assertRaises(ValueError):
                alternating_paths(line(3), size)
        with self.assertRaises(ValueError):
            alternating_paths(line(3), colors=[])

    def test_random_paths_against_one_segment_at_a_time(self):
        rng = random.Random(2)
        for _ in range(300):
            points = line(rng.randrange(0, 45))
            size = rng.randrange(1, 13)
            colors = ["blue", "brown", "red"][: rng.randrange(1, 4)]
            expected = [
                (colors[i // size % len(colors)], points[i], points[i + 1])
                for i in range(len(points) - 1)
            ]
            actual = []
            for path in alternating_paths(points, size, colors):
                spots = [Point(p["lat"], p["lon"]) for p in path["positions"]]
                self.assertGreaterEqual(len(spots), 2)
                self.assertLessEqual(len(spots), size + 1)
                actual += [(path["color"], a, b) for a, b in zip(spots, spots[1:])]
            self.assertEqual(actual, expected)

    def test_payload_keeps_the_base(self):
        base = dict(BASE)
        payload = build_route_payload(base, line(12))
        self.assertEqual(base, BASE)
        self.assertEqual({key: payload[key] for key in BASE}, BASE)
        self.assertEqual(len(payload["markers"]), 2)
        self.assertEqual(len(payload["paths"]), 2)


class ProjectionTests(unittest.TestCase):
    center = Point(47.579, -122.31)

    def pixel(self, point, center=None, zoom=13, width=400, height=600):
        return project_to_pixel(point, center or self.center, zoom, width, height)

    def test_center_and_directions(self):
        x, y = self.pixel(self.center)
        self.assertAlmostEqual(x, 200)
        self.assertAlmostEqual(y, 300)
        x, y = self.pixel(Point(47.589, -122.30))
        self.assertGreater(x, 200)  # east is to the right
        self.assertLess(y, 300)  # north is up

    def test_whole_world_tile(self):
        x, y = self.pixel(Point(85.05112878, 90), Point(0, 0), 0, 256, 256)
        self.assertAlmostEqual(x, 192)
        self.assertAlmostEqual(y, 0, places=5)
        _, y = self.pixel(Point(-85.05112878, 0), Point(0, 0), 0, 256, 256)
        self.assertAlmostEqual(y, 256, places=5)

    def test_known_scale(self):
        # At zoom 13 the world is 256 * 8192 pixels wide.
        x, _ = self.pixel(Point(47.579, -122.30))
        self.assertAlmostEqual(x - 200, 0.01 / 360 * 256 * 8192, places=6)

    def test_across_the_date_line(self):
        x, _ = self.pixel(Point(0, -179.9), Point(0, 179.9), 3, 100, 100)
        self.assertAlmostEqual(x, 50 + 0.2 / 360 * 2048)

    def test_errors(self):
        for change in ({"zoom": -1}, {"width": 0}, {"height": 0}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.pixel(self.center, **change)
        with self.assertRaises(ValueError):
            self.pixel(Point(86, 0))


def slow_distance(a, b):
    """Great-circle distance from the angle between two unit vectors."""

    def vector(p):
        lat, lon = math.radians(p.lat), math.radians(p.lon)
        return (math.cos(lat) * math.cos(lon), math.cos(lat) * math.sin(lon), math.sin(lat))

    u, v = vector(a), vector(b)
    return 2 * RADIUS * math.asin(min(1.0, math.dist(u, v) / 2))


class LandmarkTests(FolderCase):
    def test_load(self):
        path = self.write("l.json", [{"name": "Caf\u00e9", "lat": 47.6, "lon": -122.3, "x": 1}])
        self.assertEqual(load_landmarks(path), [Landmark("Caf\u00e9", Point(47.6, -122.3))])
        self.assertEqual(load_landmarks(self.write("l.json", [])), [])

    def test_bad_landmarks(self):
        for content in (
            {},
            [1],
            [{"lat": 1, "lon": 1}],
            [{"name": 5, "lat": 1, "lon": 1}],
            [{"name": "a", "lat": 1}],
            [{"name": "a", "lat": 99, "lon": 1}],
        ):
            with self.subTest(content=content), self.assertRaises(RouteFileError):
                load_landmarks(self.write("l.json", content))

    def test_known_distances(self):
        self.assertEqual(haversine_meters(Point(1, 2), Point(1, 2)), 0)
        self.assertAlmostEqual(haversine_meters(Point(0, 0), Point(0, 1)), DEGREE, places=4)
        self.assertAlmostEqual(haversine_meters(Point(60, 0), Point(61, 0)), DEGREE, places=4)
        half = math.pi * RADIUS
        self.assertAlmostEqual(haversine_meters(Point(0, 0), Point(0, 180)), half, places=3)
        self.assertAlmostEqual(haversine_meters(Point(30, 40), Point(-30, -140)), half, delta=1)

    def test_opposite_points_survive_rounding(self):
        half = math.pi * RADIUS
        for lat in range(-90, 91):
            got = haversine_meters(Point(lat, 0), Point(-lat, 180))
            self.assertAlmostEqual(got, half, delta=1)

    def test_tie_goes_to_the_smaller_index(self):
        points = [Point(1, 0), Point(0, 1), Point(0, -1), Point(0, 1)]
        nearest = nearest_track_point(Point(0, 0.5), points)
        self.assertEqual(nearest.index, 1)
        self.assertAlmostEqual(nearest.meters, DEGREE / 2, places=4)

    def test_longitude_degrees_shrink_in_the_north(self):
        # At latitude 60 one degree of longitude is about half as long.
        points = [Point(60.7, 0), Point(60, 1)]
        self.assertEqual(nearest_track_point(Point(60, 0), points).index, 1)

    def test_empty_route(self):
        with self.assertRaises(ValueError):
            nearest_track_point(Point(0, 0), [])
        with self.assertRaises(ValueError):
            distance_to_path_meters(Point(0, 0), [])

    def test_random_nearest_against_another_formula(self):
        rng = random.Random(7)

        def anywhere():
            return Point(rng.uniform(-90, 90), rng.uniform(-180, 180))

        for _ in range(200):
            points = [anywhere() for _ in range(rng.randrange(1, 30))]
            place = anywhere()
            distances = [slow_distance(place, p) for p in points]
            nearest = nearest_track_point(place, points)
            self.assertAlmostEqual(nearest.meters, min(distances), delta=0.01)
            self.assertAlmostEqual(distances[nearest.index], min(distances), delta=0.01)

    def test_markers_for_landmarks(self):
        points = line(12)
        payload = build_route_payload(BASE, points)
        landmarks = [Landmark("Park", Point(47.5031, -122.301)), Landmark("Pier", Point(47.4, -122.3))]
        result = add_landmark_markers(payload, landmarks, points)
        self.assertEqual(len(payload["markers"]), 2)
        self.assertEqual(result["paths"], payload["paths"])
        self.assertEqual(
            [(m["color"], m["label"]) for m in result["markers"][2:]],
            [("red", "Park"), ("green", "Near Park"), ("red", "Pier"), ("green", "Near Pier")],
        )
        self.assertEqual(result["markers"][3]["coord"], {"lat": points[3].lat, "lon": -122.3})
        self.assertEqual(result["markers"][5]["coord"], {"lat": 47.5, "lon": -122.3})


class PathDistanceTests(unittest.TestCase):
    def test_inside_a_segment(self):
        points = [Point(0, -0.01), Point(0, 0.01)]
        place = Point(0.001, 0)
        self.assertAlmostEqual(distance_to_path_meters(place, points), DEGREE / 1000, places=3)
        self.assertGreater(nearest_track_point(place, points).meters, 1000)

    def test_beyond_an_end_and_touching(self):
        points = [Point(0, 0), Point(0, 0.01)]
        self.assertAlmostEqual(
            distance_to_path_meters(Point(0, 0.02), points), DEGREE / 100, places=3
        )
        self.assertAlmostEqual(distance_to_path_meters(Point(0, 0.005), points), 0, places=6)

    def test_one_point_and_repeated_points(self):
        place, spot = Point(47.5, -122.3), Point(47.6, -122.2)
        expected = haversine_meters(place, spot)
        self.assertAlmostEqual(distance_to_path_meters(place, [spot]), expected)
        self.assertAlmostEqual(distance_to_path_meters(place, [spot, spot]), expected)

    def test_across_the_date_line(self):
        points = [Point(0, 179.99), Point(0, -179.99)]
        self.assertAlmostEqual(
            distance_to_path_meters(Point(0.001, 180), points), DEGREE / 1000, places=3
        )
        # The place and the segment are on different sides of the line.
        points = [Point(0, 179.97), Point(0, 179.99)]
        self.assertAlmostEqual(
            distance_to_path_meters(Point(0, -179.99), points), DEGREE / 50, places=3
        )

    def test_random_against_dense_samples(self):
        rng = random.Random(11)

        def near():
            return Point(47.5 + rng.uniform(0, 0.02), -122.3 + rng.uniform(0, 0.02))

        for _ in range(60):
            points = [near() for _ in range(rng.randrange(2, 6))]
            place = near()
            sampled = min(
                haversine_meters(
                    place,
                    Point(a.lat + (b.lat - a.lat) * k / 400, a.lon + (b.lon - a.lon) * k / 400),
                )
                for a, b in zip(points, points[1:])
                for k in range(401)
            )
            exact = distance_to_path_meters(place, points)
            self.assertLessEqual(exact, sampled + 0.1)
            self.assertGreaterEqual(exact, sampled - 8)  # samples are under 7 m apart


class SpeedTests(unittest.TestCase):
    def test_legs_and_average(self):
        points = [Point(0, 0), Point(0.01, 0), Point(0.02, 0)]
        times = [1_700_000_000, 1_700_000_100, 1_700_000_400]
        leg = DEGREE / 100
        for got, want in zip(leg_speeds_kmh(points, times), (leg / 100 * 3.6, leg / 300 * 3.6)):
            self.assertAlmostEqual(got, want, places=6)
        self.assertEqual(len(leg_speeds_kmh(points, times)), 2)
        # The average weights each leg by its time, so it is not the mean of the legs.
        self.assertAlmostEqual(average_speed_kmh(points, times), 2 * leg / 400 * 3.6, places=6)

    def test_a_stop_counts_as_zero(self):
        self.assertEqual(leg_speeds_kmh([Point(1, 1), Point(1, 1)], [0, 5]), [0])

    def test_bad_times(self):
        two = line(2)
        for points, times in ((two, [1]), (two, [1, 1]), (two, [2, 1]), (line(1), [1]), ([], [])):
            for function in (leg_speeds_kmh, average_speed_kmh):
                with self.subTest(times=times), self.assertRaises(ValueError):
                    function(points, times)


class SimplifyTests(unittest.TestCase):
    def test_straight_line_keeps_the_ends(self):
        points = line(5000)
        self.assertEqual(simplify_route(points, 1), [points[0], points[-1]])

    def test_corner_is_kept(self):
        points = [Point(0, 0), Point(0, 0.005), Point(0, 0.01), Point(0.005, 0.01), Point(0.01, 0.01)]
        self.assertEqual(simplify_route(points, 5), [points[0], points[2], points[4]])

    def test_zigzag_keeps_everything_without_a_depth_limit(self):
        # Growing swings make the search peel off one point at a time.
        points = [Point((-1) ** i * i * 1e-5, i * 1e-6) for i in range(1500)]
        self.assertEqual(simplify_route(points, 0.01), points)

    def test_short_routes_and_errors(self):
        for count in (0, 1, 2):
            self.assertEqual(simplify_route(line(count), 0), line(count))
        for bad in (-1, float("nan")):
            with self.assertRaises(ValueError):
                simplify_route(line(5), bad)

    def test_random_dropped_points_are_close(self):
        rng = random.Random(5)
        for _ in range(100):
            points = [Point(47.5, -122.3)]
            for _ in range(rng.randrange(2, 60)):
                last = points[-1]
                points.append(
                    Point(last.lat + rng.uniform(-1e-4, 3e-4), last.lon + rng.uniform(-1e-4, 3e-4))
                )
            tolerance = rng.choice([2, 10, 40])
            kept = simplify_route(points, tolerance)
            spots = [points.index(p) for p in kept]
            self.assertEqual((spots[0], spots[-1]), (0, len(points) - 1))
            self.assertEqual(spots, sorted(set(spots)))
            for left, right in zip(spots, spots[1:]):
                for i in range(left + 1, right):
                    gap = distance_to_path_meters(points[i], [points[left], points[right]])
                    self.assertLessEqual(gap, tolerance + 1e-6)


def request_input(pairs, **extra):
    return {"geojson": {"type": "LineString", "coordinates": pairs}, **extra}


class GeojsonRequestTests(FolderCase):
    example = [[-122, 37], [-121, 38]]
    body = {
        "paths": [
            {"color": "red", "points": [{"lat": 37, "lon": -122}, {"lat": 38, "lon": -121}]}
        ]
    }

    def test_examples(self):
        data = request_input(self.example, colors=["red", "blue"])
        self.assertEqual(build_geojson_request(data), self.body)
        self.assertEqual(build_geojson_request(request_input([])), {"paths": []})
        self.assertEqual(build_geojson_request(request_input([[1, 2]])), {"paths": []})

    def test_feature_and_default_colors(self):
        pairs = [[0, i / 100] for i in range(32)]
        feature = {"type": "Feature", "geometry": {"type": "LineString", "coordinates": pairs}}
        paths = build_geojson_request({"geojson": feature})["paths"]
        self.assertEqual([p["color"] for p in paths], ["red", "blue", "red", "blue"])
        self.assertEqual([len(p["points"]) for p in paths], [11, 11, 11, 2])

    def test_reported_size(self):
        paths = build_geojson_request(request_input([[0, i / 1000] for i in range(495)]))["paths"]
        self.assertEqual([len(p["points"]) for p in paths], [11] * 49 + [5])

    def test_limits(self):
        self.assertEqual(len(build_geojson_request(request_input([[0, 0]] * 100_000))["paths"]), 10_000)
        build_geojson_request(request_input(self.example, colors=["red"] * 100))
        for data in (
            request_input([[0, 0]] * 100_001),
            request_input(self.example, colors=["red"] * 101),
            request_input(self.example, colors=[]),
            request_input(self.example, colors="red"),
            request_input(self.example, colors=[1]),
        ):
            with self.assertRaises(ValueError):
                build_geojson_request(data)

    def test_bad_input(self):
        for data in (
            [],
            {},
            {"geojson": {"type": "Point", "coordinates": [0, 0]}},
            {"geojson": {"type": "Feature"}},
            request_input(None),
            request_input([[0]]),
            request_input([[0, 0, 5]]),
            request_input([[0, 91]]),
            request_input([["0", 0]]),
            request_input([[float("inf"), 0]]),
        ):
            with self.subTest(data=data), self.assertRaises(ValueError):
                build_geojson_request(data)

    def test_random_against_one_segment_at_a_time(self):
        rng = random.Random(13)
        for _ in range(200):
            pairs = [[rng.randrange(-180, 181), rng.randrange(-90, 91)] for _ in range(rng.randrange(0, 40))]
            colors = ["red", "blue", "green"][: rng.randrange(1, 4)]
            expected = [
                (colors[(i // 10) % len(colors)], pairs[i], pairs[i + 1])
                for i in range(len(pairs) - 1)
            ]
            actual = []
            for path in build_geojson_request(request_input(pairs, colors=colors))["paths"]:
                spots = [[p["lon"], p["lat"]] for p in path["points"]]
                self.assertLessEqual(len(spots), 11)
                actual += [(path["color"], a, b) for a, b in zip(spots, spots[1:])]
            self.assertEqual(actual, expected)

    def test_live_form_posts_and_saves(self):
        api = FakeApi(HttpResponse(200, PNG))
        output = self.path("map.png")
        data = request_input(self.example, api_url=URL, output_file=output)
        self.assertEqual(render_geojson_request(data, transport=api), self.body)
        self.assertEqual(api.requests[0].method, "POST")
        self.assertEqual(json.loads(api.requests[0].body), self.body)
        self.assertEqual(api.timeouts, [30])
        with open(output, "rb") as handle:
            self.assertEqual(handle.read(), PNG)

    def test_one_of_the_two_sends_nothing(self):
        for extra in ({}, {"api_url": URL}, {"output_file": self.path("map.png")}):
            api = FakeApi()
            data = request_input(self.example, **extra)
            self.assertEqual(render_geojson_request(data, transport=api), self.body)
            self.assertEqual(api.requests, [])
        self.assertEqual(os.listdir(self.folder), [])
        with self.assertRaises(ValueError):
            render_geojson_request(request_input(self.example, api_url=5), transport=FakeApi())


class LandmarkLineTests(unittest.TestCase):
    def test_examples(self):
        data = {"path": [[0, 0], [0, 2]], "landmarks": [[0, 1], [0, 2]]}
        self.assertEqual(landmark_distance_lines(data), ["111.194927", "0.000000"])
        self.assertEqual(landmark_distance_lines({"path": [[0, 0]], "landmarks": [[0, 0]]}), ["0.000000"])
        self.assertEqual(landmark_distance_lines({"path": [[0, 0]], "landmarks": []}), [])

    def test_latitude_comes_first(self):
        # One degree of longitude at latitude 60 is about 55.6 km.
        data = {"path": [[60, 1]], "landmarks": [[60, 0]]}
        self.assertAlmostEqual(float(landmark_distance_lines(data)[0]), 55.597, places=2)

    def test_limits(self):
        spot = [0, 0]
        self.assertEqual(len(landmark_distance_lines({"path": [spot] * 10_000, "landmarks": [spot]})), 1)
        self.assertEqual(len(landmark_distance_lines({"path": [spot], "landmarks": [spot] * 10_000})), 10_000)
        at_limit = {"path": [spot] * 1000, "landmarks": [spot] * 1000}
        self.assertEqual(len(landmark_distance_lines(at_limit)), 1000)
        for path, landmarks in ((0, 0), (0, 1), (10_001, 0), (1, 10_001), (1001, 1000)):
            with self.subTest(path=path, landmarks=landmarks), self.assertRaises(ValueError):
                landmark_distance_lines({"path": [spot] * path, "landmarks": [spot] * landmarks})

    def test_bad_input(self):
        for data in (
            [],
            {"path": [[0, 0]]},
            {"path": [[91, 0]], "landmarks": []},
            {"path": [[0, 0, 0]], "landmarks": []},
            {"path": [[0, 0]], "landmarks": [[0]]},
        ):
            with self.subTest(data=data), self.assertRaises(ValueError):
                landmark_distance_lines(data)

    def test_random_against_another_formula(self):
        rng = random.Random(17)

        def anywhere():
            return [rng.uniform(-90, 90), rng.uniform(-180, 180)]

        for _ in range(100):
            path = [anywhere() for _ in range(rng.randrange(1, 20))]
            landmarks = [anywhere() for _ in range(rng.randrange(0, 5))]
            got = landmark_distance_lines({"path": path, "landmarks": landmarks})
            self.assertEqual(len(got), len(landmarks))
            for line_text, place in zip(got, landmarks):
                want = min(slow_distance(Point(*place), Point(*p)) for p in path) / 1000
                self.assertRegex(line_text, r"^[0-9]+\.[0-9]{6}$")
                self.assertAlmostEqual(float(line_text), want, delta=1e-4)


class CoordinateCsvTests(unittest.TestCase):
    want = [[37.7749, -122.4194], [37.775, -122.418]]

    def test_both_column_sequences(self):
        first = "longitude,latitude\n-122.4194,37.7749\n-122.4180,37.7750\n"
        second = "latitude,longitude\n37.7749,-122.4194\n37.7750,-122.4180\n"
        self.assertEqual(parse_coordinate_csv(first), self.want)
        self.assertEqual(parse_coordinate_csv(second), self.want)

    def test_quotes_blank_lines_and_byte_order_mark(self):
        text = '\ufeff\n"latitude", longitude \r\n\r\n"37.7749","-122.4194"\r\n   \n37.775,-122.418'
        self.assertEqual(parse_coordinate_csv(text), self.want)
        self.assertEqual(parse_coordinate_csv("latitude,longitude\n"), [])

    def test_record_limit(self):
        head = "latitude,longitude\n"
        self.assertEqual(len(parse_coordinate_csv(head + "0,0\n" * 100_000)), 100_000)
        with self.assertRaises(ValueError):
            parse_coordinate_csv(head + "0,0\n" * 100_001)

    def test_bad_input(self):
        head = "latitude,longitude\n"
        for text in (
            "",
            "lat,lon\n1,1\n",
            "latitude,longitude,time\n",
            "latitude,latitude\n",
            head + "1\n",
            head + "1,2,3\n",
            head + "x,1\n",
            head + "91,0\n",
            head + '"1,2\n',
            head + '"1"2,3\n',
        ):
            with self.subTest(text=text), self.assertRaises(ValueError):
                parse_coordinate_csv(text)

    def test_random_text(self):
        rng = random.Random(19)
        for _ in range(200):
            want = [[rng.uniform(-90, 90), rng.uniform(-180, 180)] for _ in range(rng.randrange(0, 15))]
            flip = rng.random() < 0.5
            names = ["latitude", "longitude"]
            rows = [names[::-1] if flip else names]
            for lat, lon in want:
                cells = [repr(lat), repr(lon)]
                cells = cells[::-1] if flip else cells
                rows.append([f'"{c}"' if rng.random() < 0.3 else c for c in cells])
            text = "".join(",".join(row) + "\n" + "\n" * rng.randrange(2) for row in rows)
            self.assertEqual(parse_coordinate_csv(text), want)


class AdversarialInputTests(unittest.TestCase):
    def test_token_that_cannot_go_into_a_header(self):
        def transport(request, timeout):
            self.fail("nothing may be sent")

        with self.assertRaises(ValueError) as caught:
            request_image("https://maps.invalid/render", token="s3cr\u20act", transport=transport)
        self.assertNotIn("s3cr", repr(caught.exception))

    def test_address_that_is_not_http(self):
        for url in ("file:///dev/null", "ftp://maps.invalid/x", "maps.invalid/render", ""):
            with self.subTest(url=url), self.assertRaises(ValueError):
                request_image(url)

    def test_point_exactly_at_the_tolerance_is_dropped(self):
        a, b = Point(47.0, -122.0), Point(47.001, -122.0)
        self.assertEqual(simplify_route([a, a, b], 0), [a, b])

    def test_only_cr_and_lf_end_a_csv_record(self):
        for separator in ("\x0c", "\x0b", "\x1c", "\u2028"):
            with self.subTest(separator=repr(separator)), self.assertRaises(ValueError):
                parse_coordinate_csv(f"latitude,longitude\n1,2{separator}3,4\n")
        for end in ("\n", "\r\n", "\r"):
            text = end.join(["latitude,longitude", "1,2", "3,4"])
            self.assertEqual(parse_coordinate_csv(text), [[1.0, 2.0], [3.0, 4.0]])


class WholeScriptTests(FolderCase):
    def test_route_map_with_landmarks(self):
        pairs = [[-122.31, 47.57 + i / 1000] for i in range(23)]
        route = self.write("ride-simple.json", geojson(pairs))
        places = self.write("landmarks.json", [{"name": "Park", "lat": 47.5751, "lon": -122.3}])
        api = FakeApi(HttpResponse(200, PNG))
        output = self.path("bikemap3.png")
        payload = make_route_map(route, output, URL, BASE, "test-token", places, transport=api)
        with open(output, "rb") as handle:
            self.assertEqual(handle.read(), PNG)
        self.assertEqual(json.loads(api.requests[0].body), payload)
        self.assertEqual([len(p["positions"]) for p in payload["paths"]], [11, 11, 3])
        self.assertEqual(
            [m["label"] for m in payload["markers"]], ["Start", "Stripe", "Park", "Near Park"]
        )
        self.assertEqual(payload["markers"][3]["coord"]["lat"], pairs[5][1])

    def test_failure_writes_nothing(self):
        route = self.write("a.json", {"coordinates": [[0, 0], [1, 1]]})
        output = self.path("out.png")
        with self.assertRaises(MapApiError):
            make_route_map(route, output, URL, BASE, transport=FakeApi(HttpResponse(400, b"no")))
        self.assertFalse(os.path.exists(output))


if __name__ == "__main__":
    unittest.main()
