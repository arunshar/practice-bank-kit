"""x014: Query engine over JSON configuration metadata.

A config is a JSON object that json.loads has already turned into dicts, lists
and scalars. question.md defines the query language that this module supports.
"""

import math
from copy import deepcopy
from typing import Any, Callable, Dict, Iterable, Iterator, List, Optional, Set, Tuple

MAX_DEPTH = 100  # The deepest nesting accepted in a config, the defaults or a query.

Path = Tuple[str, ...]
ScalarKey = Tuple[str, Any]  # (type tag, value), so True and 1 stay different.

_COMPARE: Dict[str, Callable[[Any, Any], bool]] = {
    "$gt": lambda stored, bound: stored > bound,
    "$gte": lambda stored, bound: stored >= bound,
    "$lt": lambda stored, bound: stored < bound,
    "$lte": lambda stored, bound: stored <= bound,
}


# ---------------------------------------------------------------- scalars


def _is_scalar(value: Any) -> bool:
    return value is None or isinstance(value, (str, bool, int, float))


def _scalar_key(value: Any) -> ScalarKey:
    """Tag the value with its JSON type. Python says True == 1, but JSON does not."""
    if value is None:
        return ("null", None)
    if isinstance(value, bool):  # This test must come before the number test.
        return ("bool", value)
    if isinstance(value, (int, float)):
        return ("number", value)  # 1 and 1.0 hash alike, so they match.
    return ("string", value)


def _in_range(stored: ScalarKey, operator: str, bound: Any) -> bool:
    """Compare only values of the same JSON type."""
    tag, value = _scalar_key(bound)
    return stored[0] == tag and _COMPARE[operator](stored[1], value)


# -------------------------------------------------------------- validation


def _check_scalar(value: Any) -> None:
    if not _is_scalar(value):
        raise ValueError("expected a JSON scalar")
    if isinstance(value, float) and not math.isfinite(value):
        raise ValueError("NaN and infinity are not JSON numbers")


def _check_config(value: Any, depth: int = 1) -> None:
    """Raise ValueError unless value is JSON data with legal keys and depth."""
    if isinstance(value, (dict, list)):
        if depth > MAX_DEPTH:
            raise ValueError("a config is nested too deeply")
        if isinstance(value, dict):
            for key in value:
                if not isinstance(key, str) or key.startswith("$"):
                    raise ValueError("a config key must be a string without a leading $")
            children: Iterable[Any] = value.values()
        else:
            children = value
        for child in children:
            _check_config(child, depth + 1)
    else:
        _check_scalar(value)


def _check_root(value: Any, what: str) -> None:
    if not isinstance(value, dict):
        raise ValueError(f"{what} must be a JSON object")
    _check_config(value)


def _check_query(condition: Any, on_field: bool, depth: int = 1) -> None:
    """Raise ValueError unless condition follows the query language.

    on_field is False only while no field name has been read yet.
    """
    if depth > MAX_DEPTH:
        raise ValueError("the query is nested too deeply")
    if not isinstance(condition, dict):
        if not on_field:
            raise ValueError("a query must be a JSON object")
        if isinstance(condition, list):
            raise ValueError("use $in or $all to compare a field with a list")
        _check_scalar(condition)
        return
    if on_field and not condition:
        raise ValueError("an empty condition on a field is ambiguous, use $exists")

    for key, argument in condition.items():
        if not isinstance(key, str):
            raise ValueError("a query key must be a string")
        if not key.startswith("$"):
            _check_query(argument, True, depth + 1)
        elif key in ("$and", "$or"):
            if not isinstance(argument, list) or not argument:
                raise ValueError(f"{key} needs a non-empty list")
            for part in argument:
                _check_query(part, on_field, depth + 1)
        elif key == "$not":
            _check_query(argument, on_field, depth + 1)
        elif not on_field:
            raise ValueError(f"{key} is unknown or needs a field")
        elif key == "$elem":
            _check_query(argument, True, depth + 1)
        elif key in ("$in", "$all"):
            if not isinstance(argument, list) or not argument:
                raise ValueError(f"{key} needs a non-empty list")
            for value in argument:
                _check_scalar(value)
        elif key == "$exists":
            if not isinstance(argument, bool):
                raise ValueError("$exists needs true or false")
        elif key in _COMPARE:
            _check_scalar(argument)
            if argument is None or isinstance(argument, bool):
                raise ValueError(f"{key} needs a number or a string")
        else:
            raise ValueError(f"unknown operator {key}")


# ------------------------------------------------- reading one config directly


def _merge(defaults: Dict[str, Any], config: Dict[str, Any]) -> Dict[str, Any]:
    """Fill the fields that config leaves out. Only two objects merge."""
    merged = dict(defaults)
    for key, value in config.items():
        base = defaults.get(key)
        both_objects = isinstance(base, dict) and isinstance(value, dict)
        merged[key] = _merge(base, value) if both_objects else value
    return merged


def _flat_items(nodes: Iterable[Any]) -> Iterator[Any]:
    """Yield every object and scalar, and look inside arrays on the way."""
    for node in nodes:
        if isinstance(node, list):
            yield from _flat_items(node)
        else:
            yield node


def _matches(nodes: List[Any], condition: Any) -> bool:
    """Test one config. nodes holds all the values that sit at the current path."""
    if not isinstance(condition, dict):
        condition = {"$in": [condition]}

    for key, argument in condition.items():
        if not key.startswith("$"):
            children = [item[key] for item in _flat_items(nodes)
                        if isinstance(item, dict) and key in item]
            passed = _matches(children, argument)
        elif key == "$and":
            passed = all(_matches(nodes, part) for part in argument)
        elif key == "$or":
            passed = any(_matches(nodes, part) for part in argument)
        elif key == "$not":
            passed = not _matches(nodes, argument)
        elif key == "$exists":
            passed = bool(nodes) == argument
        elif key == "$elem":
            passed = any(_matches([item], argument)
                         for node in nodes if isinstance(node, list) for item in node)
        else:
            stored = {_scalar_key(item) for item in _flat_items(nodes) if _is_scalar(item)}
            if key == "$in":
                passed = any(_scalar_key(value) in stored for value in argument)
            elif key == "$all":
                passed = all(_scalar_key(value) in stored for value in argument)
            else:
                passed = any(_in_range(value, key, argument) for value in stored)
        if not passed:
            return False
    return True


def execute_by_scan(metadata_map: Dict[str, Dict[str, Any]], query: Dict[str, Any],
                    defaults: Optional[Dict[str, Any]] = None) -> List[str]:
    """Return the sorted names that satisfy query, with no work done ahead of time."""
    template = {} if defaults is None else defaults
    _check_root(template, "defaults")
    _check_query(query, on_field=False)
    for name, config in metadata_map.items():
        _check_name(name)
        _check_root(config, "a config")
    return sorted(name for name, config in metadata_map.items()
                  if _matches([_merge(template, config)], query))


# ---------------------------------------------------------- the inverted index


def _check_name(name: Any) -> None:
    if not isinstance(name, str):
        raise ValueError("a name must be a string")


def _flatten(value: Any, path: Path = ()) -> Iterator[Tuple[Path, Optional[ScalarKey]]]:
    """Yield (path, None) for every node and (path, key) for every scalar.

    An array adds nothing to the path, so all of its items share the array's path.
    """
    yield path, None
    if isinstance(value, dict):
        for key, child in value.items():
            yield from _flatten(child, path + (key,))
    elif isinstance(value, list):
        for child in value:
            yield from _flatten(child, path)
    else:
        yield path, _scalar_key(value)


def _overrides(template: Dict[str, Any], config: Dict[str, Any],
               path: Path = ()) -> Iterator[Path]:
    """Yield each path where config replaces a default instead of merging with it."""
    for key, value in config.items():
        if key in template:
            here = path + (key,)
            if isinstance(template[key], dict) and isinstance(value, dict):
                yield from _overrides(template[key], value, here)
            else:
                yield here


class ConfigIndex:
    """A collection of named configs that answers queries.

    defaults is a config-shaped object. It supplies the fields that a config
    leaves out. All data passed in is copied, so later changes to it have no effect.
    """

    def __init__(self, defaults: Optional[Dict[str, Any]] = None) -> None:
        template = {} if defaults is None else defaults
        _check_root(template, "defaults")
        self._defaults: Dict[str, Any] = deepcopy(template)
        self._configs: Dict[str, Dict[str, Any]] = {}
        # path -> scalar -> names whose own config holds that scalar at that path
        self._postings: Dict[Path, Dict[ScalarKey, Set[str]]] = {}
        # path -> names whose own config has anything at that path
        self._present: Dict[Path, Set[str]] = {}
        # path -> names whose own config replaces the default at that path
        self._replaced: Dict[Path, Set[str]] = {}
        # The defaults are stored once here, and never copied per name.
        self._default_scalars: Dict[Path, Set[ScalarKey]] = {}
        for path, scalar in _flatten(self._defaults):
            scalars = self._default_scalars.setdefault(path, set())
            if scalar is not None:
                scalars.add(scalar)

    def put(self, name: str, config: Dict[str, Any]) -> None:
        """Add a config, or replace the whole config that name already has.

        Raise ValueError for a bad name or config, and change nothing in that case.
        """
        _check_name(name)
        _check_root(config, "a config")
        if name in self._configs:
            self.remove(name)
        config = deepcopy(config)
        self._configs[name] = config
        for path, scalar in _flatten(config):
            if scalar is None:
                self._present.setdefault(path, set()).add(name)
            else:
                by_value = self._postings.setdefault(path, {})
                by_value.setdefault(scalar, set()).add(name)
        for path in _overrides(self._defaults, config):
            self._replaced.setdefault(path, set()).add(name)

    def remove(self, name: str) -> None:
        """Delete the config of name. Raise KeyError when name is unknown."""
        config = self._configs.pop(name)
        for path, scalar in set(_flatten(config)):
            if scalar is None:
                self._discard(self._present, path, name)
            else:
                self._discard(self._postings[path], scalar, name)
                if not self._postings[path]:
                    del self._postings[path]
        for path in _overrides(self._defaults, config):
            self._discard(self._replaced, path, name)

    def execute(self, query: Dict[str, Any]) -> List[str]:
        """Return the sorted names whose configs satisfy query.

        Raise ValueError when query does not follow the query language.
        """
        _check_query(query, on_field=False)
        names, exact = self._evaluate(query, (), in_element=False)
        if not exact:
            names = {name for name in names
                     if _matches([_merge(self._defaults, self._configs[name])], query)}
        return sorted(names)

    def execute_with_configs(self, query: Dict[str, Any]) -> Dict[str, Dict[str, Any]]:
        """Return the matching names, in sorted order, each with a copy of its config.

        The configs are the ones that were put in, without the defaults added.
        """
        return {name: deepcopy(self._configs[name]) for name in self.execute(query)}

    # ----- helpers. A returned set may be a stored one, so nobody may mutate it.

    @staticmethod
    def _discard(table: Dict[Any, Set[str]], key: Any, name: str) -> None:
        """Drop name from table[key], and drop the key when no name is left."""
        table[key].discard(name)
        if not table[key]:
            del table[key]

    def _everyone(self) -> Set[str]:
        return set(self._configs)

    def _default_holders(self, path: Path) -> Set[str]:
        """Names that still use the default at path: all names minus the replacers."""
        blocked: Set[str] = set()
        for length in range(1, len(path) + 1):
            blocked |= self._replaced.get(path[:length], set())
        return self._everyone() - blocked

    def _names_present(self, path: Path) -> Set[str]:
        names = self._present.get(path, set())
        if path in self._default_scalars:
            names = names | self._default_holders(path)
        return names

    def _names_with(self, path: Path, scalars: Iterable[ScalarKey]) -> Set[str]:
        """Names that hold at least one of the scalars at path."""
        wanted = set(scalars)
        by_value = self._postings.get(path, {})
        found = [by_value[scalar] for scalar in wanted if scalar in by_value]
        if wanted & self._default_scalars.get(path, set()):
            found.append(self._default_holders(path))
        return found[0] if len(found) == 1 else set().union(*found)

    def _evaluate(self, condition: Any, path: Path, in_element: bool) -> Tuple[Set[str], bool]:
        """Return (names, exact) for a condition that applies at path.

        names contains every match. When exact is False it may hold extra names,
        and execute then checks each one against its config.
        """
        if not isinstance(condition, dict):
            return self._names_with(path, [_scalar_key(condition)]), True

        results: List[Tuple[Set[str], bool]] = []
        for key, argument in condition.items():
            if not key.startswith("$"):
                results.append(self._evaluate(argument, path + (key,), in_element))
            elif key == "$and":
                results += [self._evaluate(part, path, in_element) for part in argument]
            elif key == "$or":
                parts = [self._evaluate(part, path, in_element) for part in argument]
                results.append((set().union(*(names for names, _ in parts)),
                                all(exact for _, exact in parts)))
            elif key == "$not":
                names, exact = self._evaluate(argument, path, in_element)
                if exact and not in_element:
                    results.append((self._everyone() - names, True))
                else:  # The complement of a set with extra names would lose matches.
                    results.append((self._everyone(), False))
            elif key == "$exists":
                if argument:
                    results.append((self._names_present(path), True))
                elif in_element:
                    results.append((self._everyone(), False))
                else:
                    results.append((self._everyone() - self._names_present(path), True))
            elif key == "$elem":
                names, _ = self._evaluate(argument, path, in_element=True)
                results.append((names & self._names_present(path), False))
            elif key == "$in":
                results.append((self._names_with(path, map(_scalar_key, argument)), True))
            elif key == "$all":
                results += [(self._names_with(path, [_scalar_key(value)]), True)
                            for value in argument]
            else:
                stored = set(self._postings.get(path, {}))
                stored |= self._default_scalars.get(path, set())
                hits = [value for value in stored if _in_range(value, key, argument)]
                results.append((self._names_with(path, hits), True))

        if not results:  # Only the empty query gets here, and it matches everything.
            return self._everyone(), True
        smallest_first = sorted((names for names, _ in results), key=len)
        names = smallest_first[0]
        for other in smallest_first[1:]:
            names = names & other
        return names, all(exact for _, exact in results)


def build_index(metadata_map: Dict[str, Dict[str, Any]],
                defaults: Optional[Dict[str, Any]] = None) -> ConfigIndex:
    """Return a ConfigIndex that holds every config in metadata_map."""
    index = ConfigIndex(defaults)
    for name, config in metadata_map.items():
        index.put(name, config)
    return index
