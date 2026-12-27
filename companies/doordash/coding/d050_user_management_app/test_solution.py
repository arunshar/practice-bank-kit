"""Tests for d050. Run with: practicebank test d050 --target solution"""

import random
import unittest

from solution import (
    DEFAULT_PAGE_SIZE,
    MAX_PAGE_SIZE,
    UserApi,
    run_request,
    validate_user,
)


def person(name="Alice", email="alice@example.com"):
    return {"name": name, "email": email}


def seeded(count):
    return [{"id": i, **person(f"User {i}", f"u{i}@example.com")} for i in range(1, count + 1)]


def ids(response):
    return [user["id"] for user in response["body"]["items"]]


class SourceExamples(unittest.TestCase):
    def test_empty_list_payload(self):
        payload = {"initialUsers": [], "request": {"method": "GET", "path": "/api/users"}}
        self.assertEqual(run_request(payload), {"status": 200, "body": {"items": [], "total": 0}})

    def test_acceptance_flow(self):
        api = UserApi()
        created = api.handle("POST", "/api/users", person())
        self.assertEqual(created, {"status": 201, "body": {"id": 1, **person()}})
        self.assertEqual(api.handle("GET", "/api/users")["body"]["items"], [{"id": 1, **person()}])

        renamed = api.handle("PUT", "/api/users/1", person(name="Alicia"))
        self.assertEqual(renamed["status"], 200)
        self.assertEqual(api.handle("GET", "/api/users")["body"]["items"][0]["name"], "Alicia")

        self.assertEqual(api.handle("DELETE", "/api/users/1"), {"status": 204, "body": None})
        self.assertEqual(api.handle("GET", "/api/users/1")["status"], 404)


class Validation(unittest.TestCase):
    def test_valid_input(self):
        self.assertEqual(validate_user(person()), {})
        self.assertEqual(validate_user(person(email=" a+b@mail.example.co ")), {})

    def test_bad_names(self):
        for name in ("", "   ", "\t\n", None, 7, ["a"]):
            with self.subTest(name=name):
                self.assertEqual(list(validate_user(person(name=name))), ["name"])

    def test_bad_emails(self):
        bad = ["", "a", "a@", "@b.com", "a@b", "a@@b.com", "a@b@c.com", "a b@c.com",
               "a@c .com", "a@.com", "a@com.", "a@b..com", None, 5]
        for email in bad:
            with self.subTest(email=email):
                self.assertEqual(list(validate_user(person(email=email))), ["email"])

    def test_both_fields_reported(self):
        self.assertEqual(set(validate_user({})), {"name", "email"})

    def test_non_object_body(self):
        for body in (None, [], "x", 3):
            with self.subTest(body=body):
                self.assertEqual(list(validate_user(body)), ["body"])
                response = UserApi().handle("POST", "/api/users", body)
                self.assertEqual(response["status"], 400)

    def test_rejected_create_changes_nothing(self):
        api = UserApi()
        response = api.handle("POST", "/api/users", person(name=" "))
        self.assertEqual(response["status"], 400)
        self.assertIn("name", response["body"]["fields"])
        self.assertEqual(api.handle("GET", "/api/users")["body"]["total"], 0)
        self.assertEqual(api.handle("POST", "/api/users", person())["body"]["id"], 1)

    def test_rejected_edit_changes_nothing(self):
        api = UserApi()
        api.handle("POST", "/api/users", person())
        self.assertEqual(api.handle("PUT", "/api/users/1", {"name": "Bob"})["status"], 400)
        self.assertEqual(api.handle("GET", "/api/users/1")["body"], {"id": 1, **person()})

    def test_trims_and_drops_extra_fields(self):
        api = UserApi()
        body = {"id": 99, "role": "admin", **person("  Alice ", " alice@example.com ")}
        self.assertEqual(api.handle("POST", "/api/users", body)["body"], {"id": 1, **person()})
        edited = api.handle("PUT", "/api/users/1", body)["body"]
        self.assertEqual(edited, {"id": 1, **person()})

    def test_duplicate_email_is_allowed(self):
        api = UserApi()
        api.handle("POST", "/api/users", person())
        self.assertEqual(api.handle("POST", "/api/users", person())["status"], 201)


class Routing(unittest.TestCase):
    def test_missing_user_is_404_for_each_method(self):
        api = UserApi(seeded(1))
        for method in ("GET", "PUT", "DELETE"):
            with self.subTest(method=method):
                self.assertEqual(api.handle(method, "/api/users/2", person())["status"], 404)

    def test_missing_user_is_checked_before_the_body(self):
        self.assertEqual(UserApi().handle("PUT", "/api/users/5", {})["status"], 404)

    def test_second_delete_is_404(self):
        api = UserApi(seeded(1))
        self.assertEqual(api.handle("DELETE", "/api/users/1")["status"], 204)
        self.assertEqual(api.handle("DELETE", "/api/users/1")["status"], 404)

    def test_malformed_ids(self):
        api = UserApi(seeded(2))
        for raw in ("0", "-1", "01", "1.5", "abc", "+1", " 1", "\u0661", "\u00b2", "9" * 19, "9" * 5000):
            with self.subTest(raw=raw[:25]):
                self.assertEqual(api.handle("DELETE", "/api/users/" + raw)["status"], 400)
        self.assertEqual(api.handle("GET", "/api/users")["body"]["total"], 2)

    def test_largest_accepted_id_length(self):
        self.assertEqual(UserApi().handle("GET", "/api/users/" + "9" * 18)["status"], 404)

    def test_unknown_routes(self):
        api = UserApi(seeded(1))
        for path in ("/api/user", "/api/users/", "/api/users/1/posts", "/api/usersx", "/"):
            with self.subTest(path=path):
                self.assertEqual(api.handle("GET", path)["status"], 404)

    def test_wrong_method(self):
        api = UserApi(seeded(1))
        self.assertEqual(api.handle("DELETE", "/api/users")["status"], 405)
        self.assertEqual(api.handle("POST", "/api/users/1", person())["status"], 405)
        self.assertEqual(api.handle("PATCH", "/api/users/abc")["status"], 405)

    def test_method_is_case_insensitive(self):
        self.assertEqual(UserApi().handle("get", "/api/users")["status"], 200)

    def test_ids_are_not_reused(self):
        api = UserApi(seeded(2))
        api.handle("DELETE", "/api/users/2")
        self.assertEqual(api.handle("POST", "/api/users", person())["body"]["id"], 3)

    def test_responses_are_copies(self):
        api = UserApi()
        api.handle("POST", "/api/users", person())["body"]["name"] = "x"
        api.handle("GET", "/api/users")["body"]["items"][0]["name"] = "y"
        api.handle("GET", "/api/users/1")["body"]["name"] = "z"
        self.assertEqual(api.handle("GET", "/api/users/1")["body"]["name"], "Alice")
        api.handle("PUT", "/api/users/1", person())["body"]["name"] = "w"
        self.assertEqual(api.handle("GET", "/api/users/1")["body"]["name"], "Alice")


class Seeding(unittest.TestCase):
    def test_unsorted_seed_lists_by_id(self):
        api = UserApi([{"id": 7, **person()}, {"id": 2, **person()}])
        self.assertEqual(ids(api.handle("GET", "/api/users")), [2, 7])
        self.assertEqual(api.handle("POST", "/api/users", person())["body"]["id"], 8)

    def test_seed_is_not_shared_with_caller(self):
        rows = seeded(1)
        api = UserApi(rows)
        rows[0]["name"] = "changed"
        self.assertEqual(api.handle("GET", "/api/users/1")["body"]["name"], "User 1")

    def test_bad_seeds_raise(self):
        bad = [
            [{"id": 0, **person()}],
            [{"id": -1, **person()}],
            [{"id": True, **person()}],
            [{"id": "1", **person()}],
            [{"id": 10**18, **person()}],
            [person()],
            [{"id": 1, **person()}, {"id": 1, **person()}],
            [{"id": 1, **person(name="")}],
            ["alice"],
        ]
        for rows in bad:
            with self.subTest(rows=rows):
                with self.assertRaises(ValueError):
                    UserApi(rows)


class SearchAndPages(unittest.TestCase):
    def setUp(self):
        self.api = UserApi([
            {"id": 1, **person("Alice Smith", "alice@example.com")},
            {"id": 2, **person("Bob", "bob@ALICE.org")},
            {"id": 3, **person("Carol", "carol+x@example.com")},
        ])

    def search(self, query):
        return self.api.handle("GET", "/api/users" + query)

    def test_case_insensitive_name_or_email(self):
        self.assertEqual(ids(self.search("?q=ALICE")), [1, 2])
        self.assertEqual(ids(self.search("?q=aLiCe%20s")), [1])

    def test_encoded_characters(self):
        self.assertEqual(ids(self.search("?q=%2Bx%40")), [3])
        self.assertEqual(ids(self.search("?q=alice+smith")), [1])

    def test_blank_query_matches_everyone(self):
        for query in ("", "?q=", "?q=%20%20", "?other=1"):
            with self.subTest(query=query):
                self.assertEqual(ids(self.search(query)), [1, 2, 3])

    def test_first_repeated_parameter_wins(self):
        self.assertEqual(ids(self.search("?q=bob&q=carol")), [2])

    def test_match_does_not_cross_fields(self):
        self.assertEqual(self.search("?q=smithalice")["body"], {"items": [], "total": 0})

    def test_filter_then_paginate(self):
        response = self.search("?q=alice&page=2&page_size=1")
        self.assertEqual((ids(response), response["body"]["total"]), ([2], 2))

    def test_page_past_the_end(self):
        response = self.search("?page=3&page_size=2")
        self.assertEqual(response["body"], {"items": [], "total": 3})

    def test_last_partial_page(self):
        self.assertEqual(ids(self.search("?page=2&page_size=2")), [3])

    def test_defaults(self):
        api = UserApi(seeded(25))

        def get(query):
            return ids(api.handle("GET", "/api/users" + query))

        self.assertEqual(get(""), list(range(1, 26)))
        self.assertEqual(get("?page=2"), list(range(11, 11 + DEFAULT_PAGE_SIZE)))
        self.assertEqual(get("?page_size=4"), [1, 2, 3, 4])

    def test_page_size_limit(self):
        self.assertEqual(self.search(f"?page_size={MAX_PAGE_SIZE}")["status"], 200)
        self.assertEqual(self.search(f"?page_size={MAX_PAGE_SIZE + 1}")["status"], 400)

    def test_bad_paging_values(self):
        for value in ("0", "-1", "", "x", "1.0", "%D9%A1", "9" * 5000):
            for key in ("page", "page_size"):
                with self.subTest(key=key, value=value[:10]):
                    self.assertEqual(self.search(f"?{key}={value}")["status"], 400)

    def test_hundred_users(self):
        response = UserApi(seeded(100)).handle("GET", "/api/users")
        self.assertEqual(response["body"]["total"], 100)


class Adversarial(unittest.TestCase):
    def test_search_folds_case_beyond_ascii(self):
        api = UserApi([{"id": 1, **person("Stra\u00dfe", "s@x.io")}])
        response = api.handle("GET", "/api/users?q=STRASSE")
        self.assertEqual(ids(response), [1])

    def test_deeply_nested_seed_id_raises_value_error(self):
        deep = []
        for _ in range(100_000):
            deep = [deep]
        with self.assertRaises(ValueError):
            UserApi([{"id": deep, **person()}])


class Randomized(unittest.TestCase):
    def test_against_list_model(self):
        rng = random.Random(50)
        words = ["al", "AL", "bo", "Cy", "x", ""]
        for _ in range(150):
            api, rows, next_id = UserApi(), [], 1
            for _ in range(60):
                action = rng.choice(["add", "add", "edit", "delete", "read", "list"])
                target = rng.randint(1, next_id + 1)
                index = next((i for i, row in enumerate(rows) if row["id"] == target), None)
                body = person(rng.choice(words) + rng.choice(words), rng.choice(["al", "bo"]) + "@x.io")
                valid = body["name"] != ""
                if action == "add":
                    status = api.handle("POST", "/api/users", body)["status"]
                    self.assertEqual(status, 201 if valid else 400)
                    if valid:
                        rows.append({"id": next_id, **body})
                        next_id += 1
                elif action == "edit":
                    status = api.handle("PUT", f"/api/users/{target}", body)["status"]
                    self.assertEqual(status, 404 if index is None else 200 if valid else 400)
                    if index is not None and valid:
                        rows[index] = {"id": target, **body}
                elif action == "delete":
                    status = api.handle("DELETE", f"/api/users/{target}")["status"]
                    self.assertEqual(status, 404 if index is None else 204)
                    if index is not None:
                        del rows[index]
                elif action == "read":
                    response = api.handle("GET", f"/api/users/{target}")
                    if index is None:
                        self.assertEqual(response["status"], 404)
                    else:
                        self.assertEqual(response["body"], rows[index])
                else:
                    q, page, size = rng.choice(words), rng.randint(1, 4), rng.randint(1, 5)
                    matches = [
                        row for row in sorted(rows, key=lambda row: row["id"])
                        if q.lower() in row["name"].lower() or q.lower() in row["email"].lower()
                    ]
                    expected = [row for i, row in enumerate(matches) if i // size == page - 1]
                    response = api.handle("GET", f"/api/users?q={q}&page={page}&page_size={size}")
                    self.assertEqual(response["body"], {"items": expected, "total": len(matches)})


if __name__ == "__main__":
    unittest.main()
