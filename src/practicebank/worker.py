"""Run one test file against one target file, inside a child process.

The runner starts this file as a script, so it imports nothing from the package. The
target is loaded under the module name ``solution``, whatever its file name is. The
question folder never goes on ``sys.path``, so a target that fails to load can never be
replaced by the real solution.py without anyone noticing.
"""

from __future__ import annotations

import importlib.util
import io
import json
import sys
import unittest
from pathlib import Path


def load(name: str, path: Path) -> object:
    """Load `path` as the module `name`."""
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def run(target: Path, tests: Path) -> dict[str, object]:
    """Return the status, the counts and the unittest output for one run."""
    report: dict[str, object] = {"status": "ran", "ran": 0, "failed": 0, "output": ""}
    stage = "target_error"
    try:
        load("solution", target)
        stage = "tests_error"
        suite = unittest.defaultTestLoader.loadTestsFromModule(load("test_solution", tests))  # type: ignore[arg-type]
    except (Exception, SystemExit) as exc:
        report["status"] = stage
        report["output"] = f"{type(exc).__name__}: {exc}"
        return report
    stream = io.StringIO()
    result = unittest.TextTestRunner(stream=stream, verbosity=1).run(suite)
    # Each failed subTest is a separate entry, so count every test method once.
    entries = [test for test, _ in result.failures + result.errors] + result.unexpectedSuccesses
    bad = {getattr(test, "test_case", test).id() for test in entries}
    report["ran"] = result.testsRun - len(result.skipped)
    report["failed"] = len(bad)
    report["output"] = stream.getvalue()
    return report


def main(argv: list[str]) -> int:
    target, tests, report = (Path(arg) for arg in argv)
    report.write_text(json.dumps(run(target, tests)), encoding="utf-8")
    return 0


if __name__ == "__main__":
    del sys.path[0]  # the folder of this script, which would expose the package's own modules
    sys.exit(main(sys.argv[1:]))
