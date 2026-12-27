# j005: Data center request router (REGISTER, SET_HEALTHY, DISTANCE, ROUTE)

**Kind:** coding. **Topic:** spatial structures (k-d tree, quadtree, geohash, nearest neighbor). **Roles:** SWE. **Level:** untagged. **Round:** online assessment on HackerRank, 60 minutes. **Reported month:** Nov 2026. **Mentions:** 12. **Difficulty:** medium.

**Source:** a reported Stripe interview (Nov 2026). The full question page was available, with its examples and a sample program. The page shows no numbered variants and no follow-ups. The sections below say which items are mine.

## Problem

You are building the control program of a request router. The router knows a set of data centers around the world and sends each client request to one of them. Your program reads text commands from standard input and prints one line for each command.

Each data center has these fields:

| Field | Meaning |
|---|---|
| `name` | unique text label |
| `lat`, `lon` | position in degrees |
| `capacity` | the most requests it can hold, a whole number above 0 |
| `healthy` | true or false, and true at the start |
| `load` | how many requests were routed to it, and 0 at the start |

If a command fails any check, print `ERROR` and leave everything as it was. The task grows in three parts, and each part keeps the earlier commands.

**Part 1: registration and health**

- `REGISTER <name> <lat> <lon> <capacity>` adds a data center and prints `OK`. It fails for a coordinate out of range, a capacity of 0 or less, or a name that is already used.
- `SET_HEALTHY <name> <true|false>` sets the health and prints `OK`. It fails for an unknown name. The load stays the same when the health changes.

**Part 2: distance**

- `DISTANCE <lat1> <lon1> <lat2> <lon2>` prints the great-circle distance in km, rounded to the nearest whole number. It fails when any coordinate is out of range.
- The prompt asks for the Haversine formula with an Earth radius of $R = 6371$ km. With angles in radians, latitudes $\varphi$ and longitudes $\lambda$:

$$a = \sin^2\frac{\Delta\varphi}{2} + \cos\varphi_1 \cos\varphi_2 \sin^2\frac{\Delta\lambda}{2}, \qquad d = 2R \cdot \mathrm{atan2}(\sqrt{a}, \sqrt{1-a})$$

**Part 3: routing**

- `ROUTE <lat> <lon>` handles one request from a client at that point. It fails when the client coordinate is out of range.
- Unhealthy data centers are ignored. The others are the candidates. They are ordered by distance from the client, nearest first, and equal distances are ordered by name.
- The first candidate with `load < capacity` takes the request, and its load grows by 1.
- The output is `<name> <km> <candidates>`. The candidates are all the healthy names in order, joined by commas without spaces, including the full ones.
- If every candidate is full, the output is `None <candidates>`, and no distance is printed.

In this bank, the required names are:

- `haversine_km(lat1, lon1, lat2, lon2)` returns the rounded distance as an `int`. `exact_distance_km` takes the same arguments and returns the unrounded `float`. Both raise `ValueError` for a bad coordinate.
- `Router` has the methods `register`, `set_healthy`, `distance` and `route`. Each one returns its output line.
- `Router.execute(line)` runs one text command and returns its output line.
- `run_commands(lines, router=None)` returns the list of output lines, and `main()` connects it to standard input and output.

## Examples

Both examples come from the source.

| Command | Output | Reason |
|---|---|---|
| `REGISTER us-west 38 -122 100` | `OK` | |
| `REGISTER us-east 41 -74 150` | `OK` | |
| `REGISTER us-west 50 -100 50` | `ERROR` | The name is taken. |
| `REGISTER invalid-node 91 0 100` | `ERROR` | The latitude is above 90. |
| `REGISTER invalid-cap 0 0 0` | `ERROR` | The capacity is 0. |
| `SET_HEALTHY us-east false` | `OK` | |
| `SET_HEALTHY fake-node true` | `ERROR` | The name is unknown. |
| `DISTANCE 38 -122 41 -74` | `4080` | |
| `DISTANCE 0 0 0 0` | `0` | |
| `DISTANCE 91 0 0 0` | `ERROR` | The latitude is above 90. |

The second example starts with an empty router:

| Command | Output | Reason |
|---|---|---|
| `REGISTER node-A 0 0 1` | `OK` | |
| `REGISTER node-B 0 0 1` | `OK` | |
| `REGISTER node-C 10 10 100` | `OK` | |
| `SET_HEALTHY node-C false` | `OK` | |
| `ROUTE 0 0` | `node-A 0 node-A,node-B` | node-C is unhealthy. The other two tie at 0 km, and node-A comes first by name. |
| `ROUTE 0 0` | `node-B 0 node-A,node-B` | node-A is full. |
| `ROUTE 0 0` | `None node-A,node-B` | Both are full. |

I wrote this third example. Start again with an empty router and register `far 0 20 5`, `near 0 1 2` and `mid 0 10 1`. Four calls of `ROUTE 0 0` print `near 111`, `near 111`, `mid 1112` and `far 2224`, and each line ends with `near,mid,far`.

## Constraints

- The latitude range is $[-90, 90]$ and the longitude range is $[-180, 180]$. Both ends are allowed.
- The Earth radius is 6371 km.
- The source gives no limit on the number of commands or data centers.
- The time limit is 60 minutes. Two reports call the prompt long and say that reading speed matters.
- Code quality is reviewed too, so passing every test does not guarantee the next round.

## Variants

The source sets no variants. It does mention the other tie reading in variant 1 as a point to confirm. Variant 2 is mine.

1. **Exact ranking:** `Router(exact_ranking=True)` orders the candidates by the unrounded distance. It still prints the rounded one.
2. **Release:** `ReleasingRouter` also understands `RELEASE <name>`, which means that one request at that data center has finished. It lowers the load by 1 and prints `OK`. It prints `ERROR` for an unknown name or a load of 0. An unhealthy data center can still release requests.

## Follow-ups

The source shows no follow-ups. These are the ones I would expect.

1. The printed candidate list is no longer needed, and there are many data centers. How do you make `ROUTE` faster?
2. Many threads call `ROUTE` at once. How do you keep the load at or below the capacity?
3. The router runs on several machines. Where does the load live?
4. How would you detect that a data center is unhealthy, and what happens to its requests?
5. The nearest data center fills up first. How would you spread the traffic better?
6. How would you test this program?

## Assumptions

1. **Ties:** Two data centers tie when their rounded distances are equal, and then the name decides. The page's rule does not say which distance to compare, but its sample program compares the rounded one. The page says to confirm this point, and variant 1 gives the other reading.
2. **Name order:** Names are compared as text, character by character, so `n10` comes before `n9`, and capital letters come before small ones. Names are case-sensitive.
3. **No healthy data center:** `ROUTE` prints `None` and one space, because the candidate list is empty. The page's examples do not show this case, but its sample program prints that space. The page says to check whether the grader expects that space. Many graders ignore spaces at the end of a line.
4. **Edges:** The ends of both coordinate ranges are valid. A capacity of 1 is valid. A data center is full when its load equals its capacity.
5. **Bad lines:** An unknown command, a wrong number of arguments and an unreadable argument all print `ERROR`. The sample program ignores extra arguments, but I reject them.
6. **Blank lines:** A blank line holds no command, so `run_commands` skips it without output. `execute` returns `ERROR` for it, because it must return something.
7. **Numbers:** A coordinate is a plain decimal such as `38`, `-122.5` or `.5`, with ASCII digits. Exponents, `nan` and `inf` print `ERROR`. A capacity is a whole number, so `1.5` prints `ERROR`.
8. **Health words:** `true` and `false` are accepted in any letter case. Any other word prints `ERROR`. The sample program treats every other word as false, which would turn a typing mistake into an outage.
9. **Command words:** They must be in capital letters.
10. **Rounding:** Python's `round` sends an exact half to the even number. The sample program uses the same function.
11. **Special names:** A name may contain a comma or be the word `None`. The output line is then ambiguous, so I would raise this with the interviewer.
12. **Same health again:** Setting the health to its current value prints `OK`.
13. **Mention count:** The listing shows 12 related discussions, and the trend report for the fourth quarter counts 8. I use 12.
