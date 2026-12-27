# a159: Warehouse robot that avoids people (answer)

The core idea is one rule with two independent enforcers. The robot may drive only as fast as it can stop before a person could reach it. A smart software layer follows this rule smoothly. A separate, simple safety layer cuts the drive if the software is wrong.

**How to spend the time:** Spend 8 minutes on questions, 7 on the stopping distance, 10 on sensors, 10 on the diagram and data structures, 15 on pseudocode, and 10 on failures and tests.

All numbers below are assumptions or follow from assumptions. The source gives none.

**Clarify:**

| Question to ask | Assumed answer |
|---|---|
| Do people and robots share the same aisles? | Yes, all the time. |
| How fast and how heavy is the robot? | Its top speed is 1.5 m/s, and it brakes at 2.0 m/s² fully loaded. |
| Do people wear tags? | Not always, so a tag may help but is never required. |
| Is stopping always safe? | Yes, because the floor is flat and the robot stands on its own. |
| Is there a map? | Yes, for racks and walls. Pallets and carts move. |
| Do we also need to route the fleet? | No. We only ask the fleet service for a new route. |

The targets are:

- The robot is never moving at a speed from which it cannot stop in time, under the stated walking speed.
- The software sees a person at 10 m in open space.
- The safety layer works when the main computer, the network or the person detector has failed.

**Scale:**

*Stopping distance.* This is the calculation that drives the design. Let v be the robot speed, a = 2.0 m/s² the braking rate, T the reaction time, h = 1.6 m/s the walking speed, and C = 0.3 m a margin for measurement error.

```
robot travel  = v*T + v^2 / (2a)
person travel = h * (T + v/a)          person keeps walking until we stop
needed gap D  = robot travel + person travel + C
```

The two layers have different reaction times.

- **Safety layer:** Two lidar scans at 25 Hz take 80 ms, the logic takes 20 ms, and the brake takes 100 ms. The total is T = 0.20 s.
- **Software layer:** One camera frame at 15 Hz takes 67 ms, detection takes 40 ms, tracking takes 10 ms, waiting for the next 10 Hz plan takes up to 100 ms, sending takes 20 ms, and the brake takes 100 ms. The total is 337 ms, so we use T = 0.35 s.

| Speed | Gap for safety layer | Gap for software layer |
|---|---|---|
| 1.5 m/s | 2.68 m | 3.15 m |
| 1.0 m/s | 1.87 m | 2.26 m |
| 0.5 m/s | 1.18 m | 1.50 m |
| 0.4 m/s | 1.06 m | 1.36 m |
| 0.2 m/s | 0.83 m | 1.10 m |
| 0 m/s | 0.62 m | 0.86 m |

At 1.5 m/s the safety figure is 0.30 + 0.56 + 1.52 + 0.30 = 2.68 m. The person's walking is the largest part, so a design that counts only the robot's braking distance is wrong. The software gap is always larger, so the software normally acts first.

*Detection range.* A gentle slowdown at 0.5 m/s² from 1.5 m/s takes 1.5² / (2 x 0.5) = 2.25 m and 3 s. A person walking toward us covers 1.6 x 3 = 4.8 m in that time. The range is 3.15 + 2.25 + 4.8 = 10.2 m, so we ask for about 10 m.

*Data rate per robot.*

- Four color-and-depth cameras: 4 x 640 x 480 x 5 bytes x 15 Hz = 92.2 MB/s.
- One 3D lidar: 32 x 1,024 points x 10 Hz x 16 bytes = 5.2 MB/s.
- Two safety lidars: 2 x 541 points x 25 Hz x 8 bytes = 0.2 MB/s.
- The total is 97.6 MB/s. For 200 robots it is 19.5 GB/s, or about 156 Gbit/s. Raw data therefore stays on the robot.

*Event clips.* If compression gives 10 to 1, a 30 s clip is 97.6 / 10 x 30 = 293 MB. At 5 clips per robot per day, the fleet uploads 200 x 5 x 293 MB = 293 GB per day.

*Encounters.* If a robot meets a person 10 times an hour, the fleet sees 200 x 20 x 10 = 40,000 encounters per day. A detector that misses 1 encounter in 10,000 would miss 4 every day. This is why the detector cannot be the only protection.

**API:** Most interfaces are messages inside the robot. Every message carries a capture time from one shared clock.

```
people_tracks   { stamp, tracks: [Track] }                     15 Hz
drive_request   { stamp, seq, speed, turn_rate, valid_ms }     10 Hz
safety_state    { stamp, state: RUN|SLOW|STOP|LOCKED, cause }  25 Hz

POST /robots/{id}/blocked   { segment_id, reason, since }  -> { new_route | wait }
POST /events                { event_id, robot_id, type, stamp, clip_ref }
GET  /zones/changes?after=v -> closed areas and speed limits
```

A drive request expires after `valid_ms`, which is 200 ms here. A crashed planner therefore leads to a stop. The `event_id` makes an upload retry safe. There is no remote call that can clear a safety stop.

**Data model:**

| Data | Structure | Reason |
|---|---|---|
| Fixed map | 2D grid of racks and walls, plus a graph of aisles | The grid gives fast lookups, and the graph supports rerouting. |
| Local surroundings | Rolling 2D grid, 20 m x 20 m at 5 cm | It has 400 x 400 = 160,000 cells. At 5 bytes each it takes 0.8 MB. |
| Cell | Occupancy score and last-seen time | A cell is free, occupied or unknown. Unknown is never treated as free. |
| Distance to danger | Distance grid computed from occupied cells | One pass over the grid makes each later lookup O(1). |
| People | Hash map from track id to track | A track holds position, velocity, uncertainty, last-seen time and state. |
| Nearby tracks | Small spatial hash with 2 m cells | It limits which detections are compared with which tracks. |
| Recent sensor data | Ring buffer of 60 s | Old data is overwritten, so memory use is fixed. |
| Event queue | Append-only file on the robot | Events survive a restart and a lost network. |

With at most about 50 people in range, a plain list would also work. I would say this and pick the simplest structure first.

**Architecture:**

```
 cameras, 3D lidar          wheel sensors, IMU
        |                          |
        v                          v
 [person detector] ----> [tracker] <--- [robot position]
        |                    |
 [local grid + hidden edges] |
        |                    |
        +------> [planner and speed rule] <--- route, zones (Wi-Fi, optional)
                             |
                       drive_request
                             v
 safety lidars ---> [SAFETY CONTROLLER] ---> motor power and brakes
 bumper, e-stop --->  separate hardware
 wheel speed ------>
```

The normal path runs from the detector to the planner. The safety controller sits between the planner and the motors. It has its own lidars and its own processor, and it does not try to recognize people. It stops for any object inside its field.

*Sensor choice.*

| Sensor | Good at | Weak at | Role |
|---|---|---|---|
| Two safety-rated 2D lidars on opposite corners | Fast distance, any light, 360 degrees together | One height only, so it misses overhanging loads and raised forks | Safety layer |
| 3D lidar | Range and shape in the dark | Few points at long range, and poor on glass or shiny wrap | Detection and tracking |
| Color-and-depth cameras | Telling a person from a pallet, and seeing low or overhanging objects | Glare, darkness and dirty lenses | Detection |
| Bumper | Certain contact signal | It acts only after contact | Last resort |
| Ultrasonic | Glass and near range | Coarse direction | Optional |
| Worn tags | Seeing around corners | People forget them, and batteries die | Extra hint only |

At 10 m, the 3D lidar has columns 0.35 degrees apart, or about 6 cm. A person 0.5 m wide gets about 8 columns, which is enough to detect a shape. At 2.7 m, the 2D lidar has points 2.4 cm apart, so a leg 7 cm wide gets about 3 points.

**Deep dives:**

*1. The control loop.* This is the part to write on the board. A threat is anything that might move into the path. Each threat has a position, a radius and a top speed.

```
every 100 ms:
    now = clock()
    if any required sensor is older than its limit:
        request_stop("stale sensor"); continue

    grid.update(latest_scan, robot_pose)
    tracks.update(latest_detections, now)

    threats = []
    for t in tracks:                       # confirmed or not
        age = now - t.last_seen
        threats.add(t.position, PERSON_RADIUS + t.error + WALK * age, WALK)
    for cell in grid.hidden_edges():       # a person may step out here
        threats.add(cell, 0, WALK)
    for cell in grid.unexplained_objects():
        threats.add(cell, 0, WALK)         # unknown object: assume it can walk

    best = STOP
    for path in candidate_paths(route):
        if path.hits(static_map): continue
        v = highest speed in [0, 1.5] where can_stop(path, v, threats)
        if v > 0:
            best = better(best, path, v, comfort_cost(path, v, tracks))
    send(best, valid_ms=200)

can_stop(path, v, threats):
    u = max(v, wheel_speed())              # we may still be moving faster than v
    for t from 0 to T + u/a in small steps, including the end:
        body = robot outline at path.position(travelled(u, t))
        for p in threats:
            if gap(body, p.position) - p.radius < C + p.speed * t:
                return false
    return true
```

The function `travelled` returns u x t during the reaction time and then adds the braking distance. The check uses the current speed when it is higher than v. Without this, a request for a low speed would look safe while the robot is still moving fast. If the robot cannot stop safely from its current speed, every v fails and the result is a full stop.

A person ahead is easier to avoid at a lower speed, so a binary search over v is a good start. The result is not always monotonic. With a person 1.0 m behind the robot, the check fails at 1.0 m/s and passes at 1.5 m/s. The search must therefore return only a speed that it has tested. It stays safe, but it can miss a faster option.

Ten paths, 8 search steps, 12 time steps and 50 threats give 10 x 8 x 12 x 50 = 48,000 distance checks per cycle. At 10 Hz that is 480,000 checks per second, which is small. The distance grid replaces the loop over static cells.

The rule checks only that the robot can stop now. The next cycle repeats the check, and stopping is always one of the choices. The robot therefore does not need to predict a person's path correctly to be safe. Prediction is used only in `comfort_cost`, where a better guess gives a smoother ride.

*2. Detection and tracking.*

1. Remove lidar points that match the fixed map.
2. Group the remaining points into clusters, and run the camera detector for people.
3. Join the two by projecting clusters into the image. Keep a camera-only or lidar-only result, because dropping it would hide a person.
4. Match detections to tracks. Use distance scaled by uncertainty, reject impossible matches, and solve the rest with the Hungarian algorithm.
5. Update each track with a constant-velocity Kalman filter.

A new detection slows the robot at once. It needs a second frame only to get a velocity. When a person disappears behind a pallet, the track stays and its radius grows by 1.6 m each second. The track is removed when the robot has seen the whole possible area as empty. This handles scene D.

*3. Passing a person in an aisle.* The robot is 0.8 m wide and keeps 0.3 m from the rack. A person 0.5 m wide stands on the other side. The gap is 3.0 - 0.3 - 0.8 - 0.5 = 1.4 m. The table shows that 0.4 m/s needs at most 1.36 m, so the robot can pass at 0.4 m/s. The table assumes that the person is straight ahead, which is the worst direction. The `can_stop` check uses the real direction and allows about 0.67 m/s here. I would still start with 0.4 m/s, because people feel safer when a robot passes slowly.

*4. Blind corners.* The edge of the hidden area is treated as a person who is about to step out. A centered robot has (3.0 - 0.8) / 2 = 1.1 m to the rack edge. That gap allows 0.2 m/s by the table and about 0.3 m/s by the path check. Crossing 3 m at 0.2 m/s takes 15 s, compared with 2 s at full speed. Blind corners are therefore a real cost. Fixed sensors above busy corners could remove much of it. If their "clear" signal allows a higher speed, that signal becomes part of the safety system and needs the same care. A missing or late signal must mean "not clear".

*5. The safety layer.* The controller holds a small set of fields, one for each speed range and turn direction. A field is as wide as the robot plus about 15 cm on each side, because a wider one would stop for the racks. It is 2.7 m long at top speed and about 1.2 m long at 0.5 m/s.

- The controller reads wheel speed itself, so it does not trust the planner's claim about speed.
- An object in the field causes a stop. The robot may restart by itself after the field has been clear for 2 s.
- A bumper hit or an emergency stop locks the robot until a person resets it on site.
- The narrow field cannot protect against someone who steps in from the side. The software layer covers that case, and this limit must appear in the risk assessment.

I would name the general standards here and ask the safety engineer to confirm them. ISO 3691-4 covers driverless industrial trucks, ISO 13849 covers safety control systems, and ISO 13855 covers approach speeds.

*6. The learned detector.* The person detector is the only learned part, and the ML plan is short.

- **Framing:** The task is to find people in 3D from camera and lidar data. A miss costs far more than a false alarm.
- **Labels:** People label sampled frames, and the 3D lidar gives distance. Rare poses such as crouching, lying down or carrying boxes are sampled on purpose.
- **Features and model:** The baseline is lidar clustering plus a pretrained image detector. The next model fuses both inputs.
- **Data split:** Split by site and by day. Random frames from one video would leak nearly identical images into the test set.
- **Offline metrics:** Report recall per encounter by distance, lighting and pose, along with false alarms per hour. The threshold is set by recall inside 5 m.
- **Online metrics:** Track safety-layer stops per 1,000 encounters, hard brakes per hour and trip delay.
- **Serving:** The model runs on the robot with a fixed time limit. A late result counts as a stale sensor.
- **Feedback loop:** Each safety stop where the software saw nobody becomes a candidate miss. The robot records only what it saw, so fixed cameras or random audits are needed to find misses that caused no stop.

**Trade-offs:**

| Choice | Benefit | Cost | Decision |
|---|---|---|---|
| Two layers or one | A software fault does not remove protection | More hardware and wiring | Two layers |
| Stop or swerve | Stopping is simple to prove | Swerving can save time | Stop for safety, steer only for comfort |
| Unknown space treated as occupied | Hidden people are covered | Slow corners | Treat as occupied, and add fixed sensors at busy corners |
| Worst-case walking or learned prediction | It needs no model to be right | More slowing | Worst case for safety, prediction for comfort |
| Early or late sensor fusion | Early fusion can detect more | It fails together and is harder to test | Late fusion first |
| Higher top speed | Shorter trips on open floor | Longer gap and range | Keep 1.5 m/s, and lower it by zone |

**Failure modes and monitoring:**

| Failure | Detection | Response |
|---|---|---|
| A safety lidar stops or is blocked | The controller misses a scan or fails its self-test | Stop and lock |
| A camera is dirty or dark | Image quality check, or it disagrees with the lidar | Limit speed to 0.4 m/s and request service |
| The 3D lidar or the detector stops | Data is older than its limit | Stop, then allow a slow move only under an approved mode |
| The planner crashes | The drive request expires | Stop |
| The clocks drift apart | Time offset check | Treat the data as stale |
| Brakes are weaker than assumed | Compare real and expected slowing on each stop | Lower the speed limit and take the robot out of service |
| The robot's position is wrong | Lidar does not match the map | Slow, because person positions are relative to the robot and still valid |
| Wi-Fi is lost | Missed heartbeat | Finish or pause the trip using local sensing |
| Too many false stops | Rate per robot, place and software version | Fix the cause, and never shrink the field remotely |

The most useful early warning is the number of times the safety layer acted before the software did. It should be close to zero, and a rise after a release triggers a rollback. I also watch the smallest gap in each encounter, reaction time at p99, and blocked time per trip. An alert goes to floor staff for a locked robot. Video shows workers, so clips are short, faces are blurred, access is limited, and old clips are deleted.

**Follow-ups:**

1. **Cameras only:** I would not accept this for the safety layer. Glare, darkness and an unseen pose can all hide a person. Cameras may drive the software layer at lower speed if a safety-rated distance sensor remains.
2. **Wet floor or heavy load:** Braking gets weaker, so the gap grows. At 1.0 m/s² the safety gap at 1.5 m/s rises from 2.68 m to 4.45 m. The robot must use the worst approved braking rate, and the safety fields must match it. A wet zone gets a lower speed limit.
3. **Hidden person at a corner:** The hidden edge is a threat, so the robot slows before anyone appears. Better routes, corner sensors and wider corners reduce the delay.
4. **Person who does not move:** The robot stops with a gap and shows a light or a soft sound. After 5 s it asks for another route. If there is none, it waits and tells floor staff. It never pushes forward to make the person move.
5. **Releasing a new detector:** Replay recorded encounters first, then run simulation, then run the new model silently beside the old one. Next, use a test area with dummies, and then a few robots. To show a miss rate below 1 in 10,000 with 95% confidence, we need about 3 / 0.0001 = 30,000 independent encounters with no miss. The safety layer stays unchanged during this work.
6. **Sharing across 200 robots:** Robots send short notes such as "person in aisle 14 at 10:32:05" without identity. The fleet service uses them to choose quieter routes. A robot may slow because of a shared note, but it never speeds up because of one.
7. **First code and tests:** I would write `can_stop` first, because it is a pure function. Unit tests cover a person ahead, beside, behind and at a hidden edge. A property test checks that a nearer person never allows a higher speed. A simulator then adds delays, dropped frames and random walkers, and checks that no moving contact occurs below the assumed walking speed.

**What a strong answer shows at each level:** The report describes an intern slot. The higher levels are coaching judgment.

- **Intern:** The candidate asks about speed, people and stopping. The candidate picks two different sensors with reasons, writes a sense, decide and act loop, and stops when data is missing.
- **SDE I (L4):** The candidate also computes stopping distance with the reaction time and the person's walking. The candidate names clear structures for the grid, tracks and history.
- **SDE II (L5):** The candidate also separates the safety layer from the software, treats hidden space as risky, expires commands, and gives a test plan.
- **SDE III (L6):** The candidate also shows which layer covers which hazard, sizes the evidence needed for a release, and explains the cost to trip time.

Common mistakes are starting with a neural network, counting only braking distance, sending video to the cloud for a decision, treating "no detection" as "no person", and deleting a track after one missed frame.

**Limits of this design:** People who run faster than 1.6 m/s, objects that fall from racks, and people who climb on the robot are not covered. A handoff station where people stand within 0.86 m needs its own slow mode and risk assessment, because the rule here would keep the robot still.
