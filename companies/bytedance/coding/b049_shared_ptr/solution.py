"""b049: a Python model of the C++ shared pointer in shared_ptr.h and shared_ptr_ext.h.

The interview answer is the C++ code. This model follows the same ownership rules, so the rules
can be drilled and tested in Python. Python has no destructors that run at a fixed point, so the
special members of C++ become plain methods:

  SharedPtr<T> p(raw)   p = SharedPtr(raw)       ~SharedPtr()   p.destroy()
  SharedPtr<T> q(p)     q = p.copy()             *p and p->     p.deref()
  SharedPtr<T> q(move)  q = p.move()             bool(p)        bool(p)
  q = p                 q.copy_assign(p)         delete raw     raw.delete()
  q = std::move(p)      q.move_assign(p)

A C++ assert becomes a ValueError here.
"""
from __future__ import annotations

import threading
from typing import Callable, Generic, Optional, Protocol, TypeVar


class Deletable(Protocol):
    """A target. Its delete method stands for the C++ delete expression."""

    def delete(self) -> None: ...


T = TypeVar("T", bound=Deletable)


class _Control:
    """The shared control block of the base problem. It starts with one owner."""

    def __init__(self) -> None:
        self.owners = 1

    def add_owner(self) -> None:
        self.owners += 1

    def drop_owner(self) -> bool:
        """Remove one owner and return True when it was the last one."""
        self.owners -= 1
        return self.owners == 0

    def dispose(self, target: Deletable) -> None:
        target.delete()


class SharedPtr(Generic[T]):
    """Base problem: shared ownership with a reference count, for one thread."""

    def __init__(self, raw: Optional[T] = None) -> None:
        self._ptr: Optional[T] = raw
        self._control: Optional[_Control] = None if raw is None else _Control()

    # Construction from another handle

    def copy(self) -> "SharedPtr[T]":
        """Copy constructor: the new handle is one more owner."""
        result = type(self)()
        if self._control is not None:
            self._control.add_owner()
            result._ptr, result._control = self._ptr, self._control
        return result

    def move(self) -> "SharedPtr[T]":
        """Move constructor: the new handle takes over and this one becomes empty."""
        result = type(self)()
        result._swap(self)
        return result

    # Assignment. Both forms finish the new state before they drop the old target.

    def copy_assign(self, other: "SharedPtr[T]") -> "SharedPtr[T]":
        temporary = other.copy()
        temporary._swap(self)
        temporary.destroy()
        return self

    def move_assign(self, other: "SharedPtr[T]") -> "SharedPtr[T]":
        temporary = other.move()
        temporary._swap(self)
        temporary.destroy()
        return self

    def reset(self, raw: Optional[T] = None) -> None:
        """Drop the current target and take over raw."""
        self._reject_held(raw)
        temporary = type(self)(raw)
        temporary._swap(self)
        temporary.destroy()

    def destroy(self) -> None:
        """Destructor: leave the owners, and delete the target if this was the last owner."""
        ptr, control = self._ptr, self._control
        # Clear first, so the target's own delete can touch this handle safely.
        self._ptr, self._control = None, None
        if control is not None and control.drop_owner():
            assert ptr is not None  # the two members are set and cleared together
            control.dispose(ptr)

    # Access

    def get(self) -> Optional[T]:
        return self._ptr

    def use_count(self) -> int:
        return 0 if self._control is None else self._control.owners

    def deref(self) -> T:
        if self._ptr is None:
            raise ValueError("dereference of an empty SharedPtr")
        return self._ptr

    def __bool__(self) -> bool:
        return self._ptr is not None

    # Helpers

    def _reject_held(self, raw: Optional[T]) -> None:
        if raw is not None and raw is self._ptr:
            raise ValueError("reset with the pointer that is already held")

    def _swap(self, other: "SharedPtr[T]") -> None:
        self._ptr, other._ptr = other._ptr, self._ptr
        self._control, other._control = other._control, self._control


class _LockedControl(_Control):
    """A control block whose count changes are single steps, with an optional deleter.

    The lock stands for std::atomic. Python frees this object by itself, so the second (weak)
    count that the C++ block needs for its own lifetime does not appear here.
    """

    def __init__(self, deleter: Optional[Callable[[T], None]]) -> None:
        super().__init__()
        self._lock = threading.Lock()
        self._deleter = deleter

    def add_owner(self) -> None:
        with self._lock:
            self.owners += 1

    def drop_owner(self) -> bool:
        with self._lock:
            self.owners -= 1
            return self.owners == 0

    def try_add_owner(self) -> bool:
        """Add an owner only if one still exists. The check and the change are one step."""
        with self._lock:
            if self.owners == 0:
                return False
            self.owners += 1
            return True

    def dispose(self, target: Deletable) -> None:
        # The lock is not held here, because the deleter may use other handles.
        if self._deleter is None:
            target.delete()
        else:
            self._deleter(target)


class ExtSharedPtr(SharedPtr[T]):
    """Variants 1 and 2: a count that is safe across threads, and an optional custom deleter."""

    def __init__(self, raw: Optional[T] = None,
                 deleter: Optional[Callable[[T], None]] = None) -> None:
        self._ptr = raw
        self._control = None if raw is None else _LockedControl(deleter)

    def reset(self, raw: Optional[T] = None,
              deleter: Optional[Callable[[T], None]] = None) -> None:
        self._reject_held(raw)
        temporary = type(self)(raw, deleter)
        temporary._swap(self)
        temporary.destroy()


class WeakPtr(Generic[T]):
    """Variant 3: a handle that watches the target of an ExtSharedPtr and does not own it."""

    def __init__(self, owner: Optional[ExtSharedPtr[T]] = None) -> None:
        self._ptr: Optional[T] = None if owner is None else owner._ptr
        self._control = None if owner is None else owner._control

    def copy(self) -> "WeakPtr[T]":
        result: WeakPtr[T] = WeakPtr()
        result._ptr, result._control = self._ptr, self._control
        return result

    def lock(self) -> ExtSharedPtr[T]:
        """Return an owner, or an empty handle when the target is already gone."""
        result: ExtSharedPtr[T] = ExtSharedPtr()
        if self._control is not None and self._control.try_add_owner():
            result._ptr, result._control = self._ptr, self._control
        return result

    def use_count(self) -> int:
        return 0 if self._control is None else self._control.owners

    def expired(self) -> bool:
        return self.use_count() == 0

    def reset(self) -> None:
        self._ptr, self._control = None, None


if __name__ == "__main__":
    class Box:
        def __init__(self, value: int) -> None:
            self.value = value

        def delete(self) -> None:
            print(f"delete {self.value}")

    a = SharedPtr(Box(10))
    b = a.copy()
    print(a.use_count(), b.deref().value)  # 2 10
    b.reset()
    print(a.use_count())  # 1
    a.reset()  # delete 10
