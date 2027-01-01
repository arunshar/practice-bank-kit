"""o039: Implement a cd command."""

from typing import Callable, Dict, Iterable, List, Mapping, NamedTuple, Optional, Set, Union

# The largest number of links that cd_hop_limit and cd_text_first may follow.
MAX_LINKS_FOLLOWED = 40


def _require_absolute(path: str, label: str) -> None:
    if not path.startswith("/"):
        raise ValueError(f"{label} must start with '/': {path!r}")


def _texts_to_walk(current_dir: str, destination: str, home_dir: Optional[str]) -> List[str]:
    """Check the directories, then list the texts to read, starting at the root."""
    _require_absolute(current_dir, "current_dir")
    if home_dir is not None:
        _require_absolute(home_dir, "home_dir")
    if destination == "~" or destination.startswith("~/"):
        if home_dir is None:
            raise ValueError("'~' needs a home directory")
        return [home_dir, destination[1:]]
    if destination.startswith("~"):
        raise ValueError(f"only '~' and '~/...' are supported: {destination!r}")
    if destination.startswith("/"):
        return [destination]  # current_dir plays no part.
    return [current_dir, destination]


def _check_links(symlinks: Mapping[str, str]) -> None:
    for location, target in symlinks.items():
        if location == "/" or not location.startswith("/") or _clean([location]) != location:
            raise ValueError(f"bad link location: {location!r}")
        if not target:
            raise ValueError(f"empty target for link {location!r}")


def _clean(texts: Iterable[str]) -> str:
    """Walk through the texts in order, starting at the root, without links."""
    names: List[str] = []  # Directory names from the root to where we are.
    for text in texts:
        for component in text.split("/"):
            if component == "" or component == ".":
                continue  # Extra slashes and "." do not move us.
            if component == "..":
                if names:  # At the root there is nothing to remove.
                    names.pop()
            else:
                names.append(component)
    return "/" + "/".join(names)


class _LinkDone(NamedTuple):
    """A marker that sits right after the last component of a link's target."""

    location: str


def cd(
    current_dir: str,
    destination: str,
    home_dir: Optional[str] = None,
    symlinks: Optional[Mapping[str, str]] = None,
) -> str:
    """Return the clean absolute path of the directory after `cd destination`.

    A destination "~", or one that starts with "~/", begins at home_dir.
    symlinks maps the clean absolute path of each symbolic link to its target.
    A relative target starts from the directory that holds the link, and the
    result contains no links.

    Raise ValueError if current_dir or home_dir is not absolute, if "~" is used
    without a home_dir, if the destination starts with "~" and another name
    character, if symlinks has a bad location or an empty target, or if the
    links that must be followed form a loop.
    """
    texts = _texts_to_walk(current_dir, destination, home_dir)
    if not symlinks:
        return _clean(texts)
    _check_links(symlinks)

    # Components still to visit, with the next one at the end of the list.
    pending: List[Union[str, _LinkDone]] = []
    for text in reversed(texts):
        pending.extend(reversed(text.split("/")))

    real: List[str] = []  # A directory path that contains no links.
    open_links: Set[str] = set()  # Links whose target is only partly read.
    finished: Dict[str, List[str]] = {}  # Real directory of each link read so far.
    while pending:
        item = pending.pop()
        if isinstance(item, _LinkDone):
            open_links.remove(item.location)
            finished[item.location] = list(real)
            continue
        if item == "" or item == ".":
            continue
        if item == "..":
            if real:
                real.pop()
            continue
        real.append(item)
        location = "/" + "/".join(real)
        target = symlinks.get(location)
        if target is None:
            continue
        if location in finished:
            real = list(finished[location])
            continue
        if location in open_links:
            raise ValueError(f"loop of links through {location!r}")
        open_links.add(location)
        real.pop()  # The link itself is replaced by its target.
        if target.startswith("/"):
            real.clear()
        pending.append(_LinkDone(location))
        pending.extend(reversed(target.split("/")))
    return "/" + "/".join(real)


def _follow_while_allowed(
    texts: List[str],
    symlinks: Mapping[str, str],
    may_follow: Callable[[str], bool],
) -> str:
    """Resolve the texts. Ask may_follow before each link, and stop if it says no."""
    pending: List[str] = []
    for text in reversed(texts):
        pending.extend(reversed(text.split("/")))
    real: List[str] = []
    while pending:
        component = pending.pop()
        if component == "" or component == ".":
            continue
        if component == "..":
            if real:
                real.pop()
            continue
        real.append(component)
        location = "/" + "/".join(real)
        target = symlinks.get(location)
        if target is None:
            continue
        if not may_follow(location):
            raise ValueError(f"stopped at link {location!r}")
        real.pop()
        if target.startswith("/"):
            real.clear()
        pending.extend(reversed(target.split("/")))
    return "/" + "/".join(real)


def cd_each_link_once(
    current_dir: str,
    destination: str,
    home_dir: Optional[str] = None,
    symlinks: Optional[Mapping[str, str]] = None,
) -> str:
    """Return the same result as cd when no link is met twice.

    Raise ValueError if any link is met a second time, and in the other error
    cases of cd.
    """
    texts = _texts_to_walk(current_dir, destination, home_dir)
    symlinks = symlinks or {}
    _check_links(symlinks)
    seen: Set[str] = set()

    def first_visit(location: str) -> bool:
        if location in seen:
            return False
        seen.add(location)
        return True

    return _follow_while_allowed(texts, symlinks, first_visit)


def cd_hop_limit(
    current_dir: str,
    destination: str,
    home_dir: Optional[str] = None,
    symlinks: Optional[Mapping[str, str]] = None,
) -> str:
    """Return the same result as cd when at most MAX_LINKS_FOLLOWED links are followed.

    Raise ValueError if more links must be followed, and in the other error
    cases of cd.
    """
    texts = _texts_to_walk(current_dir, destination, home_dir)
    symlinks = symlinks or {}
    _check_links(symlinks)
    followed = 0

    def below_limit(_location: str) -> bool:
        nonlocal followed
        followed += 1
        return followed <= MAX_LINKS_FOLLOWED

    return _follow_while_allowed(texts, symlinks, below_limit)


def cd_text_first(
    current_dir: str,
    destination: str,
    home_dir: Optional[str] = None,
    symlinks: Optional[Mapping[str, str]] = None,
) -> str:
    """Return the directory when the path is cleaned before links are replaced.

    After the cleaning, the longest link location that covers the start of the
    path is replaced by its target, and the new path is cleaned. This repeats
    until no link applies. Raise ValueError in the same cases as cd_hop_limit,
    where each replacement counts as one link.
    """
    path = _clean(_texts_to_walk(current_dir, destination, home_dir))
    if not symlinks:
        return path
    _check_links(symlinks)
    followed = 0
    while True:
        end = len(path)  # path[:end] always stops at the end of a whole name.
        while end > 0 and path[:end] not in symlinks:
            end = path.rfind("/", 0, end)
        if end <= 0:
            return path
        followed += 1
        if followed > MAX_LINKS_FOLLOWED:
            raise ValueError("too many links, or a loop of links")
        location, rest = path[:end], path[end:]
        target = symlinks[location]
        if target.startswith("/"):
            path = _clean([target, rest])
        else:
            holder = location[: location.rfind("/")]
            path = _clean([holder, target, rest])


def run_cd_commands(
    current_dir: str,
    home_dir: str,
    arguments: Iterable[str],
    symlinks: Optional[Mapping[str, str]] = None,
) -> str:
    """Return the directory after running cd with each argument in order.

    Each argument follows the rules of cd. In addition, "-" returns to the
    directory before the latest command. Raise ValueError in the same cases as
    cd, or if "-" comes before any other command.
    """
    current = cd(current_dir, "", home_dir, symlinks)
    previous: Optional[str] = None
    for argument in arguments:
        if argument == "-":
            if previous is None:
                raise ValueError("there is no previous directory")
            target = previous
        else:
            target = cd(current, argument, home_dir, symlinks)
        previous, current = current, target
    return current


def cd_low_memory(current_dir: str, destination: str, home_dir: Optional[str] = None) -> str:
    """Return the same result as cd without symlinks.

    Never store a name that is missing from the result. Raise ValueError in
    the same cases as cd without symlinks.
    """
    kept: List[str] = []  # Names of the answer, last one first.
    to_skip = 0  # Number of ".." that still wait for a name to cancel.
    for text in reversed(_texts_to_walk(current_dir, destination, home_dir)):
        end = len(text)
        while end > 0:
            # The component is text[start:end]. rfind gives -1 at the front.
            start = text.rfind("/", 0, end) + 1
            length = end - start
            if length == 0 or (length == 1 and text[start] == "."):
                pass
            elif length == 2 and text.startswith("..", start):
                to_skip += 1
            elif to_skip:
                to_skip -= 1
            else:
                kept.append(text[start:end])
            end = start - 1  # Step over the slash before the component.
    # Any ".." left over would climb above the root, so it is dropped.
    kept.reverse()
    return "/" + "/".join(kept)
