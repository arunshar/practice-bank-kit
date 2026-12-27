"""m050: Resolve the path after a cd command."""

from typing import Iterable, List, Mapping

# The largest number of links that one call may follow.
MAX_LINKS_FOLLOWED = 40


def _require_absolute(path: str, label: str) -> None:
    if not path.startswith("/"):
        raise ValueError(f"{label} must start with '/': {path!r}")


def _apply(directories: List[str], text: str) -> None:
    """Walk through the components of text and update directories in place."""
    for component in text.split("/"):
        if component == "" or component == ".":
            continue  # Repeated slashes and "." do not move us.
        if component == "..":
            if directories:  # At the root there is nothing to remove.
                directories.pop()
        else:
            directories.append(component)


def resolve_cd(cwd: str, path: str) -> str:
    """Return the clean absolute path of the directory after `cd path`.

    cwd is the current directory. Raise ValueError if cwd is not absolute.
    """
    _require_absolute(cwd, "cwd")
    directories: List[str] = []
    if not path.startswith("/"):
        _apply(directories, cwd)
    _apply(directories, path)
    return "/" + "/".join(directories)


def solve_two_lines(text: str) -> str:
    """Return the answer for input text with cwd on line 1 and path on line 2.

    A missing second line counts as an empty path.
    """
    lines = [line.rstrip("\r") for line in text.split("\n")]
    path = lines[1] if len(lines) > 1 else ""
    return resolve_cd(lines[0], path)


def simplify_path(path: str) -> str:
    """Return the clean form of one absolute path.

    Raise ValueError if path is not absolute.
    """
    _require_absolute(path, "path")
    return resolve_cd("/", path)


def run_cd_commands(cwd: str, home: str, arguments: Iterable[str]) -> str:
    """Return the directory after running cd with each argument in order.

    "~" and a leading "~/" start from home. "-" returns to the directory
    before the latest command. Raise ValueError if cwd or home is not absolute,
    or if "-" comes before any other command.
    """
    current = simplify_path(cwd)
    home = simplify_path(home)
    previous = None
    for argument in arguments:
        if argument == "-":
            if previous is None:
                raise ValueError("there is no previous directory")
            target = previous
        elif argument == "~" or argument.startswith("~/"):
            # "~/x" becomes "./x", so the rest is read from home.
            target = resolve_cd(home, "." + argument[1:])
        else:
            target = resolve_cd(current, argument)
        previous, current = current, target
    return current


def resolve_cd_low_memory(cwd: str, path: str) -> str:
    """Return the same result as resolve_cd.

    Never store a name that is missing from the result. Raise ValueError if
    cwd is not absolute.
    """
    _require_absolute(cwd, "cwd")
    texts = (path,) if path.startswith("/") else (path, cwd)
    kept: List[str] = []  # Names of the answer, last one first.
    to_skip = 0  # Number of ".." that still wait for a name to cancel.
    for text in texts:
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


def resolve_cd_with_links(cwd: str, path: str, links: Mapping[str, str]) -> str:
    """Return the real directory after `cd path` when some directories are links.

    links maps the clean absolute path of each link to its target. A relative
    target starts from the directory that holds the link. Raise ValueError if
    cwd is not absolute, if links has a bad key or an empty target, or if more
    than MAX_LINKS_FOLLOWED links must be followed.
    """
    _require_absolute(cwd, "cwd")
    for location, target in links.items():
        if location == "/" or simplify_path(location) != location:
            raise ValueError(f"bad link location: {location!r}")
        if not target:
            raise ValueError(f"empty target for link {location!r}")

    # Components still to visit, with the next one at the end of the list.
    pending = path.split("/")[::-1]
    if not path.startswith("/"):
        pending += cwd.split("/")[::-1]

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
        pending.extend(target.split("/")[::-1])
    return "/" + "/".join(real)
