"""s015: Org chart report count with edge updates and moves.

- OrgChart is the base problem, and OrgChart.list_reports is the variant that returns ids.
- BusyOrgChart is the follow-up for a huge org that changes constantly.
- UserClient is the variant with an in-memory user store behind REST-style calls.
"""
from __future__ import annotations

from random import Random
from typing import Any, Iterable, Optional


# ---------------------------------------------------------------- input checks

def _check_id(person_id: int) -> int:
    """Accept only a non-negative int. bool is a subclass of int, so reject it by name."""
    if isinstance(person_id, bool) or not isinstance(person_id, int) or person_id < 0:
        raise ValueError(f"an id must be a non-negative integer, got {person_id!r}")
    return person_id


def _known(manager: dict[int, Optional[int]], person_id: int) -> int:
    _check_id(person_id)
    if person_id not in manager:
        raise ValueError(f"person {person_id} is not in the org chart")
    return person_id


def _load(edges: Iterable[tuple[int, int]]
          ) -> tuple[dict[int, Optional[int]], dict[int, dict[int, None]], list[int]]:
    """Validate the edges. Return manager map, reports map and a top-down order.

    Each reports entry is a dict used as an ordered set, so one report can be removed in
    O(1) time without losing the joining order.
    """
    manager: dict[int, Optional[int]] = {}
    reports: dict[int, dict[int, None]] = {}
    for boss, employee in edges:
        for person in (_check_id(boss), _check_id(employee)):
            if person not in manager:
                manager[person] = None
                reports[person] = {}
        if manager[employee] is not None:
            raise ValueError(f"person {employee} has more than one manager edge")
        manager[employee] = boss
        reports[boss][employee] = None

    # Start from everyone who never appears as an employee. People on a cycle all have a
    # manager and hang below no such person, so this walk never reaches them.
    order = [person for person, boss in manager.items() if boss is None]
    for person in order:  # the list grows while we read it, which makes it a queue
        order.extend(reports[person])
    if len(order) != len(manager):
        raise ValueError("the edges contain a cycle")
    return manager, reports, order


# ---------------------------------------------------------------- base problem

class OrgChart:
    """Reporting lines of a company, built from (manager_id, employee_id) pairs."""

    def __init__(self, edges: Iterable[tuple[int, int]] = ()) -> None:
        self._manager, self._reports, order = _load(edges)
        # _size[p] counts p and everyone below p.
        self._size = dict.fromkeys(order, 1)
        for person in reversed(order):  # reports come before their manager here
            boss = self._manager[person]
            if boss is not None:
                self._size[boss] += self._size[person]

    def count_reports(self, person_id: int) -> int:
        """Return the number of direct and indirect reports, without the person."""
        return self._size[_known(self._manager, person_id)] - 1

    def list_reports(self, person_id: int) -> list[int]:
        """Return every direct and indirect report, nearest level first.

        Reports of one manager appear in the order in which they joined that manager.
        """
        found = list(self._reports[_known(self._manager, person_id)])
        for person in found:  # again a list that serves as its own queue
            found.extend(self._reports[person])
        return found

    def top_people(self) -> list[int]:
        """Return the ids of all people without a manager, in ascending order."""
        return sorted(p for p, boss in self._manager.items() if boss is None)

    def add_edge(self, manager_id: int, employee_id: int) -> None:
        """Make employee_id a direct report of manager_id. Unknown people are created."""
        _check_id(manager_id)
        _check_id(employee_id)
        if self._manager.get(employee_id) is not None:
            raise ValueError(f"person {employee_id} already has a manager")
        self._reject_cycle(employee_id, manager_id)
        # Every check has passed, so the state may change now.
        for person in (manager_id, employee_id):
            if person not in self._manager:
                self._manager[person] = None
                self._reports[person] = {}
                self._size[person] = 1
        self._link(manager_id, employee_id)

    def move(self, employee_id: int, new_manager_id: int) -> None:
        """Give employee_id a new manager. The employee's whole organization comes along."""
        old_manager = self._manager[_known(self._manager, employee_id)]
        _known(self._manager, new_manager_id)
        if old_manager is None:
            raise ValueError(f"person {employee_id} has no manager, so use add_edge")
        self._reject_cycle(employee_id, new_manager_id)
        if new_manager_id == old_manager:
            return
        del self._reports[old_manager][employee_id]
        self._add_upward(old_manager, -self._size[employee_id])
        self._link(new_manager_id, employee_id)

    def _reject_cycle(self, employee_id: int, manager_id: int) -> None:
        """Raise when manager_id is the employee or sits below the employee."""
        above: Optional[int] = manager_id
        while above is not None:
            if above == employee_id:
                raise ValueError(f"{manager_id} cannot manage {employee_id}: this makes a cycle")
            above = self._manager.get(above)

    def _link(self, manager_id: int, employee_id: int) -> None:
        self._manager[employee_id] = manager_id
        self._reports[manager_id][employee_id] = None
        self._add_upward(manager_id, self._size[employee_id])

    def _add_upward(self, person: Optional[int], delta: int) -> None:
        """Add delta to the size of this person and of everyone above."""
        while person is not None:
            self._size[person] += delta
            person = self._manager[person]


# ---------------------------------------------------------------- follow-up: constant change

class BusyOrgChart:
    """Same results as OrgChart for count_reports, add_edge and move."""

    # Walk each reporting tree depth first and write an "enter" token and a "leave" token
    # for each person. An organization is then one contiguous run of tokens, so a move cuts
    # one run out and pastes it before the "leave" token of the new manager. Each top person
    # owns one token sequence. A sequence is stored in a treap, which is a binary tree that
    # random priorities keep shallow. Token 0 means "no token".

    def __init__(self, edges: Iterable[tuple[int, int]] = ()) -> None:
        self._manager: dict[int, Optional[int]] = {}
        self._enter: dict[int, int] = {}
        self._leave: dict[int, int] = {}
        self._random = Random(15)
        self._left, self._right, self._up = [0], [0], [0]
        self._priority, self._count = [2.0], [0]
        manager, _, order = _load(edges)
        for person in order:  # managers first, so each attach adds one single person
            self._create(person)
            boss = manager[person]
            if boss is not None:
                self._attach(boss, person)

    def count_reports(self, person_id: int) -> int:
        """Return the number of direct and indirect reports, without the person."""
        _known(self._manager, person_id)
        # Between the two tokens of a person, each report has exactly two tokens.
        return (self._rank(self._leave[person_id]) - self._rank(self._enter[person_id]) - 1) // 2

    def add_edge(self, manager_id: int, employee_id: int) -> None:
        """Make employee_id a direct report of manager_id. Unknown people are created."""
        _check_id(manager_id)
        _check_id(employee_id)
        if self._manager.get(employee_id) is not None:
            raise ValueError(f"person {employee_id} already has a manager")
        self._reject_cycle(employee_id, manager_id)
        for person in (manager_id, employee_id):
            if person not in self._manager:
                self._create(person)
        self._attach(manager_id, employee_id)

    def move(self, employee_id: int, new_manager_id: int) -> None:
        """Give employee_id a new manager. The employee's whole organization comes along."""
        old_manager = self._manager[_known(self._manager, employee_id)]
        _known(self._manager, new_manager_id)
        if old_manager is None:
            raise ValueError(f"person {employee_id} has no manager, so use add_edge")
        self._reject_cycle(employee_id, new_manager_id)
        if new_manager_id == old_manager:
            return
        before, _ = self._split(self._enter[employee_id], token_goes_left=False)
        _, after = self._split(self._leave[employee_id], token_goes_left=True)
        self._merge(before, after)
        self._attach(new_manager_id, employee_id)

    def _reject_cycle(self, employee_id: int, manager_id: int) -> None:
        inside = manager_id == employee_id
        if not inside and employee_id in self._manager and manager_id in self._manager:
            spot, first = self._enter[manager_id], self._enter[employee_id]
            if self._root(spot) == self._root(first):
                last = self._leave[employee_id]
                inside = self._rank(first) < self._rank(spot) < self._rank(last)
        if inside:
            raise ValueError(f"{manager_id} cannot manage {employee_id}: this makes a cycle")

    def _create(self, person: int) -> None:
        self._manager[person] = None
        for index in (self._enter, self._leave):
            index[person] = len(self._priority)
            self._left.append(0)
            self._right.append(0)
            self._up.append(0)
            self._priority.append(self._random.random())
            self._count.append(1)
        self._merge(self._enter[person], self._leave[person])

    def _attach(self, manager_id: int, employee_id: int) -> None:
        """Paste the employee's own sequence just before the manager's leave token."""
        run = self._root(self._enter[employee_id])
        before, after = self._split(self._leave[manager_id], token_goes_left=False)
        self._merge(self._merge(before, run), after)
        self._manager[employee_id] = manager_id

    # ---- treap plumbing

    def _pull(self, t: int) -> None:
        self._count[t] = self._count[self._left[t]] + 1 + self._count[self._right[t]]

    def _root(self, t: int) -> int:
        while self._up[t]:
            t = self._up[t]
        return t

    def _rank(self, t: int) -> int:
        """Return the number of tokens before t in its sequence."""
        rank = self._count[self._left[t]]
        while self._up[t]:
            above = self._up[t]
            if self._right[above] == t:
                rank += self._count[self._left[above]] + 1
            t = above
        return rank

    def _split(self, token: int, token_goes_left: bool) -> tuple[int, int]:
        """Cut the sequence next to token. Return the roots of the two parts."""
        if token_goes_left:
            left_part, right_part = token, self._right[token]
            self._right[token] = 0
        else:
            left_part, right_part = self._left[token], token
            self._left[token] = 0
        self._pull(token)
        child, above = token, self._up[token]
        while above:  # climb, and give each ancestor to the part on its side of the cut
            next_above = self._up[above]
            if self._right[above] == child:
                self._right[above] = left_part
                self._up[left_part] = above
                left_part = above
            else:
                self._left[above] = right_part
                self._up[right_part] = above
                right_part = above
            self._pull(above)
            child, above = above, next_above
        self._up[left_part] = self._up[right_part] = 0
        return left_part, right_part

    def _merge(self, a: int, b: int) -> int:
        """Join two sequences, a before b. The recursion depth is the treap height."""
        if not a or not b:
            return a or b
        if self._priority[a] < self._priority[b]:
            child = self._right[a] = self._merge(self._right[a], b)
            top = a
        else:
            child = self._left[b] = self._merge(a, self._left[b])
            top = b
        self._up[child] = top
        self._pull(top)
        return top


# ---------------------------------------------------------------- variant: user store over REST

class Response:
    """Result of one call: a status_code attribute and a json() method."""

    def __init__(self, status_code: int, body: Any) -> None:
        self.status_code = status_code
        self._body = body

    def json(self) -> Any:
        """Return the response body."""
        return self._body


class UserClient:
    """In-memory user service, called the way a web test client is called."""

    def __init__(self) -> None:
        self._users: dict[int, dict[str, Any]] = {}
        self._reports: dict[int, dict[int, None]] = {}

    def post(self, path: str, json: Any) -> Response:
        """Create a user at /user/. Return 201 and the user."""
        if path != "/user/":
            return _error(404, "no such route")
        user = _read_body(json, need_id=True)
        if user is None:
            return _error(422, "bad body")
        if user["id"] in self._users:
            return _error(409, "the id is taken")
        if not self._manager_is_valid(user["id"], user["manager_id"]):
            return _error(409, "bad manager")
        self._users[user["id"]] = user
        self._reports[user["id"]] = {}
        if user["manager_id"] is not None:
            self._reports[user["manager_id"]][user["id"]] = None
        return Response(201, dict(user))

    def get(self, path: str) -> Response:
        """Return 200 with one user, or with a list of users for /user/{id}/reports."""
        user_id, wants_reports = _read_path(path)
        if user_id not in self._users:
            return _error(404, "not found")
        if not wants_reports:
            return Response(200, dict(self._users[user_id]))
        found = list(self._reports[user_id])
        for person in found:  # the list serves as its own queue
            found.extend(self._reports[person])
        return Response(200, [dict(self._users[person]) for person in found])

    def put(self, path: str, json: Any) -> Response:
        """Replace the name and the manager at /user/{id}. Return 200 and the user."""
        user_id, wants_reports = _read_path(path)
        if user_id not in self._users or wants_reports:
            return _error(404, "not found")
        user = _read_body(json, need_id=False)
        if user is None:
            return _error(422, "bad body")
        if not self._manager_is_valid(user_id, user["manager_id"]):
            return _error(409, "bad manager")
        old, new = self._users[user_id]["manager_id"], user["manager_id"]
        if old != new:
            if old is not None:
                del self._reports[old][user_id]
            if new is not None:
                self._reports[new][user_id] = None
        self._users[user_id] = {"id": user_id, "name": user["name"], "manager_id": new}
        return Response(200, dict(self._users[user_id]))

    def delete(self, path: str) -> Response:
        """Delete a user without reports at /user/{id}. Return 200 and the deleted user."""
        user_id, wants_reports = _read_path(path)
        if user_id not in self._users or wants_reports:
            return _error(404, "not found")
        if self._reports[user_id]:
            return _error(409, "the user still has reports")
        user = self._users.pop(user_id)
        del self._reports[user_id]
        if user["manager_id"] is not None:
            del self._reports[user["manager_id"]][user_id]
        return Response(200, user)

    def _manager_is_valid(self, user_id: int, manager_id: Optional[int]) -> bool:
        """Check that the manager exists and is neither the user nor below the user."""
        if manager_id is None:
            return True
        if manager_id not in self._users:
            return False
        above: Optional[int] = manager_id
        while above is not None:
            if above == user_id:
                return False
            above = self._users[above]["manager_id"]
        return True


def _error(status_code: int, detail: str) -> Response:
    return Response(status_code, {"detail": detail})


def _is_id(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value >= 0


def _read_body(body: Any, need_id: bool) -> Optional[dict[str, Any]]:
    """Return a clean user record, or None for a malformed body. Extra keys are ignored."""
    if not isinstance(body, dict):
        return None
    name, manager_id = body.get("name"), body.get("manager_id")
    if not isinstance(name, str) or not name:
        return None
    if manager_id is not None and not _is_id(manager_id):
        return None
    if need_id and not _is_id(body.get("id")):
        return None
    return {"id": body.get("id"), "name": name, "manager_id": manager_id}


def _read_path(path: str) -> tuple[Optional[int], bool]:
    """Split /user/{id} or /user/{id}/reports into the id and a reports flag."""
    parts = path.split("/")
    wants_reports = len(parts) == 4 and parts[3] == "reports"
    if parts[:2] != ["", "user"] or not (len(parts) == 3 or wants_reports):
        return None, False
    # str.isdigit would also accept digits from other scripts.
    if not parts[2] or any(ch not in "0123456789" for ch in parts[2]):
        return None, False
    try:
        return int(parts[2]), wants_reports
    except ValueError:  # Python refuses to convert thousands of digits by default
        return None, False
