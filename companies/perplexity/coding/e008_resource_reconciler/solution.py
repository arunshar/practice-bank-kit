"""Resource reconciler: compare desired config, recorded state and the live remote.

Parts 1 and 2 follow the reported question. Parts 3 to 6 are a practice extension.
"""
from __future__ import annotations

import heapq
from dataclasses import dataclass, field
from enum import Enum
from typing import Iterable, Mapping, MutableMapping, Protocol, Sequence


class RemoteError(Exception):
    """A remote call failed. The caller cannot tell whether it took effect."""


class CycleError(ValueError):
    """The dependencies form a cycle."""


class StalePlanError(ValueError):
    """The recorded state no longer matches the state that the plan used."""


class Action(Enum):
    CREATE = "CREATE"
    UPDATE = "UPDATE"
    DELETE = "DELETE"


@dataclass(frozen=True)
class ResourceSpec:
    """What the user wants at one address."""
    type: str
    attributes: Mapping[str, str] = field(default_factory=dict)
    depends_on: tuple[str, ...] = ()


@dataclass(frozen=True)
class ResourceBinding:
    """What the recorded state remembers about one address."""
    type: str
    remote_id: str
    depends_on: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if not isinstance(self.remote_id, str) or not self.remote_id:
            raise ValueError("remote_id must be a non-empty string")


@dataclass(frozen=True)
class Change:
    """One planned step. remote_id is the recorded id at plan time, or None."""
    action: Action
    address: str
    spec: ResourceSpec | None = None
    remote_id: str | None = None
    changed: Mapping[str, str] = field(default_factory=dict)


@dataclass(frozen=True)
class ApplyReport:
    """The addresses that were applied, that failed (with a message) and that were skipped."""
    applied: list[str]
    failed: dict[str, str]
    skipped: list[str]


class RemoteClient(Protocol):
    """The remote API. Every method may raise RemoteError."""

    def create(self, spec: ResourceSpec) -> str:
        """Return the id of a new live resource."""
        ...

    def read(self, remote_id: str) -> Mapping[str, str] | None:
        """Return the live attributes, or None when the resource does not exist."""
        ...

    def update(self, remote_id: str, changed: Mapping[str, str]) -> None:
        """Set the given attributes and leave the others alone."""
        ...

    def delete(self, remote_id: str) -> None:
        """Remove the resource. A missing id is not an error."""
        ...


# --------------------------------------------------------------------------- helpers

def _check_addresses(addresses: Iterable[str]) -> None:
    for address in addresses:
        if not isinstance(address, str) or not address:
            raise ValueError(f"address must be a non-empty string, got {address!r}")


def _binding_for(spec: ResourceSpec, remote_id: str) -> ResourceBinding:
    return ResourceBinding(spec.type, remote_id, tuple(spec.depends_on))


def _check_plan(changes: Sequence[Change], state: Mapping[str, ResourceBinding]) -> None:
    """Reject a repeated address, a malformed change or an outdated plan before any remote call."""
    seen: set[str] = set()
    for change in changes:
        if change.address in seen:
            raise ValueError(f"two changes for {change.address!r}")
        seen.add(change.address)
        if change.action is not Action.DELETE and change.spec is None:
            raise ValueError(f"{change.action.value} of {change.address!r} needs a spec")
        if change.action is not Action.CREATE and change.remote_id is None:
            raise ValueError(f"{change.action.value} of {change.address!r} needs a remote id")
        binding = state.get(change.address)
        if (binding.remote_id if binding else None) != change.remote_id:
            raise StalePlanError(f"{change.address!r} changed after the plan was built")


def _update_for(address: str, spec: ResourceSpec, binding: ResourceBinding,
                live: Mapping[str, str]) -> Change | None:
    """The UPDATE that a live resource needs, or None when it already matches."""
    if spec.type != binding.type:
        raise ValueError(f"{address!r} changes type, which needs a replacement")
    changed = {k: v for k, v in spec.attributes.items() if k not in live or live[k] != v}
    if changed or set(spec.depends_on) != set(binding.depends_on):
        return Change(Action.UPDATE, address, spec, binding.remote_id, changed)
    return None


def _smallest_order(before: Mapping[str, set[str]]) -> list[str]:
    """Kahn's algorithm with a min-heap. before[x] holds the nodes that must precede x."""
    waiting = {node: len(needs) for node, needs in before.items()}
    after: dict[str, list[str]] = {node: [] for node in before}
    for node, needs in before.items():
        for need in needs:
            after[need].append(node)
    ready = [node for node, count in waiting.items() if count == 0]
    heapq.heapify(ready)
    order: list[str] = []
    while ready:
        node = heapq.heappop(ready)
        order.append(node)
        for nxt in after[node]:
            waiting[nxt] -= 1
            if waiting[nxt] == 0:
                heapq.heappush(ready, nxt)
    if len(order) != len(before):
        stuck = sorted(node for node, count in waiting.items() if count > 0)
        raise CycleError(f"dependency cycle reaches {stuck}")
    return order


# --------------------------------------------------------------------------- Parts 1 and 2

def plan_creates(desired: Mapping[str, ResourceSpec], state: Mapping[str, ResourceBinding],
                 client: RemoteClient) -> list[Change]:
    """Part 1: Return the CREATE changes in ascending address order."""
    _check_addresses(desired)
    changes: list[Change] = []
    for address in sorted(desired):
        binding = state.get(address)
        # A RemoteError from read propagates. "I could not look" must not become "it is gone".
        if binding is None:
            changes.append(Change(Action.CREATE, address, desired[address]))
        elif client.read(binding.remote_id) is None:
            changes.append(Change(Action.CREATE, address, desired[address], binding.remote_id))
    return changes


def apply_creates(changes: Sequence[Change], state: MutableMapping[str, ResourceBinding],
                  client: RemoteClient) -> None:
    """Part 2: Create each resource and record its binding in state."""
    for change in changes:
        if change.action is not Action.CREATE:
            raise ValueError(f"expected only CREATE changes, got {change.action}")
    _check_plan(changes, state)
    for change in changes:
        remote_id = client.create(change.spec)
        # Record at once, so a later failure cannot lose this id.
        state[change.address] = _binding_for(change.spec, remote_id)


# --------------------------------------------------------------------------- Parts 3 to 6

def plan_updates(desired: Mapping[str, ResourceSpec], state: Mapping[str, ResourceBinding],
                 client: RemoteClient) -> list[Change]:
    """Part 3: Return the UPDATE changes in ascending address order."""
    _check_addresses(desired)
    changes: list[Change] = []
    for address in sorted(desired):
        binding = state.get(address)
        if binding is None:
            continue
        live = client.read(binding.remote_id)
        if live is not None:
            update = _update_for(address, desired[address], binding, live)
            if update is not None:
                changes.append(update)
    return changes


def plan_deletes(desired: Mapping[str, ResourceSpec],
                 state: Mapping[str, ResourceBinding]) -> list[Change]:
    """Part 4: Return the DELETE changes in ascending address order."""
    return [Change(Action.DELETE, address, None, state[address].remote_id)
            for address in sorted(state) if address not in desired]


def plan(desired: Mapping[str, ResourceSpec], state: Mapping[str, ResourceBinding],
         client: RemoteClient) -> list[Change]:
    """Part 5: Return one full plan that respects the dependencies."""
    _check_addresses(desired)
    needs: dict[str, set[str]] = {}
    for address, spec in desired.items():
        needs[address] = set(spec.depends_on)
        for dep in needs[address]:
            if dep not in desired:
                raise ValueError(f"{address!r} depends on {dep!r}, which is not desired")
    # Both orders are computed first, so a bad config fails before any remote read.
    keep_order = _smallest_order(needs)

    # A removed resource waits for every removed resource that uses it.
    users: dict[str, set[str]] = {address: set() for address in state if address not in desired}
    for address in users:
        for dep in state[address].depends_on:
            if dep in users:
                users[dep].add(address)
    delete_order = _smallest_order(users)

    changes: list[Change] = []
    for address in keep_order:
        spec, binding = desired[address], state.get(address)
        live = client.read(binding.remote_id) if binding else None
        if binding is None or live is None:
            old_id = binding.remote_id if binding else None
            changes.append(Change(Action.CREATE, address, spec, old_id))
        else:
            update = _update_for(address, spec, binding, live)
            if update is not None:
                changes.append(update)
    for address in delete_order:
        changes.append(Change(Action.DELETE, address, None, state[address].remote_id))
    return changes


def apply_plan(changes: Sequence[Change], state: MutableMapping[str, ResourceBinding],
               client: RemoteClient) -> ApplyReport:
    """Part 6: Return a report after running every change that is still safe to run."""
    _check_plan(changes, state)
    applied: list[str] = []
    failed: dict[str, str] = {}
    skipped: list[str] = []
    blocked: set[str] = set()  # creates and updates that did not happen

    # users[x] holds the addresses whose recorded binding still names x.
    users: dict[str, set[str]] = {}
    for address, binding in state.items():
        for dep in binding.depends_on:
            users.setdefault(dep, set()).add(address)

    def record(address: str, new: ResourceBinding | None) -> None:
        """Replace or drop one binding and keep users in step with it."""
        old = state.get(address)
        for dep in old.depends_on if old else ():
            users[dep].discard(address)
        if new is None:
            del state[address]
        else:
            state[address] = new
            for dep in new.depends_on:
                users.setdefault(dep, set()).add(address)

    for change in changes:
        address, spec = change.address, change.spec
        if change.action is Action.DELETE:
            unsafe = any(user != address for user in users.get(address, ()))
        else:
            unsafe = any(dep in blocked for dep in spec.depends_on)
        if unsafe:
            skipped.append(address)
            blocked.add(address)
            continue
        try:
            if change.action is Action.CREATE:
                record(address, _binding_for(spec, client.create(spec)))
            elif change.action is Action.UPDATE:
                if change.changed:  # only the recorded dependencies differ otherwise
                    client.update(change.remote_id, change.changed)
                record(address, _binding_for(spec, change.remote_id))
            else:
                client.delete(change.remote_id)
                record(address, None)
        except RemoteError as error:
            failed[address] = str(error)
            blocked.add(address)
        else:
            applied.append(address)
    return ApplyReport(applied, failed, skipped)
