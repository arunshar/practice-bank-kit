"""c022: Speed up an asynchronous Python job graph. Needs Python 3.11 or newer for TaskGroup."""
from __future__ import annotations

import asyncio
import math
from collections import deque
from collections.abc import Awaitable, Callable, Mapping, Sequence
from dataclasses import dataclass
from fractions import Fraction
from typing import Any

Work = Callable[[Mapping[str, Any]], Awaitable[Any]]
Start = Callable[[str], Awaitable[None]]
Groups = dict[str, list[str]]


# ---------------------------------------------------------------------------
# The existing codebase, which the candidate reads
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Step:
    """One unit of work. `inputs` names the steps whose outputs `work` receives."""
    name: str
    inputs: tuple[str, ...]
    work: Work


@dataclass(frozen=True)
class Job:
    """One thing the platform starts. Its steps run one after another."""
    name: str
    parents: tuple[str, ...]
    steps: tuple[Step, ...]


def check_jobs(jobs: Sequence[Job]) -> None:
    """Raise ValueError when names, parents, steps or step inputs are not consistent."""
    by_name = {job.name: job for job in jobs}
    if len(by_name) != len(jobs):
        raise ValueError("two jobs share a name")
    step_names = [step.name for job in jobs for step in job.steps]
    if len(set(step_names)) != len(step_names):
        raise ValueError("two steps share a name")
    for job in jobs:
        if not job.steps:
            raise ValueError(f"job {job.name!r} has no steps")
        if len(set(job.parents)) != len(job.parents):
            raise ValueError(f"job {job.name!r} lists a parent twice")
        if job.name in job.parents:
            raise ValueError(f"job {job.name!r} is its own parent")
        for parent in job.parents:
            if parent not in by_name:
                raise ValueError(f"job {job.name!r} has an unknown parent {parent!r}")
        wanted = {name for step in job.steps for name in step.inputs}
        if not wanted:
            continue
        visible = {step.name for parent in job.parents for step in by_name[parent].steps}
        for step in job.steps:
            for name in step.inputs:
                if name not in visible:
                    raise ValueError(f"step {step.name!r} cannot see the output of {name!r}")
            visible.add(step.name)


async def run_jobs(jobs: Sequence[Job], start: Start) -> dict[str, Any]:
    """Return the output of every step, keyed by step name."""
    check_jobs(jobs)
    children: dict[str, list[Job]] = {job.name: [] for job in jobs}
    unfinished_parents = {job.name: len(job.parents) for job in jobs}
    for job in jobs:
        for parent in job.parents:
            children[parent].append(job)
    outputs: dict[str, Any] = {}
    finished = 0

    async def run_one(job: Job) -> None:
        nonlocal finished
        await start(job.name)
        for step in job.steps:
            outputs[step.name] = await step.work({name: outputs[name] for name in step.inputs})
        finished += 1
        for child in children[job.name]:
            unfinished_parents[child.name] -= 1
            if unfinished_parents[child.name] == 0:
                group.create_task(run_one(child))

    async with asyncio.TaskGroup() as group:
        for job in jobs:
            if not job.parents:
                group.create_task(run_one(job))
    if finished != len(jobs):
        raise ValueError("the jobs contain a cycle")
    return outputs


# ---------------------------------------------------------------------------
# Shared helper for the new code
# ---------------------------------------------------------------------------

def _in_dependency_order(jobs: Sequence[Job]) -> list[Job]:
    """Return the jobs with every parent before its children (Kahn's algorithm)."""
    check_jobs(jobs)
    children: dict[str, list[Job]] = {job.name: [] for job in jobs}
    missing = {job.name: len(job.parents) for job in jobs}
    for job in jobs:
        for parent in job.parents:
            children[parent].append(job)
    ready = deque(job for job in jobs if not job.parents)
    ordered: list[Job] = []
    while ready:
        job = ready.popleft()
        ordered.append(job)
        for child in children[job.name]:
            missing[child.name] -= 1
            if missing[child.name] == 0:
                ready.append(child)
    if len(ordered) != len(jobs):
        raise ValueError("the jobs contain a cycle")
    return ordered


# ---------------------------------------------------------------------------
# Base problem: the two missing functions
# ---------------------------------------------------------------------------

def group_jobs(jobs: Sequence[Job]) -> Groups:
    """Return the groups that form when every job with exactly one parent joins that parent."""
    leader: dict[str, str] = {}
    groups: Groups = {}
    for job in _in_dependency_order(jobs):
        # The parent comes first in this order, so its leader is already final.
        head = leader[job.parents[0]] if len(job.parents) == 1 else job.name
        leader[job.name] = head
        groups.setdefault(head, []).append(job.name)
    return groups


def merge_jobs(jobs: Sequence[Job], groups: Mapping[str, Sequence[str]]) -> list[Job]:
    """Return one job per group, ready for run_jobs."""
    _in_dependency_order(jobs)  # rejects bad names and cycles
    by_name = {job.name: job for job in jobs}
    leader: dict[str, str] = {}
    for head, members in groups.items():
        if not members or members[0] != head:
            raise ValueError(f"group {head!r} must list {head!r} first")
        for position, name in enumerate(members):
            if name not in by_name:
                raise ValueError(f"group {head!r} has an unknown job {name!r}")
            if name in leader:
                raise ValueError(f"job {name!r} appears twice in the groups")
            parents = by_name[name].parents
            # Only the first member may wait for work outside the group. This one check
            # keeps the steps in a legal order and keeps the merged graph free of cycles.
            if position > 0 and not (parents and all(leader.get(p) == head for p in parents)):
                raise ValueError(f"job {name!r} cannot run inside group {head!r}")
            leader[name] = head
    if len(leader) != len(by_name):
        raise ValueError("some job is in no group")

    merged = []
    for head, members in groups.items():
        # dict.fromkeys drops repeats: two old parents may now live in the same group.
        parents = tuple(dict.fromkeys(leader[p] for p in by_name[head].parents))
        steps = tuple(step for name in members for step in by_name[name].steps)
        merged.append(Job(head, parents, steps))
    return merged


# ---------------------------------------------------------------------------
# Variants
# ---------------------------------------------------------------------------

def group_jobs_repeatedly(jobs: Sequence[Job]) -> Groups:
    """Variant 1: Return the groups left when the base rule is applied until nothing changes."""
    leader: dict[str, str] = {}
    groups: Groups = {}
    for job in _in_dependency_order(jobs):
        parent_leaders = {leader[p] for p in job.parents}
        # All parents already share one group, so this job has one parent after merging.
        head = parent_leaders.pop() if len(parent_leaders) == 1 else job.name
        leader[job.name] = head
        groups.setdefault(head, []).append(job.name)
    return groups


def group_only_children(jobs: Sequence[Job]) -> Groups:
    """Variant 2: Return the groups when a job joins its one parent only if it is that parent's one child."""
    child_count = {job.name: 0 for job in jobs}
    ordered = _in_dependency_order(jobs)
    for job in ordered:
        for parent in job.parents:
            child_count[parent] += 1
    leader: dict[str, str] = {}
    groups: Groups = {}
    for job in ordered:
        joins = len(job.parents) == 1 and child_count[job.parents[0]] == 1
        head = leader[job.parents[0]] if joins else job.name
        leader[job.name] = head
        groups.setdefault(head, []).append(job.name)
    return groups


# ---------------------------------------------------------------------------
# Follow-ups with code
# ---------------------------------------------------------------------------

def _check_time(what: str, value: Any) -> None:
    """Raise ValueError unless the value is a finite number that is not negative."""
    # bool is a subclass of int, so it needs its own test.
    if isinstance(value, bool) or not isinstance(value, (int, float, Fraction)):
        raise ValueError(f"{what} must be a number")
    if isinstance(value, float) and not math.isfinite(value) or value < 0:
        raise ValueError(f"{what} must be finite and not negative")


def finish_time(jobs: Sequence[Job], startup: float, seconds: Mapping[str, float]) -> float:
    """Follow-up 1: Return when the last job ends if any number of jobs may run at once."""
    _check_time("startup", startup)
    ends: dict[str, float] = {}
    for job in _in_dependency_order(jobs):
        end = max((ends[p] for p in job.parents), default=0) + startup
        for step in job.steps:
            if step.name not in seconds:
                raise ValueError(f"no duration for step {step.name!r}")
            duration = seconds[step.name]
            _check_time(f"the duration of step {step.name!r}", duration)
            end += duration
        ends[job.name] = end
    return max(ends.values(), default=0)


def fastest_groups(jobs: Sequence[Job], startup: float, seconds: Mapping[str, float]) -> Groups:
    """Follow-up 2: Return the groups of whichever of the three rules finishes first."""
    plans = [rule(jobs) for rule in (group_only_children, group_jobs, group_jobs_repeatedly)]
    finish_time(jobs, startup, seconds)  # rejects bad or missing times
    # A float sum depends on the order of the additions, so equal plans could look different.
    # Fractions add exactly.
    exact = {step.name: Fraction(seconds[step.name]) for job in jobs for step in job.steps}
    return min(plans, key=lambda plan: (finish_time(merge_jobs(jobs, plan), Fraction(startup), exact),
                                        len(plan)))
