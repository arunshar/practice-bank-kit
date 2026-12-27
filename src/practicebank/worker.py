"""Run one test file against one target file, inside a child process.

The runner starts this file as a script, so it imports nothing from the package. The
target is loaded under the module name ``solution``, whatever its file name is. The
question folder never goes on ``sys.path``, so a target that fails to load can never be
replaced by the real solution.py without anyone noticing.
"""

from __future__ import annotations

import contextlib
import difflib
import importlib.util
import io
import json
import os
import shutil
import sys
import tempfile
import unittest
import unittest.case
from collections.abc import Iterator, Sequence
from pathlib import Path

# unittest diffs two values line by line when a comparison fails. Above this number of
# lines, the diff is left out.
DIFF_LINE_LIMIT = 500


def load(name: str, path: Path) -> object:
    """Load `path` as the module `name`."""
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


@contextlib.contextmanager
def importable_by_name(target: Path, tests: list[Path]) -> Iterator[None]:
    """Let a process that a test starts import ``solution`` and the test modules by name.

    A process pool sends a function to its workers by name, and a worker then imports the
    module of that function. The modules here were loaded from file paths, so a worker
    could not find them. A temporary folder on ``sys.path`` therefore holds a link named
    ``solution.py`` that points to the target, and one link per test file. The question
    folder itself still stays off ``sys.path``."""
    folder = tempfile.mkdtemp(prefix="practicebank-")
    try:
        for name, path in [("solution.py", target), *((test.name, test) for test in tests)]:
            link = os.path.join(folder, name)
            try:
                os.symlink(path.resolve(), link)
            except OSError:  # for example Windows without the right to make links
                shutil.copyfile(path, link)
        sys.path.append(folder)
        yield
    finally:
        with contextlib.suppress(ValueError):
            sys.path.remove(folder)
        shutil.rmtree(folder, ignore_errors=True)


class _BoundedDifflib:
    """Stand in for ``difflib`` inside ``unittest.case``.

    unittest builds a line-by-line diff for every failed comparison of two lists. Before
    Python 3.14, that diff can take minutes for two lists of a few thousand similar lines,
    so a wrong answer looked like an endless loop. A long diff is therefore left out.
    unittest still reports the first element that differs."""

    def __getattr__(self, name: str) -> object:
        return getattr(difflib, name)

    @staticmethod
    def ndiff(a: Sequence[str], b: Sequence[str], *args: object, **kwargs: object) -> Iterator[str]:
        if len(a) + len(b) > DIFF_LINE_LIMIT:
            return iter([f"(no line-by-line diff, because the values have {len(a)} and {len(b)} lines)"])
        return difflib.ndiff(a, b, *args, **kwargs)  # type: ignore[arg-type]


@contextlib.contextmanager
def bounded_diffs() -> Iterator[None]:
    """Make unittest skip the diffs that are too long to compute quickly."""
    original = unittest.case.difflib  # type: ignore[attr-defined]
    unittest.case.difflib = _BoundedDifflib()  # type: ignore[attr-defined]
    try:
        yield
    finally:
        unittest.case.difflib = original  # type: ignore[attr-defined]


def run(target: Path, tests: list[Path]) -> dict[str, object]:
    """Return the status, the counts and the unittest output for one run.

    Every test file is loaded under its own file name, so a second file such as
    ``test_extra.py`` adds its tests to the same run."""
    report: dict[str, object] = {"status": "ran", "ran": 0, "failed": 0, "output": ""}
    stage = "target_error"
    suite = unittest.TestSuite()
    try:
        load("solution", target)
        stage = "tests_error"
        for path in tests:
            suite.addTests(unittest.defaultTestLoader.loadTestsFromModule(load(path.stem, path)))  # type: ignore[arg-type]
    except (Exception, SystemExit) as exc:
        report["status"] = stage
        report["output"] = f"{type(exc).__name__}: {exc}"
        return report
    stream = io.StringIO()
    with importable_by_name(target, tests), bounded_diffs():
        result = unittest.TextTestRunner(stream=stream, verbosity=1).run(suite)
    # Each failed subTest is a separate entry, so count every test method once.
    entries = [test for test, _ in result.failures + result.errors] + result.unexpectedSuccesses
    bad = {_whole_test(test).id() for test in entries}
    report["ran"] = result.testsRun - len(result.skipped)
    report["failed"] = len(bad)
    report["output"] = stream.getvalue()
    return report


def _whole_test(test: object) -> unittest.TestCase:
    """Return the test method that a subTest entry belongs to, or the entry itself.

    A test class may have an attribute of its own that is named ``test_case``, so the
    attribute counts only when it holds a test."""
    inner = getattr(test, "test_case", None)
    return inner if isinstance(inner, unittest.TestCase) else test  # type: ignore[return-value]


def main(argv: list[str]) -> int:
    target, report, *tests = (Path(arg) for arg in argv)
    report.write_text(json.dumps(run(target, tests)), encoding="utf-8")
    return 0


if __name__ == "__main__":
    del sys.path[0]  # the folder of this script, which would expose the package's own modules
    sys.exit(main(sys.argv[1:]))
