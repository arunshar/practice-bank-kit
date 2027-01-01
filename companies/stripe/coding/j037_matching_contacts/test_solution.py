import contextlib
import functools
import io
import random
import re
import unittest
from unittest import mock

from solution import (
    email_domain,
    filter_by_preferences,
    main,
    match_by_domain,
    match_company_contacts,
    match_with_subdomains,
    matches,
    rank_matches,
    rank_with_optional,
    read_rows,
    solve,
    top_matches,
)

PEOPLE = [
    "ana,ana@acme.test,role=engineer|manager;city=paris|oslo",
    "ben,ben@acme.test,",
    "cho,cho@birch.test,city=lima",
    "dev,dev@cedar.test,role=engineer",
]
CONTACTS = [
    "c1,eli@acme.test,role=manager;city=paris",
    "c2,fay@ACME.test,role=engineer;city=oslo",
    "c3,gil@birch.test,role=engineer;city=rome",
    "c4,hal@acme.test,role=designer;city=paris",
    "c5,ana@acme.test,role=engineer;city=paris",
    "c6,ivy@acme.test,role=engineer;city=paris",
    "c7,jon@eu.acme.test,role=engineer;city=paris",
    "c8,kim@birch.test,role=manager",
]
WILD_PEOPLE = [
    "ana,ana@acme.test,role=des*|*;city=paris|*",
    "ben,ben@acme.test,role=*er;city=*s|*",
    "cho,cho@birch.test,city=*",
    "dev,dev@cedar.test,role=*",
]


def rank_with_wildcards(people, contacts):
    return rank_matches(people, contacts, wildcards=True)


def input_text(people, contacts):
    return "\n".join([str(len(people)), *people, str(len(contacts)), *contacts]) + "\n"


BASE_FUNCTIONS = (match_by_domain, filter_by_preferences, rank_matches, rank_with_wildcards)


class ExampleTests(unittest.TestCase):
    def test_part_1(self):
        got = match_by_domain(PEOPLE, CONTACTS)
        self.assertEqual(
            got,
            {
                "ana": ["c1", "c2", "c4", "c6"],
                "ben": ["c1", "c2", "c4", "c5", "c6"],
                "cho": ["c3", "c8"],
                "dev": [],
            },
        )
        self.assertEqual(list(got), ["ana", "ben", "cho", "dev"])

    def test_part_2_filter_only(self):
        self.assertEqual(
            filter_by_preferences(PEOPLE, CONTACTS),
            {
                "ana": ["c1", "c2", "c6"],
                "ben": ["c1", "c2", "c4", "c5", "c6"],
                "cho": [],
                "dev": [],
            },
        )

    def test_part_2(self):
        expected = {
            "ana": ["c6", "c2", "c1"],
            "ben": ["c1", "c2", "c4", "c5", "c6"],
            "cho": [],
            "dev": [],
        }
        self.assertEqual(rank_matches(PEOPLE, CONTACTS), expected)
        # Rules without a "*" mean the same in Part 3.
        self.assertEqual(rank_with_wildcards(PEOPLE, CONTACTS), expected)

    def test_part_3(self):
        self.assertEqual(
            rank_with_wildcards(WILD_PEOPLE, CONTACTS),
            {
                "ana": ["c4", "c1", "c6", "c2"],
                "ben": ["c1", "c4", "c5", "c6", "c2"],
                "cho": ["c3"],
                "dev": [],
            },
        )

    def test_star_is_a_plain_character_in_part_2(self):
        self.assertEqual(
            rank_matches(WILD_PEOPLE, CONTACTS), {"ana": [], "ben": [], "cho": [], "dev": []})
        self.assertEqual(
            rank_matches(["p,p@a.test,role=x*"], ["c1,x@a.test,role=xy", "c2,x@a.test,role=x*"]),
            {"p": ["c2"]})

    def test_whole_program(self):
        text = input_text(PEOPLE, CONTACTS)
        self.assertEqual(
            solve(text, 1), "ana,c1,c2,c4,c6\nben,c1,c2,c4,c5,c6\ncho,c3,c8\ndev\n")
        self.assertEqual(solve(text, 2), "ana,c6,c2,c1\nben,c1,c2,c4,c5,c6\ncho\ndev\n")
        self.assertEqual(
            solve(input_text(WILD_PEOPLE, CONTACTS), 3),
            "ana,c4,c1,c6,c2\nben,c1,c4,c5,c6,c2\ncho,c3\ndev\n")

    def test_variant_c(self):
        got = match_with_subdomains(PEOPLE, CONTACTS)
        self.assertEqual(got["ana"], ["c1", "c2", "c4", "c6", "c7"])
        self.assertEqual(got["cho"], ["c3", "c8"])

    def test_variant_d(self):
        people = ["ana,ana@acme.test,role=engineer|manager;city~oslo"]
        self.assertEqual(
            rank_with_optional(people, CONTACTS), {"ana": ["c2", "c6", "c1"]}
        )


class InputTests(unittest.TestCase):
    def test_read_rows(self):
        self.assertEqual(read_rows(input_text(PEOPLE, CONTACTS)), (PEOPLE, CONTACTS))
        self.assertEqual(read_rows("0\n0"), ([], []))
        self.assertEqual(read_rows("1\np\n0\n\n  \n"), (["p"], []))
        self.assertEqual(read_rows("0\n2\nc\nd\n"), ([], ["c", "d"]))

    def test_bad_shape(self):
        for text in ("", "\n", "x\n0\n", "-1\n0\n", "1.0\np\n0\n", "\u0661\np\n0\n", "0\n",
                     "2\np\n", "1\np\n", "1\np\n2\nc\n", "0\n0\nc\n", "0\n1\nc\nd\n", "\n0\n0\n"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                read_rows(text)

    def test_windows_line_ends(self):
        text = input_text(PEOPLE, CONTACTS).replace("\n", "\r\n")
        for part in (1, 2, 3):
            self.assertEqual(solve(text, part), solve(input_text(PEOPLE, CONTACTS), part))

    def test_empty_people_and_bad_part(self):
        self.assertEqual(solve("0\n0\n", 2), "")
        for part in (0, 4, "1"):
            with self.subTest(part=part), self.assertRaises(ValueError):
                solve("0\n0\n", part)

    def test_main_uses_the_standard_streams(self):
        text = input_text(WILD_PEOPLE, CONTACTS)
        for args, part in [((1,), 1), ((2,), 2), ((3,), 3), ((), 3)]:
            out = io.StringIO()
            with mock.patch("sys.stdin", io.StringIO(text)), contextlib.redirect_stdout(out):
                main(*args)
            self.assertEqual(out.getvalue(), solve(text, part))


class MatchesTests(unittest.TestCase):
    def test_exact(self):
        self.assertTrue(matches("ab", "ab"))
        for rule, value in [("ab", "abc"), ("ab", "AB"), ("a*", "ab"), ("*", "a")]:
            self.assertFalse(matches(rule, value))
        self.assertTrue(matches("a*", "a*"))

    def test_wildcards(self):
        yes = [("*", ""), ("*", "abc"), ("a*", "a"), ("a*", "abc"), ("*c", "abc"), ("a*c", "ac"),
               ("a*c", "abc"), ("**", "x"), ("a*b*c", "aXbYc"), ("*ab*ab*", "abab"), ("a.c", "a.c"),
               ("*aab", "aaaab"), ("a*", "a*")]
        no = [("a*", ""), ("a*", "ba"), ("*c", "cb"), ("a*a", "a"), ("ab*ba", "aba"),
              ("*ab*ab*", "aba"), ("a*b*c", "acb"), ("a.*", "abc"), ("a?*", "abc"), ("[ab]*", "a"),
              ("A*", "abc"), ("ab", "abc"), ("a*bc*c", "abc")]
        for rule, value in yes:
            with self.subTest(rule=rule, value=value):
                self.assertTrue(matches(rule, value, wildcards=True))
        for rule, value in no:
            with self.subTest(rule=rule, value=value):
                self.assertFalse(matches(rule, value, wildcards=True))

    def test_random_against_regular_expressions(self):
        rng = random.Random(3)
        for _ in range(4000):
            rule = "".join(rng.choice("ab*") for _ in range(rng.randint(1, 6)))
            value = "".join(rng.choice("ab") for _ in range(rng.randint(0, 7)))
            pattern = ".*".join(re.escape(piece) for piece in rule.split("*"))
            self.assertEqual(
                matches(rule, value, wildcards=True), re.fullmatch(pattern, value) is not None,
                (rule, value))


class EmailTests(unittest.TestCase):
    def test_good(self):
        self.assertEqual(email_domain("a@b@C.test"), "c.test")
        self.assertEqual(email_domain("Ana@ACME.Test"), "acme.test")
        self.assertEqual(email_domain("  a.b+c@eu.acme.test "), "eu.acme.test")

    def test_bad(self):
        for email in (
            "", "ana", "@acme.test", "ana@", "a@b.test@", "a@acme", "a@.test",
            "a@acme.", "a@acme..test", "a b@acme.test", "a@ac me.test",
        ):
            with self.subTest(email=email), self.assertRaises(ValueError):
                email_domain(email)


class RuleTests(unittest.TestCase):
    def test_empty_inputs(self):
        for function in BASE_FUNCTIONS:
            self.assertEqual(function([], []), {})
            self.assertEqual(function([], CONTACTS), {})
            self.assertEqual(function(["p,p@a.test,role=x"], []), {"p": []})

    def test_own_address_ignores_case(self):
        contacts = ["c1,PAT@A.test,", "c2,patty@a.test,"]
        for function in BASE_FUNCTIONS:
            self.assertEqual(function(["p,pat@a.test,"], contacts), {"p": ["c2"]})

    def test_similar_domains_do_not_match(self):
        contacts = ["c1,x@notacme.test,", "c2,x@acme.test.org,", "c3,x@eu.acme.test,"]
        self.assertEqual(match_by_domain(["p,p@acme.test,"], contacts), {"p": []})

    def test_first_item_outweighs_all_later_items(self):
        people = ["p,p@a.test,a=1|2;b=1|2|3;c=1|2|3"]
        contacts = ["c1,x@a.test,a=2;b=1;c=1", "c2,y@a.test,a=1;b=3;c=3"]
        self.assertEqual(rank_matches(people, contacts), {"p": ["c2", "c1"]})

    def test_full_tie_keeps_input_order_not_id_order(self):
        people = ["p,p@a.test,role=x"]
        contacts = ["c9,m@a.test,role=x", "c10,n@a.test,role=x", "c1,o@a.test,role=x"]
        self.assertEqual(rank_matches(people, contacts), {"p": ["c9", "c10", "c1"]})
        self.assertEqual(top_matches(people, contacts, 2), {"p": ["c9", "c10"]})

    def test_item_order_comes_from_the_person(self):
        contacts = ["c1,x@a.test,role=x;city=n", "c2,y@a.test,city=m;role=y"]
        people = ["p,p@a.test,role=x|y;city=m|n", "q,q@a.test,city=m|n;role=x|y"]
        self.assertEqual(
            rank_matches(people, contacts), {"p": ["c1", "c2"], "q": ["c2", "c1"]}
        )

    def test_case_spaces_and_repeated_value(self):
        people = [" p , p@a.test , Role = X | y | x "]
        contacts = ["c1,m@a.test,role=Y", " c2 , n@a.test , ROLE = x "]
        self.assertEqual(rank_matches(people, contacts), {"p": ["c2", "c1"]})

    def test_values_rank_by_list_place_and_not_by_number(self):
        people = ["p,p@a.test,size=10|9|\u0669"]
        contacts = ["c1,x@a.test,size=\u0669", "c2,x@a.test,size=9", "c3,x@a.test,size=10",
                    "c4,x@a.test,size=010"]
        self.assertEqual(rank_matches(people, contacts), {"p": ["c3", "c2", "c1"]})

    def test_first_fitting_rule_gives_the_place(self):
        people = ["p,p@a.test,role=en*|engineer|*;city=oslo|*"]
        contacts = ["c1,x@a.test,role=cook;city=oslo", "c2,x@a.test,role=engineer;city=rome",
                    "c3,x@a.test,role=envoy;city=Oslo"]
        self.assertEqual(rank_with_wildcards(people, contacts), {"p": ["c3", "c2", "c1"]})
        # Both engineer rules fit c2, and the earlier one decides, so the city breaks the tie.
        people = ["p,p@a.test,role=engineer|en*;city=oslo|*"]
        self.assertEqual(rank_with_wildcards(people, contacts[1:]), {"p": ["c2", "c3"]})

    def test_star_needs_the_field(self):
        contacts = ["c1,x@a.test,city=rome", "c2,y@a.test,role=cook"]
        self.assertEqual(rank_with_wildcards(["p,p@a.test,city=*"], contacts), {"p": ["c1"]})

    def test_wildcards_ignore_case(self):
        contacts = ["c1,x@a.test,role=ENGineer"]
        self.assertEqual(rank_with_wildcards(["p,p@a.test,Role=Eng*ER"], contacts), {"p": ["c1"]})

    def test_last_at_sign_splits_the_address_in_rows(self):
        people = ["p,x@b.test@a.test,", "q,x@b.test,"]
        contacts = ["c1,y@A.test,", "c2,X@b.test@a.test,", "c3,z@b.test,", "c4,x@b.test,"]
        self.assertEqual(match_by_domain(people, contacts), {"p": ["c1"], "q": ["c3"]})

    def test_star_in_a_contact_value_is_plain_text_in_part_3(self):
        contacts = ["c1,x@a.test,role=*", "c2,x@a.test,role=a*c", "c3,x@a.test,role=abc"]
        # Only the preferred value may hold a pattern, so c1 fits nothing but a lone star.
        self.assertEqual(rank_with_wildcards(["p,p@a.test,role=abc|a*"], contacts), {"p": ["c3", "c2"]})
        self.assertEqual(rank_with_wildcards(["p,p@a.test,role=*c|*"], contacts), {"p": ["c2", "c3", "c1"]})

    def test_two_people_with_one_email(self):
        people = ["p,x@a.test,", "q,X@a.test,role=y"]
        contacts = ["c1,x@A.test,role=y", "c2,z@a.test,role=y"]
        self.assertEqual(rank_matches(people, contacts), {"p": ["c2"], "q": ["c2"]})

    def test_blank_row_is_malformed(self):
        for function in BASE_FUNCTIONS:
            with self.subTest(function=function.__name__), self.assertRaises(ValueError):
                function([""], [])

    def test_shared_contact_email_stays_separate(self):
        contacts = ["c1,x@a.test,", "c2,x@a.test,"]
        self.assertEqual(match_by_domain(["p,p@a.test,"], contacts), {"p": ["c1", "c2"]})

    def test_ids_keep_case(self):
        got = match_by_domain(["p,p@a.test,", "P,r@a.test,"], ["c,x@a.test,"])
        self.assertEqual(got, {"p": ["c"], "P": ["c"]})

    def test_bad_people(self):
        good = "p,p@a.test,role=x"
        for rows in (
            ["p,p@a.test"], ["p,p@a.test,role=x,extra"], [",p@a.test,"], ["p,bad,"],
            [good, good], ["p,p@a.test,role"], ["p,p@a.test,role="],
            ["p,p@a.test,=x"], ["p,p@a.test,role=x|"], ["p,p@a.test,role=x;"],
            ["p,p@a.test,role=x;ROLE=y"], ["p,p@a.test,role=x=y"],
            ["p,p@a.test,role~x"],
        ):
            for function in BASE_FUNCTIONS:
                with self.subTest(rows=rows), self.assertRaises(ValueError):
                    function(rows, [])

    def test_bad_contacts(self):
        good = "c,c@a.test,role=x"
        for rows in (
            ["c,c@a.test"], [",c@a.test,"], ["c,bad,"], [good, good],
            ["c,c@a.test,role"], ["c,c@a.test,role="], ["c,c@a.test,role=x|y"],
            ["c,c@a.test,role=x;role=y"], ["c,c@a.test,role=x;"],
        ):
            for function in BASE_FUNCTIONS:
                with self.subTest(rows=rows), self.assertRaises(ValueError):
                    function([], rows)


class VariantTests(unittest.TestCase):
    def test_limit(self):
        full = rank_matches(PEOPLE, CONTACTS)
        for limit in range(8):
            self.assertEqual(
                top_matches(PEOPLE, CONTACTS, limit),
                {person: ids[:limit] for person, ids in full.items()},
            )
        for bad in (-1, 1.5, True, None):
            with self.subTest(limit=bad), self.assertRaises(ValueError):
                top_matches(PEOPLE, CONTACTS, bad)

    def test_public_domains(self):
        got = match_company_contacts(PEOPLE, CONTACTS, ["Acme.TEST"])
        self.assertEqual(got, {"ana": [], "ben": [], "cho": ["c3", "c8"], "dev": []})
        self.assertEqual(
            match_company_contacts(PEOPLE, CONTACTS, []),
            match_by_domain(PEOPLE, CONTACTS),
        )

    def test_public_domain_does_not_block_its_subdomains(self):
        people = ["p,p@eu.acme.test,"]
        got = match_company_contacts(people, CONTACTS, ["acme.test"])
        self.assertEqual(got, {"p": ["c7"]})

    def test_subdomain_is_one_way_and_cuts_at_dots(self):
        people = ["p,p@acme.test,", "q,q@eu.acme.test,"]
        contacts = [
            "c1,x@a.eu.acme.test,", "c2,x@notacme.test,", "c3,x@acme.test,",
            "c4,x@eu.acme.test,", "c5,P@acme.test,",
        ]
        self.assertEqual(
            match_with_subdomains(people, contacts),
            {"p": ["c1", "c3", "c4"], "q": ["c1", "c4"]},
        )

    def test_domain_with_many_labels(self):
        deep = "x." * 500 + "acme.test"
        got = match_with_subdomains(["p,p@acme.test,", f"q,q@x.{deep},"], [f"c,c@{deep},"])
        self.assertEqual(got, {"p": ["c"], "q": []})

    def test_optional_items(self):
        contacts = [
            "c1,m@a.test,", "c2,n@a.test,city=z", "c3,o@a.test,city=y",
            "c4,q@a.test,city=x",
        ]
        self.assertEqual(
            rank_with_optional(["p,p@a.test,city~x|y"], contacts),
            {"p": ["c4", "c3", "c1", "c2"]},
        )
        # A repeated value leaves a gap, and the last listed value still wins.
        self.assertEqual(
            rank_with_optional(["p,p@a.test,city~x|x|y"], contacts),
            {"p": ["c4", "c3", "c1", "c2"]},
        )
        for bad in ("city~", "~x", "city~x=y", "city=x~y", "city~x;city=x"):
            with self.subTest(item=bad), self.assertRaises(ValueError):
                rank_with_optional([f"p,p@a.test,{bad}"], contacts)


def brute(people, contacts, subdomains=False):
    """Compare every pair, on structured rows, straight from the written rules.

    Returns the matched, filtered and ranked answers.
    """
    matched, filtered, ranked = {}, {}, {}
    for person_id, person_email, wants in people:
        home = person_email.split("@")[1]
        near, kept = [], []
        for contact_id, contact_email, has in contacts:
            other = contact_email.split("@")[1]
            fits = other == home or (subdomains and other.endswith("." + home))
            if not fits or contact_email == person_email:
                continue
            near.append(contact_id)
            if all(
                has.get(field) in values
                for field, required, values in wants
                if required
            ):
                kept.append((contact_id, has))

        def compare(left, right):
            for field, _, values in wants:
                a, b = left[1].get(field), right[1].get(field)
                for value in values:
                    if a == value and b != value:
                        return -1
                    if b == value and a != value:
                        return 1
                    if a == b == value:
                        break
            return 0

        matched[person_id] = near
        filtered[person_id] = [contact_id for contact_id, _ in kept]
        ranked[person_id] = [
            c for c, _ in sorted(kept, key=functools.cmp_to_key(compare))
        ]
    return matched, filtered, ranked


class RandomTests(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(37)
        domains = ["a.test", "b.test", "x.a.test", "y.x.a.test", "ba.test"]
        fields, values = ["f", "g", "h"], ["1", "2", "3", "4"]

        def email():
            return f"{rng.choice('mnopq')}@{rng.choice(domains)}"

        def noisy(text):
            return "".join(rng.choice((ch, ch.upper())) for ch in text)

        for trial in range(1500):
            optional = trial % 2 == 1
            people = [
                (
                    f"p{i}",
                    email(),
                    [
                        (f, not (optional and rng.random() < 0.5),
                         rng.sample(values, rng.randint(1, 4)))
                        for f in rng.sample(fields, rng.randint(0, 3))
                    ],
                )
                for i in range(rng.randint(0, 4))
            ]
            contacts = [
                (
                    f"c{i}",
                    email(),
                    {f: rng.choice(values) for f in fields if rng.random() < 0.8},
                )
                for i in rng.sample(range(20), rng.randint(0, 14))
            ]
            people_rows = [
                f"{i},{noisy(e)},"
                + ";".join(
                    noisy(f) + ("=" if required else "~") + "|".join(v)
                    for f, required, v in wants
                )
                for i, e, wants in people
            ]
            contact_rows = [
                f"{i},{noisy(e)}," + ";".join(f"{noisy(f)}={v}" for f, v in has.items())
                for i, e, has in contacts
            ]
            matched, filtered, ranked = brute(people, contacts)
            self.assertEqual(rank_with_optional(people_rows, contact_rows), ranked)
            if optional:
                continue
            self.assertEqual(match_by_domain(people_rows, contact_rows), matched)
            self.assertEqual(filter_by_preferences(people_rows, contact_rows), filtered)
            self.assertEqual(rank_matches(people_rows, contact_rows), ranked)
            self.assertEqual(rank_with_wildcards(people_rows, contact_rows), ranked)
            self.assertEqual(
                solve(input_text(people_rows, contact_rows), 2),
                "".join(",".join([p, *ids]) + "\n" for p, ids in ranked.items()))
            limit = rng.randint(0, 5)
            self.assertEqual(
                top_matches(people_rows, contact_rows, limit),
                {p: ids[:limit] for p, ids in ranked.items()},
            )
            self.assertEqual(
                match_with_subdomains(people_rows, contact_rows),
                brute(people, contacts, subdomains=True)[0],
            )
            self.assertEqual(
                match_company_contacts(people_rows, contact_rows, ["a.test"]),
                brute(people, [c for c in contacts if not c[1].endswith("@a.test")])[0],
            )

    def test_wildcard_ranking_against_expanded_rules(self):
        # Replace each pattern by the values of a small world that fit it.
        rng = random.Random(373)
        world = ["a", "ab", "b", "ba", "bb"]
        for _ in range(500):
            wants = []
            for field in rng.sample(["f", "g"], rng.randint(0, 2)):
                rules = ["".join(rng.choice("ab**") for _ in range(rng.randint(1, 3)))
                         for _ in range(rng.randint(1, 3))]
                wants.append((field, rules))
            contacts = [(f"c{i}", f"x{i}@a.test", {f: rng.choice(world) for f in "fg" if rng.random() < 0.8})
                        for i in range(rng.randint(0, 8))]
            person = "p,p@a.test," + ";".join(f"{f}={'|'.join(rules)}" for f, rules in wants)
            rows = [f"{i},{e}," + ";".join(f"{f}={v}" for f, v in has.items()) for i, e, has in contacts]

            def place(rules, value):
                for index, rule in enumerate(rules):
                    pattern = ".*".join(re.escape(piece) for piece in rule.split("*"))
                    if value is not None and re.fullmatch(pattern, value):
                        return index
                return None

            keys = [([place(rules, has.get(f)) for f, rules in wants], i) for i, _, has in contacts]
            kept = [(key, i) for key, i in keys if None not in key]
            expected = [i for _, i in sorted(kept, key=lambda pair: pair[0])]
            self.assertEqual(rank_with_wildcards([person], rows), {"p": expected})


if __name__ == "__main__":
    unittest.main()
