"""k006: decide, frame by frame, when a Flappy Bird style bird should jump.

Heights grow downward, so 0 is the top of the screen. One frame does this:
apply the jump, move the bird, add gravity, move the pipes left, check for death.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Callable, Mapping, Optional, Sequence

State = Mapping[str, Any]
Pipe = Mapping[str, float]
Decision = Callable[[State], bool]

_PIPE_FIELDS = ("x", "width", "gap_top", "gap_bottom")
_BIRD_FIELDS = ("bird_x", "bird_y", "bird_v", "screen_height")


def _number(value: Any, name: str) -> float:
    """Return value when it is a finite real number, and raise ValueError otherwise."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a number")
    try:
        finite = math.isfinite(value)
    except OverflowError:  # an int that is too large for a float
        finite = False
    if not finite:
        raise ValueError(f"{name} must be finite")
    return value


@dataclass(frozen=True)
class Physics:
    """Constants of the game. Raise ValueError when one of them is out of range.

    A jump sets the velocity to jump_velocity. When jump_adds is True, a jump adds
    jump_velocity to the current velocity.
    """

    gravity: float = 1.0
    jump_velocity: float = -8.0
    pipe_speed: float = 1.0
    bird_radius: float = 0.0
    jump_adds: bool = False

    def __post_init__(self) -> None:
        if _number(self.gravity, "gravity") <= 0:
            raise ValueError("gravity must be positive")
        if _number(self.jump_velocity, "jump_velocity") >= 0:
            raise ValueError("jump_velocity must be negative, because up is negative")
        if _number(self.pipe_speed, "pipe_speed") <= 0:
            raise ValueError("pipe_speed must be positive")
        if _number(self.bird_radius, "bird_radius") < 0:
            raise ValueError("bird_radius must not be negative")


@dataclass(frozen=True)
class GameResult:
    """Outcome of one game: frames survived, pipes passed, and whether the bird lived."""

    frames: int
    pipes_passed: int
    alive: bool


# --------------------------------------------------------------------------
# Validation and the shared game rules
# --------------------------------------------------------------------------

def _check_pipe(pipe: Any, screen_height: float) -> None:
    if not isinstance(pipe, Mapping):
        raise ValueError("a pipe must be a mapping")
    for field in _PIPE_FIELDS:
        if field not in pipe:
            raise ValueError(f"the pipe has no field {field}")
        _number(pipe[field], field)
    if pipe["width"] < 0:
        raise ValueError("width must not be negative")
    if not 0 <= pipe["gap_top"] < pipe["gap_bottom"] <= screen_height:
        raise ValueError("the gap must be a non-empty range inside the screen")


def _read_state(state: State) -> list[Pipe]:
    """Validate the state and return its visible pipes, nearest first."""
    for field in _BIRD_FIELDS:
        if field not in state:
            raise ValueError(f"the state has no field {field}")
        _number(state[field], field)
    if state["screen_height"] <= 0:
        raise ValueError("screen_height must be positive")
    if "next_pipe" not in state:
        raise ValueError("the state has no field next_pipe")
    pipes = [state["next_pipe"], state.get("second_pipe")]
    visible = [pipe for pipe in pipes if pipe is not None]
    for pipe in visible:
        _check_pipe(pipe, state["screen_height"])
    return visible


def _check_horizon(horizon: Any, smallest: int) -> None:
    if isinstance(horizon, bool) or not isinstance(horizon, int) or horizon < smallest:
        raise ValueError(f"the frame count must be an integer of at least {smallest}")


def _move(y: float, v: float, jump: bool, physics: Physics) -> tuple[float, float]:
    """Return the height and velocity after one frame."""
    if jump:
        v = v + physics.jump_velocity if physics.jump_adds else physics.jump_velocity
    return y + v, v + physics.gravity


def _open_range(
    bird_x: float, screen_height: float, pipes: Sequence[Pipe], shift: float, radius: float
) -> tuple[float, float]:
    """Return (low, high): the bird is alive exactly when low < y < high.

    The pipes have moved left by shift since their x values were read.
    """
    low, high = 0.0, float(screen_height)
    for pipe in pipes:
        left = pipe["x"] - shift
        if left - radius <= bird_x <= left + pipe["width"] + radius:
            low = max(low, pipe["gap_top"])
            high = min(high, pipe["gap_bottom"])
    return low + radius, high - radius


def is_alive(state: State, physics: Physics = Physics()) -> bool:
    """Return True when the bird touches neither a screen edge nor a visible pipe."""
    pipes = _read_state(state)
    low, high = _open_range(
        state["bird_x"], state["screen_height"], pipes, 0, physics.bird_radius
    )
    return low < state["bird_y"] < high


def advance(state: State, jump: bool, physics: Physics = Physics()) -> dict[str, Any]:
    """Return a new state one frame later. The input state is not changed."""
    _read_state(state)
    y, v = _move(state["bird_y"], state["bird_v"], jump, physics)
    result = dict(state)
    result["bird_y"], result["bird_v"] = y, v
    for name in ("next_pipe", "second_pipe"):
        if result.get(name) is not None:
            result[name] = {**result[name], "x": result[name]["x"] - physics.pipe_speed}
    return result


# --------------------------------------------------------------------------
# The planner
# --------------------------------------------------------------------------

def _press_lines(
    state: State, pipes: Sequence[Pipe], horizon: int, physics: Physics, margin: float
) -> list[float]:
    """For each frame, return the height at which a hop is centered on the next gap."""
    half_hop = physics.jump_velocity ** 2 / (2 * physics.gravity) / 2
    lines = []
    for frame in range(horizon + 1):
        top, bottom = 0.0, float(state["screen_height"])
        for pipe in pipes:  # The nearest pipe that the bird has not passed yet.
            right = pipe["x"] + pipe["width"] - physics.pipe_speed * frame
            if right + physics.bird_radius >= state["bird_x"]:
                top, bottom = pipe["gap_top"], pipe["gap_bottom"]
                break
        lowest = bottom - physics.bird_radius - margin
        lines.append(min((top + bottom) / 2 + half_hop, lowest))
    return lines


def _search(
    state: State, pipes: Sequence[Pipe], horizon: int, physics: Physics, margin: float,
    max_states: Optional[int] = None,
) -> tuple[int, bool]:
    """Return (frames survived, first action) of a longest plan within the horizon.

    With max_states, stop after that many live states and return the longest plan so far.

    margin shrinks the free range on both sides. The walk is depth first and tries the
    steering action first, so an easy position costs about one step per frame.
    """
    ranges = [
        _open_range(state["bird_x"], state["screen_height"], pipes,
                    physics.pipe_speed * frame, physics.bird_radius)
        for frame in range(horizon + 1)
    ]
    lines = _press_lines(state, pipes, horizon, physics, margin)
    best_frames, best_action = 0, False
    seen: set[tuple[int, float, float]] = set()
    # An entry is (frame, height, velocity, first action of this plan).
    stack: list[tuple[int, float, float, Optional[bool]]] = [
        (0, state["bird_y"], state["bird_v"], None)
    ]
    while stack:
        frame, y, v, first = stack.pop()
        if frame > 0:
            low, high = ranges[frame]
            if not low + margin < y < high - margin:
                continue
            # Rounding merges heights that differ only by floating point noise.
            key = (frame, round(y, 9), round(v, 9))
            if key in seen:
                continue
            seen.add(key)
            if frame > best_frames:
                best_frames, best_action = frame, bool(first)
        if frame == horizon or (max_states is not None and len(seen) >= max_states):
            break
        prefer_jump = y + v >= lines[frame]
        for jump in (not prefer_jump, prefer_jump):  # The last push is tried first.
            next_y, next_v = _move(y, v, jump, physics)
            stack.append((frame + 1, next_y, next_v, jump if first is None else first))
    return best_frames, best_action


def longest_survival(state: State, horizon: int, physics: Physics = Physics()) -> int:
    """Return the most frames, up to horizon, that any choice of jumps can survive.

    Only the pipes in the state count. Return 0 when the bird is already dead.
    """
    _check_horizon(horizon, 0)
    pipes = _read_state(state)
    if not is_alive(state, physics):
        return 0
    return _search(state, pipes, horizon, physics, 0.0)[0]


class FlappyAgent:
    """Agent that the game asks once per frame.

    horizon is the number of coming frames that count for a decision. safety_margin is
    the distance that the agent tries to keep from every edge when it has the choice.
    max_states limits the work of each decision. The default None means no limit.
    """

    def __init__(
        self, physics: Physics = Physics(), horizon: int = 80, safety_margin: float = 3.0,
        max_states: Optional[int] = None,
    ) -> None:
        _check_horizon(horizon, 1)
        if max_states is not None and (
            isinstance(max_states, bool) or not isinstance(max_states, int) or max_states < 1
        ):
            raise ValueError("max_states must be None or an integer of at least 1")
        if _number(safety_margin, "safety_margin") < 0:
            raise ValueError("safety_margin must not be negative")
        self.physics = physics
        self.horizon = horizon
        self.safety_margin = safety_margin
        self.max_states = max_states

    def shouldJump(self, state: State) -> bool:  # noqa: N802 (name set by the task)
        """Return True to jump now, and False otherwise.

        The answer starts a plan that survives as many of the next horizon frames as any
        plan can. This holds when max_states is None or is not reached. Return False when
        the bird is dead or dies in the next frame anyway.
        """
        pipes = _read_state(state)
        if not is_alive(state, self.physics):
            return False
        if self.safety_margin > 0:
            frames, action = _search(
                state, pipes, self.horizon, self.physics, self.safety_margin,
                self.max_states)
            if frames == self.horizon:
                return action
        return _search(
            state, pipes, self.horizon, self.physics, 0.0, self.max_states)[1]


def shouldJump(state: State) -> bool:  # noqa: N802 (name set by the task)
    """Return the decision of a FlappyAgent that has the default settings."""
    return FlappyAgent().shouldJump(state)


# --------------------------------------------------------------------------
# Two simpler policies, for comparison
# --------------------------------------------------------------------------

def single_press_decision(
    state: State, physics: Physics = Physics(), horizon: int = 25
) -> bool:
    """Decide as if the bird could never jump again after this frame.

    Compare "jump now" with "do not jump now". Return True when jumping survives more of
    the next horizon frames. On a tie, return True only when jumping gives a smaller sum,
    over the survived frames, of the distance to the middle of the next pipe's gap. The
    middle of the screen is used when there is no next pipe.
    """
    _check_horizon(horizon, 1)
    pipes = _read_state(state)
    pipe = state["next_pipe"]
    middle = (
        state["screen_height"] / 2 if pipe is None
        else (pipe["gap_top"] + pipe["gap_bottom"]) / 2
    )

    def outcome(jump_now: bool) -> tuple[int, float]:
        y, v, distance = state["bird_y"], state["bird_v"], 0.0
        for frame in range(1, horizon + 1):
            y, v = _move(y, v, jump_now and frame == 1, physics)
            low, high = _open_range(state["bird_x"], state["screen_height"], pipes,
                                    physics.pipe_speed * frame, physics.bird_radius)
            if not low < y < high:
                return frame - 1, distance
            distance += abs(y - middle)
        return horizon, distance

    wait_frames, wait_distance = outcome(False)
    jump_frames, jump_distance = outcome(True)
    if jump_frames != wait_frames:
        return jump_frames > wait_frames
    return jump_distance < wait_distance


def line_rule_decision(
    state: State, physics: Physics = Physics(), safety_margin: float = 3.0
) -> bool:
    """Return True when the bird, without a jump, would reach the press line this frame.

    The press line lies bird_radius + safety_margin above the bottom of the next gap, or
    at the middle of the screen when there is no next pipe. Reaching it exactly counts.
    """
    if _number(safety_margin, "safety_margin") < 0:
        raise ValueError("safety_margin must not be negative")
    _read_state(state)
    pipe = state["next_pipe"]
    if pipe is None:
        line = state["screen_height"] / 2
    else:
        line = pipe["gap_bottom"] - physics.bird_radius - safety_margin
    return state["bird_y"] + state["bird_v"] >= line


# --------------------------------------------------------------------------
# A local simulator, because the real grader is interactive
# --------------------------------------------------------------------------

def play(
    decide: Decision,
    pipes: Sequence[Pipe],
    max_frames: int,
    *,
    bird_y: float,
    bird_v: float = 0.0,
    bird_x: float = 0.0,
    screen_height: float = 100.0,
    physics: Physics = Physics(),
    show_second: bool = False,
) -> GameResult:
    """Play one game and return its GameResult.

    pipes are ordered from left to right. decide gets a fresh state in every frame. Its
    next_pipe is the first pipe that the bird has not passed, or None. The state has a
    second_pipe only when show_second is True. A pipe is passed when its right edge plus
    the bird radius is strictly left of the bird. The game ends at death or at max_frames.
    """
    _check_horizon(max_frames, 0)
    course = [dict(pipe) for pipe in pipes]
    for pipe in course:
        _check_pipe(pipe, screen_height)
    if any(a["x"] > b["x"] for a, b in zip(course, course[1:])):
        raise ValueError("pipes must be ordered from left to right")
    y, v = bird_y, bird_v

    def view() -> dict[str, Any]:
        ahead = [p for p in course
                 if p["x"] + p["width"] + physics.bird_radius >= bird_x][:2]
        state: dict[str, Any] = {
            "bird_x": bird_x, "bird_y": y, "bird_v": v, "screen_height": screen_height,
            "next_pipe": dict(ahead[0]) if ahead else None,
        }
        if show_second:
            state["second_pipe"] = dict(ahead[1]) if len(ahead) > 1 else None
        return state

    def alive() -> bool:
        low, high = _open_range(bird_x, screen_height, course, 0, physics.bird_radius)
        return low < y < high

    _read_state(view())  # Reject a bad start before the first frame.
    frames, living = 0, alive()
    while living and frames < max_frames:
        y, v = _move(y, v, bool(decide(view())), physics)
        for pipe in course:
            pipe["x"] -= physics.pipe_speed
        living = alive()
        frames += living
    passed = sum(p["x"] + p["width"] + physics.bird_radius < bird_x for p in course)
    return GameResult(frames, passed, living)
