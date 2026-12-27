# j002: Bikemap integration: map API calls and route drawing

**Metadata:** kind coding | topic spatial structures (k-d tree, quadtree, geohash, nearest neighbor) | difficulty medium | role SWE | level untagged, with one SDE-2 version and one report from a senior loop | round onsite integration, 60 minutes, no AI tools | last reported Nov 2026 | mentions 19 (one trend guide counts about 12 for Q1 2026, and another counts 6 for Q4 2026)

**Source:** a reported Stripe interview (Nov 2026). The task list was available in full. The API address, the complete payload schema and the formula for Task 5 were not. Three later pages (reported Oct 2026) restate single parts with their own practice formats, and they are Variants 7 to 9.

## Problem

You receive a starter folder with a recorded bike ride and a task list. You write a script on your own machine and share your screen. The script reads the ride, calls a map API over HTTP, and saves map images that show more of the ride at each step. Any language is accepted. Speed matters, because most candidates finish 3 of the 5 tasks.

**Task 1, read the ride:** Load the JSON file at a given path, keep the first N coordinates (N is usually 10) and print them. Find out whether each pair starts with the latitude or with the longitude, because every later task depends on it. A missing file and a badly formed file must both be handled.

**Task 2, get a base map:** Send an authenticated HTTP request to the map API and save the image from the reply to disk. The base map is centered on the Stripe office.

**Task 3, draw the route:** Make the same map again with the Task 1 points on it, and join neighboring points with straight lines. One reported version states these exact rules:

- The first coordinate gets a white marker labeled `Start`, and the last one gets a blue marker labeled `Stripe`.
- The first ten line segments form a blue path, the next ten form a brown path, and the two colors keep alternating until every coordinate is used.

**Task 4, add landmarks:** Read a second JSON file that lists landmarks. For each landmark, find the nearest point of the track, and mark both the landmark and that point on the map.

**Task 5, speed:** Compute speed or timing for the ride. Candidates rarely reach it.

**Interface for practice:** The source gives no function names, so these are mine. `Point(lat, lon)`, `Landmark(name, point)` and `Nearest(index, meters)` are named tuples.

| Task | Function | Result |
|---|---|---|
| 1 | `make_point(lat, lon)` | a checked `Point` |
| 1 | `load_route(path, order="lonlat")` | all track points in file order |
| 1 | `first_points(points, count=10)` | at most `count` points from the start |
| 2 | `request_image(url, payload=None, token=None, transport=..., timeout=10.0, max_attempts=3, base_delay=0.5, sleep=time.sleep)` | the image bytes |
| 2 | `urllib_transport(request, timeout)` | the reply to one real HTTP request |
| 2 | `save_image(path, data)` | nothing, and the bytes are on disk |
| 3 | `format_position(point, shape="object")` | the point as the API wants it |
| 3 | `route_markers(points, shape="object")` | the two marker entries |
| 3 | `alternating_paths(points, segments_per_path=10, colors=("blue", "brown"), shape="object")` | the path entries |
| 3 | `build_route_payload(base, points, shape="object")` | a new payload with `markers` and `paths` |
| 4 | `load_landmarks(path)` | all landmarks in file order |
| 4 | `haversine_meters(a, b)` | the great-circle distance in meters |
| 4 | `nearest_track_point(place, points)` | a `Nearest` |
| 4 | `add_landmark_markers(payload, landmarks, points, shape="object")` | a new payload with more markers |
| 5 | `leg_speeds_kmh(points, times)` | one speed for each leg |
| 5 | `average_speed_kmh(points, times)` | one speed for the ride |
| all | `make_route_map(route_path, output_path, url, base, token=None, landmarks_path=None, shape="object", transport=...)` | the payload that was sent |

A transport stands in for the network in the tests. It takes `HttpRequest(method, url, headers, body)` and a timeout, and it returns `HttpResponse(status, body)`. It raises `OSError` when no reply arrives.

## Examples

**From the source:**

1. A plain ride file is an object with a `coordinates` list. Task 1 prints each item of `data["coordinates"][:10]`.
2. The map parameters of Task 2 are `{"center": {"lat": 47.579, "lon": -122.31}, "width": 400, "height": 600, "zoom": 13}`. They are sent as a JSON body, and the binary reply is saved as `bikemap2.png`.
3. A marker entry has the keys `color`, `label` and `coord`. A path entry has the keys `color` and `positions`, and `positions` is an ordered list.

**Mine:**

4. A ride with 26 points has 25 segments. It gives a blue path with 11 positions, a brown path with 11 positions and a blue path with 6 positions.
5. A ride with 11 points gives one blue path with 11 positions. A ride with 12 points adds a brown path with 2 positions.
6. The pair `[-122.31, 47.57]` read as `"latlon"` is an error, because no latitude is below -90.
7. The replies 500, timeout, 200 with a PNG give a success after three requests, with waits of 0.5 and 1.0 seconds between them.
8. The track is (1, 0), (0, 1), (0, -1), (0, 1) as (lat, lon), and the landmark is at (0, 0.5). The answer is index 1, about 55.6 km away.

**From the three later pages (their practice formats):**

9. Variant 7 takes `{"geojson":{"type":"LineString","coordinates":[[-122,37],[-121,38]]},"colors":["red","blue"]}`. It returns `{"paths":[{"color":"red","points":[{"lat":37,"lon":-122},{"lat":38,"lon":-121}]}]}`.
10. Variant 7 returns `{"paths":[]}` for an empty coordinate list.
11. Variant 7 makes 50 groups from 495 points. The first 49 have 10 segments each, and the last has 4 segments (5 points).
12. Variant 8 takes `{"path": [[0, 0], [0, 2]], "landmarks": [[0, 1], [0, 2]]}` and gives `111.194927` and then `0.000000`.
13. Variant 8 takes `{"path": [[0, 0]], "landmarks": [[0, 0]]}` and gives `0.000000`.
14. Variant 9 reads the header `longitude,latitude` with the rows `-122.4194,37.7749` and `-122.4180,37.7750`. It gives `[[37.7749, -122.4194], [37.775, -122.418]]`.
15. Variant 9 gives the same result for the header `latitude,longitude` with the rows `37.7749,-122.4194` and `37.7750,-122.4180`.

## Constraints

- The task list states no size limits. The practice code should handle tens of thousands of points. Variants 7 to 9 state their own limits.
- A latitude lies in [-90, 90], and a longitude lies in [-180, 180]. Both ends are allowed.
- Distances use a sphere with a radius of 6,371,000 meters.
- The time budget is 45 to 60 minutes.
- An unreadable or badly formed input file raises `RouteFileError`, which is a `ValueError`. A map request without a usable image raises `MapApiError`, whose `status` is `None` when no reply arrived. Every other bad argument raises `ValueError`.
- The Assumptions section at the end settles every detail that the tests check.

## Variants

**Variant 1, the server draws the route:** This is a common form, and the interface above follows it. The starter code holds a JSON payload. Task 2 sends it with POST, writes the binary reply to disk, and you open the file to check it. Task 3 adds the coordinates to the same payload and sends it again, and the returned image already shows the path. You may have to set the line color and thickness. Optional extras are other line styles, several routes, more markers, and a route that is split into segments based on the data.

**Variant 2, you draw on the image yourself:** The API returns only the base map, and you draw circles and lines on it with an imaging library. The step that needs care is `project_to_pixel(point, center, zoom, width, height)`, which returns the `(x, y)` pixel of a point. The map uses the Web Mercator projection, and the whole world is `256 * 2**zoom` pixels wide. The center of the map is at the middle of the image, x grows to the east and y grows to the south. For latitude $\varphi$ in radians, the distance from the top of the world map, as a fraction of its height, is $\frac12 - \frac{1}{2\pi}\ln\tan(\frac{\pi}{4}+\frac{\varphi}{2})$.

**Variant 3, GeoJSON input:** The file `ride-simple.json` is a `FeatureCollection`. The track is the `LineString` at `features[0]["geometry"]["coordinates"]`, with longitude first. In this version the payload takes `{"lat": ..., "lon": ...}` objects. In another version it takes `[longitude, latitude]` pairs, so ask which shape applies. The `shape` argument covers both with `"object"` and `"pair"`.

**Variant 4, CSV input and distance to the path (SDE-2, four parts):** Part 1 parses the route from a CSV file with `load_route_csv(path, lat_column="lat", lon_column="lon")`. Part 2 shows a plain map with the source and the destination. Part 3 draws the Part 1 points in alternating blue and brown. Part 4 gives you landmarks and a ready haversine function, and asks for the nearest distance from each landmark to the plotted path. One candidate finished about 3.5 of the 4 parts, explained the rest of Part 4, and got a Hire.

**Variant 5, distance to the drawn line:** `distance_to_path_meters(place, points)` also counts the inside of each segment. The source tells candidates to ask whether this is wanted, and gives no separate task for it.

**Variant 6, short report from a senior loop (Sep 2026):** Only a summary was available, and it does not use the name Bikemap. JSON data holds horizontal and vertical coordinates. You call an open source API to connect the points and draw a map, and you get a sample request body.

The next three variants each come with a fixed input and output form. The report behind them gave no address, field names, file schema or limits, so those forms are practice conventions of the source page. They are not confirmed interview facts.

**Variant 7, request body from GeoJSON with color groups:** You read a bicycle route, build a request for a static map service and save the returned PNG. The reported route has 495 points, so it has 494 segments. The path color changes after every 10 segments.

- **Input:** An object with `geojson`, which is a `LineString` or a `Feature` whose geometry is a `LineString`. The pairs are `[longitude, latitude]`.
- **Colors:** `colors` is a list of 1 to 100 color strings that is used in a cycle. The default is `["red", "blue"]`.
- **Output:** `{"paths": [{"color": ..., "points": [{"lat": ..., "lon": ...}, ...]}, ...]}`.
- **Groups:** A full group holds 10 segments, which is 11 points. Neighbor groups share the boundary point. A shorter last group is kept.
- **Network:** `api_url` and `output_file` are optional. With both, you send the body as JSON in a POST with a 30 second timeout and save the reply as bytes. Otherwise you only build the body.
- **Limits:** 0 to 100,000 points. Zero or one point gives an empty `paths` list. Each pair holds exactly two finite numbers.
- **Functions:** `build_geojson_request(data)` returns the body. `render_geojson_request(data, transport=...)` returns the body and also does the network part when asked.

**Variant 8, landmark distances with fixed output:** The input is one object with `path`, in travel order, and `landmarks`. Every pair is `[latitude, longitude]`. For each landmark, in input order, report the smallest great-circle distance to a recorded route point, in kilometers with six decimals. Segments between points do not count. No landmarks means no output.

- **Limits:** The path holds 1 to 10,000 points and there are 0 to 10,000 landmarks. The product of the two sizes is at most 1,000,000. Route points may repeat.
- **Earth model:** A sphere with a radius of 6371.0 km.
- **Function:** `landmark_distance_lines(data)` returns the output lines as strings.

**Variant 9, coordinates from CSV text:** The text comes from standard input. The header has exactly the columns `latitude` and `longitude`, in either order. Each later nonempty record is one coordinate. CSV quoting applies, blank lines are ignored and every record is valid. The output is `[[latitude, longitude], ...]` with floats, in input order. There are 0 to 100,000 records. `parse_coordinate_csv(text)` returns that list.

## Follow-ups

1. The ride has thousands of coordinates. What do you change? For practice, write `simplify_route(points, tolerance_meters)`. It returns a shorter route that keeps the first and last point, and every dropped point stays within the tolerance of the segment that joins its kept neighbors.
2. Many people should use this as a service. How do you design it?
3. What happens when the API is slow or returns an error?
4. How would you test this code?

## Assumptions

The source leaves these points open. The choices are mine.

1. **Coordinate order:** GeoJSON is longitude first at all times. A plain file is longitude first unless the caller passes `order="latlon"`. The code does not guess the order from the values.
2. **Extra values:** A pair may hold more than two values, and the rest are ignored. Text and booleans are not accepted as JSON numbers.
3. **Empty input:** An empty track loads as an empty list. `first_points` returns what exists when the file is short, and it refuses a negative count.
4. **CSV:** The file has a header row. Spaces around names and values are ignored, and so are blank lines, extra columns and a byte order mark. A number uses ASCII digits, and the error names the file line.
5. **Authentication:** The scheme is not given, so the token goes in `Authorization: Bearer <token>`. No token means no header. A blank token, a token with a line break or a token that is not ASCII raises `ValueError`. The real transport accepts only HTTP and HTTPS addresses.
6. **Method:** A payload means POST with a JSON body. No payload means GET.
7. **Failures:** A lost connection, status 429 and every 5xx status are retried, up to 3 requests in total. The waits are `base_delay` times 1, 2, 4 and so on. Any other status outside 200 to 299 fails at once, and a redirect is reported without being followed. The error message holds the start of the reply body. When the server repeats the token there, `[token]` replaces it.
8. **Image check:** A good reply must start with the PNG or JPEG signature. A 200 reply with anything else fails at once.
9. **Saving:** A failed write leaves an older file unchanged.
10. **Short routes:** `make_route_map` draws every coordinate of the file, as the exact rules of Task 3 ask. To draw only the first N points, call `first_points` before the payload functions. One point gives both markers on the same spot and no path. Markers for an empty route raise `ValueError`. Repeated neighboring points still count as a segment of length zero.
11. **Landmark file:** It is a JSON list of objects with `name`, `lat` and `lon`.
12. **Landmark markers:** The landmark is red with its own name. The nearest track point is green with the label `Near <name>`. They follow the two route markers, in file order.
13. **Nearest point:** Task 4 uses recorded track points. When two distances are equal as computed floating-point values, the smaller index wins.
14. **Distance to the line:** A point on the line has distance zero up to rounding. Beyond an end of a segment, the distance is to that end. A segment takes the short way across the 180 degree meridian. Segments are at most a few kilometers long and are not near a pole.
15. **Tolerance:** A dropped point may lie exactly at the tolerance. A negative tolerance raises `ValueError`.
16. **Task 5:** Each point has a Unix time in seconds, and the times must be strictly increasing. The average speed is the total distance over the total time, so a stop counts. Two equal times raise `ValueError`.
17. **Pixels:** A pixel may lie outside the image. A latitude beyond 85.05112878 degrees north or south raises `ValueError`, because the projection stops there.
18. **Column names:** `load_route_csv` defaults to `lat` and `lon`, and Variant 9 uses `latitude` and `longitude`. Both are practice conventions, so read the header of the real file.
19. **Request shape:** Tasks 2 and 3 use blue and brown with a `positions` key. Variant 7 uses red and blue with a `points` key. Neither is confirmed, so follow the sample request in the starter code.
20. **One point:** Task 3 puts two markers on it and draws no path. Variant 7 has no markers and returns no paths.
21. **Variant 7 network:** The practice code sends the request with the same checks and retries as `request_image`. It accepts a PNG or a JPEG.
22. **Bad input in Variants 7 to 9:** Every broken layout, value or limit raises `ValueError`. The source says that Variant 9 needs no error handling, so these checks are mine. Variant 9 also skips a line of spaces and a byte order mark, and empty text is an error.
23. **Number form:** Variants 7 and 9 return floats, so `37` comes back as `37.0`.
