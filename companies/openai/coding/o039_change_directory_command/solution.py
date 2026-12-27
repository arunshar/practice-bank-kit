"""o039: Implement a cd command."""

from typing import Dict, Iterable, List, Mapping, NamedTuple, Optional, Set, Union

# The largest number of links that one call may follow.
MAX_LINKS_FOLLOWED = 40


def _require_absolute(path: str, label: str) -> None:
    if not path.startswith("/"):
        raise ValueError(f"{label} must start with '/': {path!r}")


def _texts_to_walk(cwd: str, destination: str, home: Optional[str]) -> List[str]:
    """Check the directories, then list the texts to read, starting at the root."""
    _require_absolute(cwd, "cwd")
    if home is not None:
        _require_absolute(home, "home")
    if destination == "~" or destination.startswith("~/"):
        if home is None:
            raise ValueError("'~' needs a home directory")
        return [home, destination[1:]]
    if destination.startswith("/"):
        return [destination]  # cwd plays no part.
    return [cwd, destination]


def _check_links(links: Mapping[str, str]) -> None:
    for location, target in links.items():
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


def cd(
    cwd: str,
    destination: str,
    home: Optional[str] = None,
    links: Optional[Mapping[str, str]] = None,
) -> str:
    """Return the clean absolute path of the directory after `cd destination`.

    A destination "~", or one that starts with "~/", begins at home. links maps
    the clean absolute path of each symbolic link to its target. A relative
    target starts from the directory that holds the link, and the result
    contains no links.

    Raise ValueError if cwd or home is not absolute, if "~" is used without a
    home, if links has a bad location or an empty target, or if more than
    MAX_LINKS_FOLLOWED links must be followed.
    """
    texts = _texts_to_walk(cwd, destination, home)
    if not links:
        return _clean(texts)
    _check_links(links)

    # Components still to visit, with the next one at the end of the list.
    pending: List[str] = []
    for text in reversed(texts):
        pending.extend(reversed(text.split("/")))

    real: List[str] = []  # A directory path that contains no links.
    followed = 0
    while pending:
        component = pending.pop()
        if component == "" or component == ".":
            continue
        if component == "..":
            if real:
                real.pop()
            continue
        real.append(component)
        target = links.get("/" + "/".join(real))
        if target is None:
            continue
        followed += 1
        if followed > MAX_LINKS_FOLLOWED:
            raise ValueError("too many links, or a loop of links")
        real.pop()  # The link itself is replaced by its target.
        if target.startswith("/"):
            real.clear()
        pending.extend(reversed(target.split("/")))
    return "/" + "/".join(real)


def cd_text_first(
    cwd: str,
    destination: str,
    home: Optional[str] = None,
    links: Optional[Mapping[str, str]] = None,
) -> str:
    """Return the directory when the path is cleaned before links are replaced.

    After the cleaning, the longest link location that covers the start of the
    path is replaced by its target, and the new path is cleaned. This repeats
    until no link applies. Raise ValueError in the same cases as cd.
    """
    path = _clean(_texts_to_walk(cwd, destination, home))
    if not links:
        return path
    _check_links(links)
    followed = 0
    while True:
        end = len(path)  # path[:end] always stops at the end of a whole name.
        while end > 0 and path[:end] not in links:
            end = path.rfind("/", 0, end)
        if end <= 0:
            return path
        followed += 1
        if followed > MAX_LINKS_FOLLOWED:
            raise ValueError("too many links, or a loop of links")
        location, rest = path[:end], path[end:]
        target = links[location]
        if target.startswith("/"):
            path = _clean([target, rest])
        else:
            holder = location[: location.rfind("/")]
            path = _clean([holder, target, rest])


def run_cd_commands(
    cwd: str,
    home: str,
    arguments: Iterable[str],
    links: Optional[Mapping[str, str]] = None,
) -> str:
    """Return the directory after running cd with each argument in order.

    Each argument follows the rules of cd. In addition, "-" returns to the
    directory before the latest command. Raise ValueError in the same cases as
    cd, or if "-" comes before any other command.
    """
    current = cd(cwd, "", home, links)
    previous: Optional[str] = None
    for argument in arguments:
        if argument == "-":
            if previous is None:
                raise ValueError("there is no previous directory")
            target = previous
        else:
            target = cd(current, argument, home, links)
        previous, current = current, target
    return current


def cd_low_memory(cwd: str, destination: str, home: Optional[str] = None) -> str:
    """Return the same result as cd without links.

    Never store a name that is missing from the result. Raise ValueError if
    cwd or home is not absolute, or if "~" is used without a home.
    """
    kept: List[str] = []  # Names of the answer, last one first.
    to_skip = 0  # Number of ".." that still wait for a name to cancel.
    for text in reversed(_texts_to_walk(cwd, destination, home)):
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


class _LinkDone(NamedTuple):
    """A marker that sits right after the last component of a link's target."""

    location: str


def cd_any_chain(
    cwd: str,
    destination: str,
    home: Optional[str] = None,
    links: Optional[Mapping[str, str]] = None,
) -> str:
    """Return the same result as cd, with no limit on the number of links.

    Raise ValueError if the links that must be followed form a loop, and in
    the other error cases of cd.
    """
    texts = _texts_to_walk(cwd, destination, home)
    links = links or {}
    _check_links(links)

    pending: List[Union[str, _LinkDone]] = []
    for text in reversed(texts):
        pending.extend(reversed(text.split("/")))

    real: List[str] = []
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
        if location not in links:
            continue
        if location in finished:
            real = list(finished[location])
            continue
        if location in open_links:
            raise ValueError(f"loop of links through {location!r}")
        open_links.add(location)
        target = links[location]
        real.pop()
        if target.startswith("/"):
            real.clear()
        pending.append(_LinkDone(location))
        pending.extend(reversed(target.split("/")))
    return "/" + "/".join(real)
