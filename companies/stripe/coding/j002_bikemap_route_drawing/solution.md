# j002: solution

**Clarifying questions:**

- Is each pair latitude first or longitude first, and does the API use the same order?
- Does the API take named `lat` and `lon` fields or bare pairs?
- Does the server draw the route, or do I draw on the returned image?
- Which method and which authorization header does the API expect, and where is the sample request?
- Does "every ten" count line segments or points?
- Is the landmark distance measured to recorded points or to the drawn line?
- May I use `requests` and look at its documentation?
- Does the output name the list `positions` or `points`, and which colors apply?
- Do you want meters or kilometers, and how many decimals?

**Brute force:** There is little to search in Tasks 1 to 3. The simple way to draw is one path entry for each segment, which gives $n-1$ paths. It is correct, but it stores almost $2n$ positions and makes the payload larger. For Task 4, compare each of $m$ landmarks with each of $n$ track points. This takes $O(mn)$ time and $O(1)$ extra space.

**Optimal approach:** Keep one internal type, `Point(lat, lon)`, and convert only at the edges. `load_route` turns the file order into `Point`, and `format_position` turns `Point` into the shape that the API wants. A swapped pair can then come from only two small places.

The key insight for Task 3 is that colors belong to segments. Segment $i$ joins points $i$ and $i+1$, so $n$ points have $n-1$ segments. A path with ten segments needs eleven points. Path $k$ therefore takes the slice from $10k$ to $10k+10$ inclusive, and the next path starts on the point where this one ends. The loop runs over `range(0, n - 1, 10)`, so a short last group is still drawn and a path with one point never appears.

Task 2 is one HTTP call with four checks. Send the payload as JSON once. Set a timeout. Check the status. Then check that the bytes are an image, and write them in binary mode.

Task 4 is a plain minimum over the track points. I keep the $O(mn)$ scan for one ride, because 20 landmarks and 5,000 points are only 100,000 distance calls. An index is worth its code only for many landmarks.

**Why it is optimal:** Every coordinate must be read and must appear in the payload, so Tasks 1 and 3 need at least $n$ steps, and the code uses $O(n)$. Without an index or any known structure in the points, one nearest-point query must look at every track point, because an unread point could be the closest one. The scan does exactly that. With many landmarks, a spatial index can beat $O(mn)$, so the scan is a choice for this size.

**Complexity:** Loading, markers, paths and speeds take $O(n)$ time and space when each coordinate pair or row has a bounded size. The loaders read extra columns and extra values before they ignore them, so in general the loading cost grows with the size of the file. The total number of stored positions is $(n-1) + \lceil (n-1)/10 \rceil$ for $n \ge 2$. Landmarks take $O(mn)$ time. In practice the network call takes most of the run time.

**Variants:**

- **Server-rendered route:** `build_route_payload` copies the base payload and adds `markers` and `paths`. The copy matters, because the base is used again for the next task. Line thickness would be one more key on each path, and its name comes from the API documentation.
- **Local drawing:** `project_to_pixel` gives pixel positions, and Pillow draws them. I ran the code below with Pillow 12.2.0 on a plain test image, and the picture was correct. It is not part of the unit tests, because the bank uses only the standard library.

```python
import io
from PIL import Image, ImageDraw
from solution import project_to_pixel

def draw_route_locally(image_bytes, points, center, zoom, out_path):
    with Image.open(io.BytesIO(image_bytes)) as source:
        image = source.convert("RGB")  # a palette image would refuse color names
    pen = ImageDraw.Draw(image)
    pixels = [project_to_pixel(p, center, zoom, *image.size) for p in points]
    for number, start in enumerate(range(0, len(pixels) - 1, 10)):
        color = ("blue", "brown")[number % 2]
        pen.line(pixels[start : start + 11], fill=color, width=4)
    ends = ((pixels[0], "Start", "white"), (pixels[-1], "Stripe", "blue"))
    for (x, y), label, color in ends:
        pen.ellipse((x - 6, y - 6, x + 6, y + 6), fill=color, outline="black")
        pen.text((x + 9, y - 6), label, fill="black")
    image.save(out_path)
```

- **GeoJSON:** The loader checks that the first feature is a `LineString`, and it reads longitude first whatever the caller says.
- **CSV:** `csv.DictReader` finds columns by name, so extra columns and a changed column order do no harm. The error names the line, which saves time during the round.
- **Distance to the drawn line:** Around the landmark, treat the map as flat. Multiply longitude differences by $\cos(\text{latitude})$, because a degree of longitude gets shorter toward the poles. Find the closest position on each segment, hold it between the two ends, and measure to it with haversine. This takes $O(n)$ for each landmark. The flat map is an approximation, so it needs short segments.
- **Speed:** Divide the distance of each leg by its time. The average speed is the total distance over the total time. It is not the mean of the leg speeds, because long legs last longer.

With the `requests` library, Task 2 is short. I did not run this snippet.

```python
reply = requests.post(url, json=payload, headers={"Authorization": f"Bearer {token}"}, timeout=10)
reply.raise_for_status()
with open("bikemap2.png", "wb") as handle:
    handle.write(reply.content)
```

- **Variant 7, request body from GeoJSON:** `build_geojson_request` checks the layout, swaps each `[lon, lat]` pair into a `Point`, reuses `alternating_paths`, and renames `positions` to `points`. It takes $O(n)$ time. `render_geojson_request` adds the POST only when both `api_url` and `output_file` are present, so tests and dry runs need no network.
- **Variant 8, fixed output:** `landmark_distance_lines` is the Task 4 scan with kilometers and six decimals. It takes $O(mn)$ time, and the limit keeps $mn$ at one million. The pairs here are latitude first, which is the reverse of GeoJSON. One degree on the equator is $6371 \cdot \pi / 180 \approx 111.194927$ km, which checks the first example.
- **Variant 9, CSV text:** `parse_coordinate_csv` reads with the `csv` module, so quoted numbers work. It takes each value by its column name, so a swapped header changes nothing. It takes $O(n)$ time.

To read standard input for Variant 8 or 9, the wrapper is short. I did not run these lines.

```python
for line in landmark_distance_lines(json.load(sys.stdin)):
    print(line)
print(json.dumps(parse_coordinate_csv(sys.stdin.read())))
```

**Follow-ups:**

1. **Thousands of coordinates:** At a fixed zoom, many neighboring points fall on the same pixel. I would simplify the route before I send it. `simplify_route` uses the Ramer-Douglas-Peucker method. It draws a chord from the first to the last point, finds the point farthest from the chord, and splits there when that point is beyond the tolerance. A tolerance near one pixel should be hard to see. At zoom 13 and latitude 47.6 one pixel covers about 13 meters. The worst case is $O(n^2)$ time, so for very long rides I would first cut the ride into blocks. I use a stack, because the recursion can reach a depth close to $n$. The color rule counts original segments, so I would build the ten-segment groups first and simplify inside each group. For many landmarks I would add a grid or a k-d tree over the track points.
2. **A service for many people:** The upload endpoint checks the file, stores the ride and returns a job id. Workers take jobs from a queue, call the map API and write images to object storage. The client polls the job or gets a callback. I would cache images under a hash of the normalized payload plus a style version, because the same payload should give the same image. A shared rate limiter protects our quota with the map provider, and a limit for each user keeps one person from using all of it. The provider token stays in a secret store on the server. Rides show where people live, so access checks, short-lived image links and a deletion path are part of the first version. I would watch the queue age, the provider error rate, the cache hit rate and the 99th percentile latency.
3. **A slow or failing API:** Each request has a timeout. A lost connection, a 429 and a 5xx get a few retries with growing waits. A 400 or 401 fails at once, because the same request would fail again, and the error shows the start of the reply body. Retrying this POST is safe because it only renders an image. In production I would add random jitter, follow the `Retry-After` header, set one deadline for all attempts, and stop calling for a while after many failures. The service can still show the ride without the map.
4. **Tests:** The payload builders are pure functions, so I test them with exact data at 0, 1, 2, 10, 11, 12 and 26 points. The network sits behind one function, so a fake can play back a 500, a timeout, a 401 and a 200 with a JSON error. I check the sent method, headers and body. I compare the nearest point with a second distance formula on random data. One optional smoke test calls the real API and checks the image size. I would open one image by hand, because only a person sees that the route is in the wrong city.

**Pitfalls:**

- Swapped coordinates often give no error. The range check catches Seattle, because -122 is not a latitude. It does not catch a place such as Paris, where both values are valid either way.
- Slicing ten points for ten segments leaves a gap between two colors.
- In `requests`, `data=payload` form-encodes the dictionary. `json=json.dumps(payload)` encodes it twice. When both `data` and `json` are passed, `json` is ignored.
- The image is in `response.content`. The `.text` and `.json()` forms are wrong for binary data, and the file must be opened with `"wb"`.
- Saving before the status check writes an error message into a file named `.png`.
- `urllib` raises an exception for a 4xx or 5xx status, and `requests` does not until you call `raise_for_status()`.
- `json.load` accepts `NaN` and `Infinity`, so a range check is needed. A comparison such as `-90 <= value <= 90` refuses both.
- Image y grows downward and latitude grows upward.
- The order flips between variants. GeoJSON in Variant 7 is longitude first, and the arrays of Variant 8 are latitude first.
- `haversine_meters` returns meters, and Variant 8 prints kilometers.
- Never print the token, and never put it in an error message. A server may repeat a refused token in its reply, so hide it before you show the reply body.
- `urllib` follows a 301, 302 or 303 reply to a POST by sending a GET without the body, and it passes the `Authorization` header on. The code reports the redirect and stops.
- Authorization headers and JSON parsing cost many candidates more than five minutes. Practice both before the round.

**About the round:** In one report of the four-part SDE-2 version, about 3.5 of the 4 parts was a passing result. AI tools are not allowed here, even when another round allows them, so ask what is permitted. The interviewer may give little feedback, and the supplied library documentation can be long with examples that do not fit. Read the starter code first, say where the next change goes, and recover openly when a guess is wrong. To prepare, run the whole path against a public practice API, and write snippets for a bearer-token request, saving bytes, drawing with Pillow, Unix times and slicing JSON or CSV.

**How to say it in the interview:**

1. "I will read the task list and the sample request first. Then I will load the file and print ten points, so that we agree on the coordinate order."
2. "I keep one Point type with named fields. I convert at the file and at the API, and nowhere else."
3. "For the base map I send the sample payload, check the status, write the bytes, and open the image before I go on."
4. "Colors change every ten segments. Ten segments need eleven points, so neighboring paths share a point. I will test 11, 12 and 26 points."
5. "For landmarks I take the minimum haversine distance over the track points. Do you want the distance to the line between points? That is a small change to one function."
