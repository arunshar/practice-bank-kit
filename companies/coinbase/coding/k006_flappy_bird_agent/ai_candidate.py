"""Flappy Bird agent: a look-ahead planner, two simple policies and a local simulator.

Heights grow downward and 0 is the top of the screen. In one frame the jump is applied,
the bird moves, gravity is added, the pipes move left, and the game checks for death.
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
    except OverflowError:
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


# ---------------------------------------------------------------------------
# Input checks
# ---------------------------------------------------------------------------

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


def _visible_pipes(state: State) -> list[Pipe]:
    """Validate the state and return the pipes that it shows, nearest first."""
    for field in _BIRD_FIELDS:
        if field not in state:
            raise ValueError(f"the state has no field {field}")
        _number(state[field], field)
    if state["screen_height"] <= 0:
        raise ValueError("screen_height must be positive")
    if "next_pipe" not in state:
        raise ValueError("the state has no field next_pipe")
    pipes = [p for p in (state["next_pipe"], state.get("second_pipe")) if p is not None]
    for pipe in pipes:
        _check_pipe(pipe, state["screen_height"])
    return pipes


def _check_count(value: Any, smallest: int, name: str) -> None:
    if isinstance(value, bool) or not isinstance(value, int) or value < smallest:
        raise ValueError(f"{name} must be an integer of at least {smallest}")


def _check_margin(value: Any) -> None:
    if _number(value, "safety_margin") < 0:
        raise ValueError("safety_margin must not be negative")


# ---------------------------------------------------------------------------
# Rules of one frame
# ---------------------------------------------------------------------------

def _step(y: float, v: float, jump: bool, physics: Physics) -> tuple[float, float]:
    """Return the height and velocity of the bird after one frame."""
    if jump:
        v = v + physics.jump_velocity if physics.jump_adds else physics.jump_velocity
    return y + v, v + physics.gravity


def _safe_band(
    bird_x: float, screen_height: float, pipes: Sequence[Pipe], shift: float, radius: float
) -> tuple[float, float]:
    """Return (low, high) such that the bird is alive exactly when low < y < high.

    shift is the distance that the pipes have moved left since their x was read.
    """
    low, high = 0.0, float(screen_height)
    for pipe in pipes:
        left = pipe["x"] - shift
        right = left + pipe["width"]
        if left - radius <= bird_x < right + radius:
            low = max(low, pipe["gap_top"])
            high = min(high, pipe["gap_bottom"])
    return low + radius, high - radius


def is_alive(state: State, physics: Physics = Physics()) -> bool:
    """Return True when the bird touches neither a screen edge nor a visible pipe."""
    pipes = _visible_pipes(state)
    low, high = _safe_band(
        state["bird_x"], state["screen_height"], pipes, 0, physics.bird_radius
    )
    return low < state["bird_y"] < high


def advance(state: State, jump: bool, physics: Physics = Physics()) -> dict[str, Any]:
    """Return a new state one frame later. The input state is not changed."""
    _visible_pipes(state)
    following = dict(state)
    following["bird_y"], following["bird_v"] = _step(
        state["bird_y"], state["bird_v"], jump, physics
    )
    for name in ("next_pipe", "second_pipe"):
        pipe = state.get(name)
        if pipe is not None:
            following[name] = {**pipe, "x": pipe["x"] - physics.pipe_speed}
    return following


# ---------------------------------------------------------------------------
# The planner
# ---------------------------------------------------------------------------

def _press_lines(
    state: State, pipes: Sequence[Pipe], horizon: int, physics: Physics, margin: float
) -> list[float]:
    """Return, for each frame, the height at which a hop is centered on the next gap."""
    half_hop = physics.jump_velocity ** 2 / (4 * physics.gravity)
    lines = []
    for frame in range(horizon + 1):
        top, bottom = 0.0, float(state["screen_height"])
        for pipe in pipes:
            right = pipe["x"] + pipe["width"] - physics.pipe_speed * frame
            if right + physics.bird_radius >= state["bird_x"]:
                top, bottom = pipe["gap_top"], pipe["gap_bottom"]
                break
        lowest = bottom - physics.bird_radius - margin
        lines.append(min((top + bottom) / 2 + half_hop, lowest))
    return lines


def _plan(
    state: State,
    pipes: Sequence[Pipe],
    horizon: int,
    physics: Physics,
    margin: float,
    max_states: Optional[int] = None,
) -> tuple[int, bool]:
    """Return (frames survived, first action) of the longest plan within the horizon.

    The search is depth first and memoizes the bird states that it has expanded. It tries
    the steering action first, so an easy position costs about one step per frame. margin
    shrinks the safe band on both sides. max_states caps the number of expanded states.
    """
    bands = [
        _safe_band(state["bird_x"], state["screen_height"], pipes,
                   physics.pipe_speed * frame, physics.bird_radius)
        for frame in range(horizon + 1)
    ]
    lines = _press_lines(state, pipes, horizon, physics, margin)
    best_frames, best_action = 0, False
    visited: set[tuple[float, float]] = set()
    stack: list[tuple[int, float, float, Optional[bool]]] = [
        (0, state["bird_y"], state["bird_v"], None)
    ]
    while stack:
        frame, y, v, first = stack.pop()
        if frame > 0:
            low, high = bands[frame]
            if not low + margin < y < high - margin:
                continue
            key = (round(y, 9), round(v, 9))
            if key in visited:
                continue
            visited.add(key)
            if frame > best_frames:
                best_frames, best_action = frame, bool(first)
        if frame == horizon or (max_states is not None and len(visited) >= max_states):
            break
        steer = y + v >= lines[frame]
        for jump in (not steer, steer):
            next_y, next_v = _step(y, v, jump, physics)
            stack.append((frame + 1, next_y, next_v, jump if first is None else first))
    return best_frames, best_action


def longest_survival(state: State, horizon: int, physics: Physics = Physics()) -> int:
    """Return the most frames, up to horizon, that any choice of jumps can survive.

    Only the pipes in the state count. Return 0 when the bird is already dead.
    """
    _check_count(horizon, 0, "horizon")
    pipes = _visible_pipes(state)
    if not is_alive(state, physics):
        return 0
    return _plan(state, pipes, horizon, physics, 0.0)[0]


class FlappyAgent:
    """Agent that the game asks once per frame.

    horizon is the number of coming frames that count for a decision. safety_margin is
    the distance that the agent keeps from every edge when it has the choice. max_states
    limits the work of each search, and None means no limit.
    """

    def __init__(
        self,
        physics: Physics = Physics(),
        horizon: int = 80,
        safety_margin: float = 3.0,
        max_states: Optional[int] = None,
    ) -> None:
        _check_count(horizon, 1, "horizon")
        if max_states is not None:
            _check_count(max_states, 1, "max_states")
        _check_margin(safety_margin)
        self.physics = physics
        self.horizon = horizon
        self.safety_margin = safety_margin
        self.max_states = max_states

    def shouldJump(self, state: State) -> bool:  # noqa: N802
        """Return True to jump in this frame, and False to do nothing."""
        pipes = _visible_pipes(state)
        if not is_alive(state, self.physics):
            return False
        if self.safety_margin > 0:
            frames, action = _plan(state, pipes, self.horizon, self.physics,
                                   self.safety_margin, self.max_states)
            if frames == self.horizon:
                return action
        return _plan(state, pipes, self.horizon, self.physics, 0.0, self.max_states)[1]


def shouldJump(state: State) -> bool:  # noqa: N802
    """Return the decision of a FlappyAgent that has the default settings."""
    return FlappyAgent().shouldJump(state)


# ---------------------------------------------------------------------------
# Two simpler policies
# ---------------------------------------------------------------------------

def single_press_decision(
    state: State, physics: Physics = Physics(), horizon: int = 25
) -> bool:
    """Compare a jump now with no jump now, when no later jump ever happens.

    The choice that survives more frames wins. On a tie, jump only when that gives a
    smaller total distance to the middle of the next gap over the survived frames.
    """
    _check_count(horizon, 1, "horizon")
    pipes = _visible_pipes(state)
    target = state["next_pipe"]
    if target is None:
        middle = state["screen_height"] / 2
    else:
        middle = (target["gap_top"] + target["gap_bottom"]) / 2

    def simulate(jump_now: bool) -> tuple[int, float]:
        y, v, distance = state["bird_y"], state["bird_v"], 0.0
        for frame in range(1, horizon + 1):
            y, v = _step(y, v, jump_now and frame == 1, physics)
            low, high = _safe_band(state["bird_x"], state["screen_height"], pipes,
                                   physics.pipe_speed * frame, physics.bird_radius)
            if not low < y < high:
                return frame - 1, distance
            distance += abs(y - middle)
        return horizon, distance

    wait_frames, wait_distance = simulate(False)
    jump_frames, jump_distance = simulate(True)
    if jump_frames != wait_frames:
        return jump_frames > wait_frames
    return jump_distance < wait_distance


def line_rule_decision(
    state: State, physics: Physics = Physics(), safety_margin: float = 3.0
) -> bool:
    """Return True when the bird, without a jump, would reach the press line this frame.

    The line lies bird_radius + safety_margin above the bottom of the next gap, or at the
    middle of the screen when there is no next pipe.
    """
    _check_margin(safety_margin)
    _visible_pipes(state)
    pipe = state["next_pipe"]
    if pipe is None:
        line = state["screen_height"] / 2
    else:
        line = pipe["gap_bottom"] - physics.bird_radius - safety_margin
    return state["bird_y"] + state["bird_v"] >= line


# ---------------------------------------------------------------------------
# Local simulator
# ---------------------------------------------------------------------------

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

    pipes are ordered from left to right. decide gets a fresh state in every frame, and
    its next_pipe is the first pipe that the bird has not passed, or None. The state has a
    second_pipe only when show_second is True. The game ends at death or at max_frames.
    """
    _check_count(max_frames, 0, "max_frames")
    course = [dict(pipe) for pipe in pipes]
    for pipe in course:
        _check_pipe(pipe, screen_height)
    if any(a["x"] > b["x"] for a, b in zip(course, course[1:])):
        raise ValueError("pipes must be ordered from left to right")
    y, v = bird_y, bird_v

    def is_passed(pipe: Pipe) -> bool:
        return pipe["x"] + pipe["width"] < bird_x

    def view() -> dict[str, Any]:
        ahead = [pipe for pipe in course if not is_passed(pipe)]
        state: dict[str, Any] = {
            "bird_x": bird_x, "bird_y": y, "bird_v": v, "screen_height": screen_height,
            "next_pipe": dict(ahead[0]) if ahead else None,
        }
        if show_second:
            state["second_pipe"] = dict(ahead[1]) if len(ahead) > 1 else None
        return state

    def alive() -> bool:
        low, high = _safe_band(bird_x, screen_height, course, 0, physics.bird_radius)
        return low < y < high

    _visible_pipes(view())
    frames, living = 0, alive()
    while living and frames < max_frames:
        y, v = _step(y, v, bool(decide(view())), physics)
        for pipe in course:
            pipe["x"] -= physics.pipe_speed
        living = alive()
        if living:
            frames += 1
    return GameResult(frames, sum(is_passed(pipe) for pipe in course), living)
