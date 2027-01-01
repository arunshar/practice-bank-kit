import random
import sys
import time
import unittest
import warnings

from solution import (
    RenamePlan,
    apply_renames,
    differs_only_by,
    old_name_for,
    plan_renames,
    to_camel_case,
)

USERS = '''import json
from ext_lib import read_all as load_rows

max_size = 3

def find_user(user_id, retry_count=2):
    """Find one user."""
    row_list = load_rows(user_id)  # row_list is raw
    return [f"{row_list!r}" for row_item in row_list if row_item.user_name]

def send_mail(mail_body):
    return json.dumps(mail_body, sort_keys=True)
'''

USERS_AFTER = '''import json
from ext_lib import read_all as loadRows

maxSize = 3

def findUser(userId, retryCount=2):
    """Find one user."""
    rowList = loadRows(userId)  # row_list is raw
    return [f"{rowList!r}" for rowItem in rowList if rowItem.user_name]

def send_mail(mail_body):
    return json.dumps(mail_body, sort_keys=True)
'''


def slow_camel(name):
    """Decide each character by looking at the one before it."""
    out = ""
    for i, char in enumerate(name):
        if char != "_":
            out += char.upper() if i > 0 and name[i - 1] == "_" else char
    return out


def kept_reason(files, name, public=()):
    plan = plan_renames(files, public)
    return plan.kept.get(name, "renamed" if name in plan.renames else "not listed")


class CamelCaseTests(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(to_camel_case("foo_bar"), "fooBar")

    def test_edge_cases(self):
        for name, expected in {
            "foo": "foo",
            "x": "x",
            "a_b_c": "aBC",
            "read_next_line": "readNextLine",
            "max_v2": "maxV2",
            "top_10_items": "top10Items",
            "item_2nd_try": "item2ndTry",
            "v_2": "v2",
        }.items():
            with self.subTest(name=name):
                self.assertEqual(to_camel_case(name), expected)

    def test_invalid_names(self):
        for bad in ("", "_", "_foo", "foo_", "foo__bar", "__init__", "MAX_SIZE", "fooBar",
                    "foo_Bar", "2_foo", "foo bar", "foo-bar", "foo\n", "caf\u00e9_x",
                    "x_\u0662", None, 3):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                to_camel_case(bad)

    def test_random(self):
        rng = random.Random(125)
        for _ in range(2000):
            words = ["".join(rng.choices("abz09", k=rng.randint(1, 4)))
                     for _ in range(rng.randint(1, 5))]
            name = "q" + "_".join(words)
            self.assertEqual(to_camel_case(name), slow_camel(name))


class PlanTests(unittest.TestCase):
    def test_example(self):
        files = {"app/users.py": USERS}
        plan = plan_renames(files, public={"send_mail"})
        self.assertIsInstance(plan, RenamePlan)
        self.assertEqual(plan.renames, {
            "find_user": "findUser",
            "load_rows": "loadRows",
            "max_size": "maxSize",
            "retry_count": "retryCount",
            "row_item": "rowItem",
            "row_list": "rowList",
            "user_id": "userId",
        })
        self.assertEqual(plan.kept, {
            "ext_lib": "outside",
            "mail_body": "public",
            "read_all": "outside",
            "send_mail": "public",
            "sort_keys": "owner",
            "user_name": "owner",
        })
        after = apply_renames(files, plan.renames)
        self.assertEqual(after, {"app/users.py": USERS_AFTER})
        self.assertTrue(differs_only_by(files, after, plan.renames))

    def test_nothing_to_do(self):
        self.assertEqual(plan_renames({}), RenamePlan({}, {}))
        self.assertEqual(plan_renames({"a.py": "x = MAX_SIZE = _my_x = 1\n"}),
                         RenamePlan({}, {}))

    def test_public_parameters(self):
        source = "def go_up(pos_only, /, by_name, *more_args, key_only, **key_args): pass\n"
        plan = plan_renames({"a.py": source}, public={"go_up"})
        self.assertEqual(plan.kept, dict.fromkeys(["by_name", "go_up", "key_only"], "public"))
        self.assertEqual(sorted(plan.renames), ["key_args", "more_args", "pos_only"])

    def test_public_class(self):
        source = ("class Shop:\n    def __init__(self, shop_id):\n        new_id = shop_id\n"
                  "class Other:\n    def __init__(self, other_id): pass\n")
        plan = plan_renames({"a.py": source}, public={"Shop"})
        self.assertEqual(plan.kept, {"shop_id": "public"})
        self.assertEqual(sorted(plan.renames), ["new_id", "other_id"])

    def test_names_from_outside(self):
        for source in (
            "import my_lib\nmy_lib.go()\n",
            "import my_lib.core\n",
            "from my_lib import go\n",
            "from big_lib import my_lib\n",
            "from big_lib import *\nmy_lib()\n",
            "from big_lib import *\ndef f():\n    my_lib = 1\n    return my_lib\n",
            "print(my_lib)\n",
        ):
            with self.subTest(source=source):
                other = {"b.py": "my_lib = 1\n"}
                self.assertEqual(kept_reason({"a.py": source, **other}, "my_lib"), "outside")

    def test_alias_for_an_outside_name(self):
        self.assertEqual(kept_reason({"a.py": "import numpy as my_np\n"}, "my_np"), "renamed")

    def test_imports_between_our_files(self):
        files = {
            "app/__init__.py": "from .core.tools import run_job\n",
            "app/core/__init__.py": "",
            "app/core/tools.py": "def run_job(): return 1\n",
            "app/core/use.py": "from ..core.tools import run_job\nfrom .tools import run_job\n"
                               "from app import run_job\nfrom app.core import tools\n",
        }
        plan = plan_renames(files)
        self.assertEqual(plan, RenamePlan({"run_job": "runJob"}, {}))
        after = apply_renames(files, plan.renames)
        self.assertEqual(after["app/core/use.py"].count("runJob"), 3)

    def test_our_module_passes_on_an_outside_name(self):
        files = {"a.py": "from big_lib import *\n", "b.py": "from a import run_job\n"}
        self.assertEqual(kept_reason(files, "run_job"), "outside")

    def test_module_names(self):
        files = {"my_app/db_tools.py": "", "main.py": "from my_app import db_tools\n"}
        self.assertEqual(plan_renames(files).kept, {"db_tools": "module", "my_app": "module"})

    def test_names_that_another_object_owns(self):
        for source in (
            "x.my_name\n",
            "f(my_name=1)\n",
            "class A:\n    my_name = 1\n",
            "class A:\n    my_name: int\n",
            "class A:\n    def my_name(self): pass\n",
            "class A:\n    if x:\n        for my_name in y: pass\n",
            "class A:\n    from z import q as my_name\n",
            "match x:\n    case A(my_name=1): pass\n",
        ):
            with self.subTest(source=source):
                files = {"a.py": source, "b.py": "my_name = 1\n"}
                self.assertEqual(kept_reason(files, "my_name"), "owner")

    def test_names_inside_text(self):
        for files in (
            {"a.py": "my_key = 1\ngetattr(x, 'my_key')\n"},
            {"a.py": "my_key = 1\nq = 'SELECT my_key FROM t'\n"},
            {"a.py": "my_key = 1\nq = b'my_key'\n"},
            {"a.py": "my_key = 1\nq = f'{my_key=}'\n"},
            {"a.py": "__all__ = ['my_key']\nmy_key = 1\n"},
            {"a.py": "my_key = 1\n", "conf/app.json": '{"my_key": 3}'},
        ):
            with self.subTest(files=files):
                self.assertEqual(kept_reason(files, "my_key"), "text")

    def test_part_of_a_longer_word_is_not_the_name(self):
        files = {"a.py": "my_key = 1\nq = 'my_key_2 old_my_key'\n"}
        self.assertEqual(kept_reason(files, "my_key"), "renamed")

    def test_clashes(self):
        plan = plan_renames({"a.py": "item_1 = 1\nitem1 = 2\nother_x = 3\n"})
        self.assertEqual(plan, RenamePlan({"other_x": "otherX"}, {"item_1": "clash"}))
        plan = plan_renames({"a.py": "a_1_b = 1\na1_b = 2\n"})
        self.assertEqual(plan, RenamePlan({}, {"a1_b": "clash", "a_1_b": "clash"}))
        files = {"a.py": "my_key = 1\n", "b.py": "def f(myKey): pass\n"}
        self.assertEqual(kept_reason(files, "my_key"), "clash")

    def test_new_name_is_the_name_of_a_module(self):
        # After the rename, app.myKey would be both a number and a module.
        for other in ("app/myKey.py", "app/myKey/__init__.py", "app/myKey/core.py"):
            with self.subTest(other=other):
                files = {"app/__init__.py": "my_key = 1\n", other: ""}
                self.assertEqual(plan_renames(files), RenamePlan({}, {"my_key": "clash"}))

    @unittest.skipIf(sys.version_info < (3, 14), "t-strings need Python 3.14")
    def test_template_string_keeps_the_text_of_its_names(self):
        files = {"a.py": "my_key = other_x = 1\nq = t'{my_key + 1}'\n"}
        plan = plan_renames(files)
        self.assertEqual(plan, RenamePlan({"other_x": "otherX"}, {"my_key": "text"}))
        self.assertTrue(differs_only_by(files, apply_renames(files, plan.renames), plan.renames))

    def test_names_that_a_framework_looks_up_must_be_listed(self):
        files = {"conftest.py": "def pytest_configure(config): pass\n",
                 "test_a.py": "def test_sum(tmp_path):\n    assert tmp_path\n"}
        self.assertEqual(sorted(plan_renames(files).renames),
                         ["pytest_configure", "test_sum", "tmp_path"])
        plan = plan_renames(files, public={"pytest_configure", "tmp_path"})
        self.assertEqual(plan.renames, {"test_sum": "testSum"})
        self.assertEqual(plan.kept, {"pytest_configure": "public", "tmp_path": "public"})

    def test_inherited_method_needs_its_own_class_in_the_list(self):
        files = {"a.py": "class Base:\n    def run(self, job_id): pass\n"
                         "class Shop(Base): pass\n"}
        self.assertEqual(kept_reason(files, "job_id", public={"Shop"}), "renamed")
        self.assertEqual(kept_reason(files, "job_id", public={"Shop", "Base"}), "public")

    def test_first_reason_wins(self):
        files = {"my_key.py": "x.my_key = 'my_key'\nprint(my_key)\n"}
        self.assertEqual(kept_reason(files, "my_key", public={"my_key"}), "public")
        self.assertEqual(kept_reason(files, "my_key"), "module")
        files = {"a.py": "x.my_key = 'my_key'\nprint(my_key)\n"}
        self.assertEqual(kept_reason(files, "my_key"), "outside")
        files = {"a.py": "x.my_key = 'my_key'\nmyKey = 1\n"}
        self.assertEqual(kept_reason(files, "my_key"), "owner")

    def test_file_that_does_not_parse(self):
        with self.assertRaises(SyntaxError):
            plan_renames({"a.py": "def (:\n"})


class ApplyTests(unittest.TestCase):
    def test_only_whole_identifiers_change(self):
        renames = {"my_x": "myX"}
        for before, after in {
            "my_x=my_x+ my_x  # my_x\n": "myX=myX+ myX  # my_x\n",
            "my_xy = _my_x = 'my_x'": "my_xy = _my_x = 'my_x'",
            "s = '\u00e9\U0001f600'; my_x = 1; t = '\u00e9', my_x\n":
                "s = '\u00e9\U0001f600'; myX = 1; t = '\u00e9', myX\n",
            "q = f'my_x {my_x:>{my_x}} {{my_x}}'\n": "q = f'my_x {myX:>{myX}} {{my_x}}'\n",
            "if 1:\r\n\tmy_x = (\r\n\r\n  my_x)\r\n": "if 1:\r\n\tmyX = (\r\n\r\n  myX)\r\n",
            '"""my_x\nmy_x"""; my_x\n': '"""my_x\nmy_x"""; myX\n',
            "": "",
        }.items():
            with self.subTest(before=before):
                self.assertEqual(apply_renames({"a.py": before}, renames), {"a.py": after})

    def test_other_files_are_copied(self):
        files = {"a.json": '{"my_x": 1}', "b.py": "my_x = 1\n"}
        after = apply_renames(files, {"my_x": "myX"})
        self.assertEqual(after, {"a.json": '{"my_x": 1}', "b.py": "myX = 1\n"})
        self.assertEqual(files["b.py"], "my_x = 1\n")

    def test_one_long_line(self):
        source = "x = [" + "my_x, " * 60_000 + "]\n"
        began = time.perf_counter()
        after = apply_renames({"a.py": source}, {"my_x": "myX"})["a.py"]
        self.assertLess(time.perf_counter() - began, 3)
        self.assertEqual(after, source.replace("my_x", "myX"))


class CheckTests(unittest.TestCase):
    BEFORE = {"t.py": "def test_sum():\n    my_x = 2\n    assert my_x == 2\n", "a.json": "{}"}

    def changed(self, old, new):
        source = self.BEFORE["t.py"].replace("my_x", "myX").replace(old, new)
        return {**self.BEFORE, "t.py": source}

    def test_accepts_the_rename(self):
        renames = {"my_x": "myX"}
        self.assertTrue(differs_only_by(self.BEFORE, self.changed("", ""), renames))
        self.assertTrue(differs_only_by(self.BEFORE, self.changed("2\n", "2  # two\n"), renames))
        self.assertTrue(differs_only_by(self.BEFORE, self.BEFORE, {}))
        self.assertTrue(differs_only_by({}, {}, renames))

    def test_rejects_a_changed_test(self):
        for old, new in [("== 2", "== 3"), ("== 2", "!= 2"), ("assert ", ""),
                         ("    assert myX == 2\n", ""), ("assert myX", "assert my_x"),
                         ("test_sum", "testSum")]:
            with self.subTest(old=old, new=new):
                self.assertFalse(
                    differs_only_by(self.BEFORE, self.changed(old, new), {"my_x": "myX"}))

    def test_rejects_other_file_changes(self):
        renames = {"my_x": "myX"}
        good = self.changed("", "")
        self.assertFalse(differs_only_by(self.BEFORE, {**good, "a.json": "{ }"}, renames))
        self.assertFalse(differs_only_by(self.BEFORE, {**good, "b.py": ""}, renames))
        self.assertFalse(differs_only_by(self.BEFORE, {"t.py": good["t.py"]}, renames))

    def test_rejects_two_names_that_become_one(self):
        before = {"a.py": "a_1 = 5\na1 = 6\n"}
        after = {"a.py": "a1 = 5\na1 = 6\n"}
        self.assertFalse(differs_only_by(before, after, {"a_1": "a1"}))

    def test_imports_are_checked(self):
        before = {"a.py": "from ..my_x import my_y as my_z\nimport my_x.my_y\n"}
        renames = {"my_x": "myX", "my_y": "myY", "my_z": "myZ"}
        after = {"a.py": "from ..myX import myY as myZ\nimport myX.myY\n"}
        self.assertEqual(apply_renames(before, renames), after)
        self.assertTrue(differs_only_by(before, after, renames))
        self.assertFalse(differs_only_by(before, after, {**renames, "my_y": "y"}))


def random_program(rng):
    """Build a runnable program that appends its results to a list named out."""
    pool = ["a_b", "a_1", "a1", "aB", "c_1_d", "c1_d", "e_f", "g_h_i", "gHI", "j_k"]
    known, lines = [], ["out = []"]
    functions = {}

    def value():
        return rng.choice(known) if known and rng.random() < 0.7 else str(rng.randint(0, 9))

    for _ in range(rng.randint(3, 12)):
        name = rng.choice(pool)
        kind = rng.randrange(5)
        if kind == 0 and name not in known:
            params = rng.sample(pool, 2)
            lines += [f"def {name}({params[0]}, {params[1]}=3):",
                      f"    return {params[0]} * 10 + {params[1]}"]
            functions[name] = True
            continue
        if kind == 1 and functions:
            called = rng.choice(sorted(functions))
            lines.append(f"out.append({called}({value()}, {value()}))")
            continue
        if kind == 2:
            lines.append(f"out.append(f'{{{value()}}}-{{{value()}:03d}}')")
            continue
        if kind == 3:
            lines.append(f"out.append([{name} + {value()} for {name} in range(3)])"
                         if name not in functions else "out.append(0)")
            continue
        functions.pop(name, None)
        lines.append(f"{name} = {value()} + {value()}")
        if name not in known:
            known.append(name)
    return "\n".join(lines) + "\n"


class WholeRunTests(unittest.TestCase):
    def test_random_programs_do_the_same_thing(self):
        rng = random.Random(1250)
        renamed = clashes = 0
        for _ in range(600):
            files = {"a.py": random_program(rng)}
            plan = plan_renames(files)
            after = apply_renames(files, plan.renames)
            with self.subTest(source=files["a.py"]):
                self.assertTrue(differs_only_by(files, after, plan.renames))
                old, new = {}, {}
                exec(files["a.py"], old)
                exec(after["a.py"], new)
                self.assertEqual(old["out"], new["out"])
                back = {new_name: name for name, new_name in plan.renames.items()}
                self.assertEqual(apply_renames(after, back), files)
            renamed += len(plan.renames)
            clashes += len(plan.kept)
        self.assertGreater(renamed, 300)
        self.assertGreater(clashes, 300)


class OldNameTests(unittest.TestCase):
    def test_forwards_and_warns(self):
        def findUser(user, *, limit=1):
            """Find."""
            return user, limit

        find_user = old_name_for(findUser, "find_user")
        self.assertEqual((find_user.__name__, find_user.__doc__), ("find_user", "Find."))
        self.assertEqual(findUser.__name__, "findUser")
        with self.assertWarns(DeprecationWarning) as caught:
            self.assertEqual(find_user("ann", limit=4), ("ann", 4))
        self.assertEqual(caught.filename, __file__)
        with warnings.catch_warnings():
            warnings.simplefilter("error")
            self.assertEqual(findUser("bo"), ("bo", 1))


if __name__ == "__main__":
    unittest.main()
