"""Tests for k006. The brute force oracles below share no code with the solution."""

import copy
import itertools
import random
import time
import unittest

from solution import (
    FlappyAgent,
    GameResult,
    Physics,
    advance,
    is_alive,
    line_rule_decision,
    longest_survival,
    play,
    shouldJump,
    single_press_decision,
)


def pipe(x, width, gap_top, gap_bottom):
    return {"x": x, "width": width, "gap_top": gap_top, "gap_bottom": gap_bottom}


def make(y, v, next_pipe=None, **more):
    state = {"bird_x": 20, "bird_y": y, "bird_v": v, "screen_height": 100,
             "next_pipe": next_pipe}
    state.update(more)
    return state


LOW_WALL = pipe(22, 10, 40, 80)
HIGH_GAP = pipe(24, 6, 20, 60)


def dead_at(state, y, frame, speed, radius):
    if y - radius <= 0 or y + radius >= state["screen_height"]:
        return True
    for p in (state["next_pipe"], state.get("second_pipe")):
        if p is None:
            continue
        left = p["x"] - speed * frame
        if left - radius <= state["bird_x"] <= left + p["width"] + radius:
            if y - radius <= p["gap_top"] or y + radius >= p["gap_bottom"]:
                return True
    return False


def frames_of_plan(state, plan, g=1, j=-8, speed=1, radius=0, adds=False):
    """Frames that one fixed list of jump choices survives."""
    y, v = state["bird_y"], state["bird_v"]
    if dead_at(state, y, 0, speed, radius):
        return 0
    for frame, jump in enumerate(plan, 1):
        if jump:
            v = v + j if adds else j
        y += v
        v += g
        if dead_at(state, y, frame, speed, radius):
            return frame - 1
    return len(plan)


def brute(state, horizon, **rules):
    """Best frame count over all plans, for each first action."""
    best = {False: 0, True: 0}
    for plan in itertools.product((False, True), repeat=horizon):
        best[plan[0]] = max(best[plan[0]], frames_of_plan(state, plan, **rules))
    return best


def course_is_clearable(course, frames):
    """Walk every reachable (height, velocity) pair with integer default physics."""
    alive = {(50, 0)}
    for frame in range(1, frames + 1):
        low, high = 0, 100
        for p in course:
            if p["x"] - frame <= 20 <= p["x"] - frame + p["width"]:
                low, high = p["gap_top"], p["gap_bottom"]
        alive = {(y + u, u + 1) for y, v in alive for u in (v, -8)
                 if low < y + u < high}
    return bool(alive)


def random_state(rng):
    height = rng.choice([30, 40, 60])
    state = {"bird_x": 5, "bird_y": rng.randint(1, height - 1),
             "bird_v": rng.randint(-8, 8), "screen_height": height, "next_pipe": None}
    x = 5 + rng.randint(-2, 6)
    for name in ("next_pipe", "second_pipe"):
        if rng.random() < 0.85:
            top = rng.randint(0, height - 8)
            state[name] = pipe(x, rng.randint(0, 4), top,
                               rng.randint(top + 4, min(height, top + 26)))
            x += rng.randint(5, 9)
    return state


class Examples(unittest.TestCase):
    def test_floor_forces_a_jump(self):
        self.assertIs(shouldJump(make(98, 2)), True)

    def test_ceiling_forbids_a_jump(self):
        self.assertIs(shouldJump(make(6, -1)), False)

    def test_jump_that_dies_two_frames_later(self):
        state = make(50, 0, LOW_WALL)
        self.assertTrue(is_alive(advance(state, True)))
        self.assertIs(shouldJump(state), False)

    def test_climb_needs_several_jumps(self):
        state = make(90, 0, HIGH_GAP)
        self.assertIs(shouldJump(state), True)
        self.assertEqual(longest_survival(state, 4), 4)
        self.assertEqual(longest_survival(advance(state, False), 4), 2)

    def test_doomed_bird(self):
        state = make(5, -7)
        self.assertEqual(longest_survival(state, 40), 0)
        self.assertIs(shouldJump(state), False)

    def test_two_pipe_game(self):
        course = [pipe(40, 10, 30, 80), pipe(80, 10, 15, 65)]
        kwargs = {"bird_y": 50, "bird_x": 20}
        self.assertEqual(play(shouldJump, course, 120, **kwargs),
                         GameResult(120, 2, True))
        self.assertEqual(play(lambda s: False, course, 120, **kwargs),
                         GameResult(10, 0, False))
        self.assertEqual(play(lambda s: True, course, 120, **kwargs),
                         GameResult(6, 0, False))


class Rules(unittest.TestCase):
    def test_touching_an_edge_is_death(self):
        for y, expected in ((0, False), (1, True), (99, True), (100, False)):
            self.assertIs(is_alive(make(y, 0)), expected)

    def test_touching_a_gap_edge_is_death(self):
        for y, expected in ((40, False), (41, True), (79, True), (80, False)):
            self.assertIs(is_alive(make(y, 0, pipe(15, 10, 40, 80))), expected)

    def test_both_vertical_sides_of_a_pipe_count(self):
        for x, expected in ((21, True), (20, False), (10, False), (9, True)):
            self.assertIs(is_alive(make(10, 0, pipe(x, 10, 40, 80))), expected)

    def test_zero_width_pipe_still_kills(self):
        self.assertFalse(is_alive(make(10, 0, pipe(20, 0, 40, 80))))

    def test_radius(self):
        fat = Physics(bird_radius=2)
        self.assertFalse(is_alive(make(2, 0), fat))
        self.assertTrue(is_alive(make(3, 0), fat))
        self.assertFalse(is_alive(make(98, 0), fat))
        self.assertFalse(is_alive(make(10, 0, pipe(22, 5, 40, 80)), fat))
        self.assertTrue(is_alive(make(10, 0, pipe(23, 5, 40, 80)), fat))
        self.assertFalse(is_alive(make(42, 0, pipe(18, 5, 40, 80)), fat))
        self.assertTrue(is_alive(make(43, 0, pipe(18, 5, 40, 80)), fat))

    def test_frame_order_and_no_mutation(self):
        state = make(50, 3, dict(LOW_WALL), second_pipe=pipe(60, 5, 10, 60))
        before = copy.deepcopy(state)
        wait, jump = advance(state, False), advance(state, True)
        self.assertEqual((wait["bird_y"], wait["bird_v"]), (53, 4))
        self.assertEqual((jump["bird_y"], jump["bird_v"]), (42, -7))
        self.assertEqual((wait["next_pipe"]["x"], wait["second_pipe"]["x"]), (21, 59))
        shouldJump(state)
        self.assertEqual(state, before)

    def test_jump_that_adds(self):
        after = advance(make(50, 3), True, Physics(jump_adds=True))
        self.assertEqual((after["bird_y"], after["bird_v"]), (45, -4))

    def test_dead_start_and_zero_horizon(self):
        self.assertEqual(longest_survival(make(100, -8), 5), 0)
        self.assertIs(shouldJump(make(100, -8)), False)
        self.assertEqual(longest_survival(make(50, 0), 0), 0)


class Validation(unittest.TestCase):
    def test_bad_states(self):
        good = make(50, 0, LOW_WALL)
        bad = [{k: v for k, v in good.items() if k != name} for name in good]
        bad += [{**good, "bird_y": float("nan")}, {**good, "bird_v": "3"},
                {**good, "bird_x": True}, {**good, "screen_height": 0},
                {**good, "next_pipe": 7}, {**good, "next_pipe": {"x": 1}},
                {**good, "next_pipe": pipe(30, -1, 40, 80)},
                {**good, "next_pipe": pipe(30, 5, 50, 50)},
                {**good, "next_pipe": pipe(30, 5, -1, 50)},
                {**good, "second_pipe": pipe(30, 5, 50, 101)}]
        for state in bad:
            with self.subTest(state=state), self.assertRaises(ValueError):
                shouldJump(state)

    def test_bad_settings(self):
        for kwargs in ({"gravity": 0}, {"jump_velocity": 0}, {"pipe_speed": -1},
                       {"bird_radius": -1}, {"gravity": float("inf")}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                Physics(**kwargs)
        for call in (lambda: FlappyAgent(horizon=0), lambda: FlappyAgent(horizon=2.5),
                     lambda: FlappyAgent(safety_margin=-1),
                     lambda: longest_survival(make(50, 0), -1),
                     lambda: single_press_decision(make(50, 0), horizon=0),
                     lambda: line_rule_decision(make(50, 0), safety_margin=-1),
                     lambda: play(shouldJump, [], -1, bird_y=50),
                     lambda: play(shouldJump, [pipe(9, 1, 4, 60), pipe(3, 1, 4, 60)],
                                  5, bird_y=50)):
            with self.assertRaises(ValueError):
                call()


class AgainstBruteForce(unittest.TestCase):
    def check(self, seed, rounds, physics, rules, horizon=8):
        rng = random.Random(seed)
        forced = 0
        for _ in range(rounds):
            state = random_state(rng)
            best = brute(state, horizon, **rules)
            top = max(best.values())
            with self.subTest(state=state):
                self.assertEqual(longest_survival(state, horizon, physics), top)
                for margin in (0, 3):
                    agent = FlappyAgent(physics, horizon, margin)
                    answer = agent.shouldJump(state)
                    self.assertIsInstance(answer, bool)
                    self.assertEqual(best[answer], top)
            forced += best[False] != best[True]
        self.assertGreater(forced, rounds // 10)  # The sample holds real decisions.

    def test_default_physics(self):
        self.check(1, 600, Physics(), {})

    def test_other_physics(self):
        self.check(2, 400, Physics(0.5, -4.5, 2, 1.5),
                   {"g": 0.5, "j": -4.5, "speed": 2, "radius": 1.5})

    def test_adding_jump(self):
        self.check(3, 400, Physics(jump_adds=True), {"adds": True})

    def test_single_press(self):
        rng = random.Random(4)
        for _ in range(300):
            state, horizon = random_state(rng), rng.randint(1, 12)
            p = state["next_pipe"]
            middle = (state["screen_height"] / 2 if p is None
                      else (p["gap_top"] + p["gap_bottom"]) / 2)
            scores = {}
            for jump in (False, True):
                y, v, total, frames = state["bird_y"], state["bird_v"], 0, 0
                v = -8 if jump else v
                for frame in range(1, horizon + 1):
                    y, v = y + v, v + 1
                    if dead_at(state, y, frame, 1, 0):
                        break
                    frames, total = frame, total + abs(y - middle)
                scores[jump] = (frames, -total)
            self.assertIs(single_press_decision(state, horizon=horizon),
                          scores[True] > scores[False])


class Policies(unittest.TestCase):
    def test_line_rule_boundary(self):
        # The gap ends at 80 and the margin is 3, so the press line is 77.
        self.assertIs(line_rule_decision(make(74, 2, LOW_WALL)), False)
        self.assertIs(line_rule_decision(make(74, 3, LOW_WALL)), True)
        self.assertIs(line_rule_decision(make(72, 3, LOW_WALL), Physics(bird_radius=2)),
                      True)
        self.assertIs(line_rule_decision(make(49, 0)), False)
        self.assertIs(line_rule_decision(make(50, 0)), True)

    def test_second_pipe_changes_the_answer(self):
        # The first gap is wide, and the second one sits high right behind it.
        first = pipe(20, 2, 5, 95)
        second = pipe(24, 6, 20, 60)
        state = make(90, 0, first, second_pipe=second)
        self.assertEqual(longest_survival(make(90, 0, first), 4), 4)
        self.assertEqual(longest_survival(advance(state, False), 4), 2)
        self.assertIs(shouldJump(state), True)


class Games(unittest.TestCase):
    def test_play_details(self):
        seen = []

        def record(state):
            seen.append(state)
            return state["bird_y"] >= 50

        result = play(record, [pipe(21, 1, 10, 90), pipe(40, 1, 10, 90)], 4,
                      bird_y=50, bird_x=20, show_second=True)
        self.assertEqual(result, GameResult(4, 1, True))
        self.assertEqual([s["next_pipe"]["x"] for s in seen], [21, 20, 19, 37])
        self.assertEqual(seen[0]["second_pipe"]["x"], 40)
        self.assertIsNone(seen[3]["second_pipe"])
        self.assertEqual(play(record, [], 0, bird_y=50), GameResult(0, 0, True))
        self.assertEqual(play(record, [], 9, bird_y=100), GameResult(0, 0, False))

    def test_pipe_level_with_the_bird_is_not_passed_yet(self):
        for frames, passed in ((2, 0), (3, 1)):
            result = play(lambda s: s["bird_y"] >= 50, [pipe(21, 1, 10, 90)], frames,
                          bird_y=50, bird_x=20)
            self.assertEqual(result, GameResult(frames, passed, True))

    def random_courses(self, seed, count, gap, spacing):
        rng = random.Random(seed)
        while count:
            course = []
            for i in range(10):
                top = rng.randint(5, 95 - gap)
                course.append(pipe(60 + i * spacing, 12, top, top + gap))
            frames = 60 + 10 * spacing
            if course_is_clearable(course, frames):
                count -= 1
                yield course, frames

    def test_twenty_comfortable_courses(self):
        agent = FlappyAgent()
        for course, frames in self.random_courses(6, 20, 45, 40):
            result = play(agent.shouldJump, course, frames, bird_y=50, bird_x=20)
            self.assertEqual(result, GameResult(frames, 10, True))

    def test_tight_courses_with_the_second_pipe_in_view(self):
        agent = FlappyAgent()
        for course, frames in self.random_courses(6, 5, 30, 40):
            result = play(agent.shouldJump, course, frames, bird_y=50, bird_x=20,
                          show_second=True)
            self.assertEqual(result, GameResult(frames, 10, True))


class Adversarial(unittest.TestCase):
    def test_huge_integer_is_a_value_error(self):
        with self.assertRaises(ValueError):
            shouldJump(make(10 ** 400, 0))
        with self.assertRaises(ValueError):
            Physics(jump_velocity=-10 ** 400)

    def test_constants_without_a_common_step(self):
        AgainstBruteForce.check(self, 5, 200, Physics(0.35, -5.3, 1.7),
                                {"g": 0.35, "j": -5.3, "speed": 1.7})

    def test_state_limit(self):
        physics = Physics(0.35, -5.3, 1.7)
        # The gap is almost closed, so an unlimited search visits a huge set of states.
        state = make(250, 0, pipe(150, 10, 250, 251), screen_height=500)
        limited = FlappyAgent(physics, horizon=300, max_states=2000)
        start = time.perf_counter()
        self.assertIsInstance(limited.shouldJump(state), bool)
        self.assertLess(time.perf_counter() - start, 3)
        # A forced jump is still found when the limit is tiny.
        self.assertIs(FlappyAgent(max_states=1).shouldJump(make(98, 2)), True)
        for bad in (0, -1, True, 2.5):
            with self.assertRaises(ValueError):
                FlappyAgent(max_states=bad)


if __name__ == "__main__":
    unittest.main()
