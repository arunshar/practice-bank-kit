"""Throne inheritance: births, deaths and the order of succession."""

from typing import Dict, List, Optional, Set


class ThroneInheritance:
    """A royal family that starts with one king.

    Every method raises ValueError for a name that is invalid or unknown.
    """

    def __init__(self, kingName: str) -> None:
        """Start the family with a living king and nobody else."""
        self._check_format(kingName)
        self._king = kingName
        # Children are appended at birth, so each list runs oldest to youngest.
        self._children: Dict[str, List[str]] = {kingName: []}
        self._dead: Set[str] = set()
        # These two maps serve only firstHeirs and nextAfter.
        self._parent: Dict[str, Optional[str]] = {kingName: None}
        self._rank: Dict[str, int] = {kingName: 0}  # index among the siblings

    def birth(self, parentName: str, childName: str) -> None:
        """Record childName as the youngest child of the living parentName.

        Raise ValueError if the parent is unknown or dead, or if the child's
        name is invalid or was ever used before.
        """
        self._check_known(parentName)
        if parentName in self._dead:
            raise ValueError(f"parent is dead: {parentName!r}")
        self._check_format(childName)
        if childName in self._children:
            raise ValueError(f"name already used: {childName!r}")
        siblings = self._children[parentName]
        self._parent[childName] = parentName
        self._rank[childName] = len(siblings)
        siblings.append(childName)
        self._children[childName] = []

    def death(self, name: str) -> None:
        """Record that name has died. Raise ValueError if already dead."""
        self._check_known(name)
        if name in self._dead:
            raise ValueError(f"already dead: {name!r}")
        # The person stays in the tree, because the descendants keep their places.
        self._dead.add(name)

    def getInheritanceOrder(self) -> List[str]:
        """Return a new list of the living people in order of inheritance."""
        order: List[str] = []
        stack = [self._king]
        while stack:
            person = stack.pop()
            if person not in self._dead:
                order.append(person)
            # Push the youngest first, so that the oldest is popped first.
            stack.extend(reversed(self._children[person]))
        return order

    def firstHeirs(self, limit: int) -> List[str]:
        """Return the first `limit` living people in order of inheritance.

        Return all of them if fewer are alive. Raise ValueError if limit is
        negative or is not an integer.
        """
        if not isinstance(limit, int) or isinstance(limit, bool) or limit < 0:
            raise ValueError("limit must be a non-negative integer")
        heirs: List[str] = []
        person: Optional[str] = self._king
        while person is not None and len(heirs) < limit:
            if person not in self._dead:
                heirs.append(person)
            person = self._step(person)
        return heirs

    def nextAfter(self, name: str) -> Optional[str]:
        """Return the first living person who comes after name in the order.

        The person `name` may be dead. Return None if nobody living follows.
        """
        self._check_known(name)
        person = self._step(name)
        while person is not None and person in self._dead:
            person = self._step(person)
        return person

    def _step(self, person: str) -> Optional[str]:
        """Return the next person in preorder, dead or alive."""
        if self._children[person]:
            return self._children[person][0]
        # Climb until some ancestor-or-self has a younger sibling.
        current = person
        parent = self._parent[current]
        while parent is not None:
            younger = self._rank[current] + 1
            if younger < len(self._children[parent]):
                return self._children[parent][younger]
            current, parent = parent, self._parent[parent]
        return None

    @staticmethod
    def _check_format(name: str) -> None:
        if not isinstance(name, str) or not name:
            raise ValueError("a name must be a non-empty string")

    def _check_known(self, name: str) -> None:
        self._check_format(name)
        if name not in self._children:
            raise ValueError(f"unknown person: {name!r}")


class ReadHeavyThroneInheritance(ThroneInheritance):
    """The same behavior, meant for many order requests and few changes."""

    def __init__(self, kingName: str) -> None:
        """Start the family with a living king and nobody else."""
        super().__init__(kingName)
        self._saved: Optional[List[str]] = None

    def birth(self, parentName: str, childName: str) -> None:
        """Do the same as ThroneInheritance.birth."""
        super().birth(parentName, childName)
        self._saved = None

    def death(self, name: str) -> None:
        """Do the same as ThroneInheritance.death."""
        super().death(name)
        self._saved = None

    def getInheritanceOrder(self) -> List[str]:
        """Return a new list of the living people in order of inheritance."""
        if self._saved is None:
            self._saved = super().getInheritanceOrder()
        # A copy keeps the caller from changing the saved list.
        return list(self._saved)
