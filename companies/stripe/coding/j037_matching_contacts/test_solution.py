import functools
import random
import unittest

from solution import (
    email_domain,
    filter_by_preferences,
    match_by_domain,
    match_company_contacts,
    match_with_subdomains,
    rank_matches,
    rank_with_optional,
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
BASE_FUNCTIONS = (match_by_domain, filter_by_preferences, rank_matches)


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

    def test_part_2(self):
        self.assertEqual(
            filter_by_preferences(PEOPLE, CONTACTS),
            {
                "ana": ["c1", "c2", "c6"],
                "ben": ["c1", "c2", "c4", "c5", "c6"],
                "cho": [],
                "dev": [],
            },
        )

    def test_part_3(self):
        self.assertEqual(
            rank_matches(PEOPLE, CONTACTS),
            {
                "ana": ["c6", "c2", "c1"],
                "ben": ["c1", "c2", "c4", "c5", "c6"],
                "cho": [],
                "dev": [],
            },
        )

    def test_variant_c(self):
        got = match_with_subdomains(PEOPLE, CONTACTS)
        self.assertEqual(got["ana"], ["c1", "c2", "c4", "c6", "c7"])
        self.assertEqual(got["cho"], ["c3", "c8"])

    def test_variant_d(self):
        people = ["ana,ana@acme.test,role=engineer|manager;city~oslo"]
        self.assertEqual(
            rank_with_optional(people, CONTACTS), {"ana": ["c2", "c6", "c1"]}
        )


class EmailTests(unittest.TestCase):
    def test_good(self):
        self.assertEqual(email_domain("Ana@ACME.Test"), "acme.test")
        self.assertEqual(email_domain("  a.b+c@eu.acme.test "), "eu.acme.test")

    def test_bad(self):
        for email in (
            "", "ana", "@acme.test", "ana@", "a@b@c.test", "a@acme", "a@.test",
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


if __name__ == "__main__":
    unittest.main()
