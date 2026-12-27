"""Tests for r008. They use only the public request interface and the WSGI application."""
import io
import json
import random
import threading
import unittest
from urllib.parse import quote
from wsgiref.util import setup_testing_defaults

from solution import (DEFAULT_LIMIT, MAX_BODY_BYTES, MAX_KEY_CHARS, MAX_LIMIT, MAX_TAG_CHARS,
                      MAX_TAGS, MAX_TEXT_CHARS, MAX_TITLE_CHARS, MAX_USER_CHARS,
                      QAService, make_wsgi_app)


class ServiceCase(unittest.TestCase):
    def setUp(self):
        self.service = QAService()
        self.addCleanup(self.service.close)

    def call(self, status, method, target, body=None, user=None, key=None):
        response = self.service.handle(method, target, body, user, key)
        self.assertEqual(response.status, status, response.body)
        if status >= 400:
            self.assertEqual(set(response.body), {"error"})
            self.assertEqual(set(response.body["error"]), {"code", "message"})
        return response.body

    def ask(self, user="ann", title="T", body="B", **extra):
        return self.call(201, "POST", "/questions", {"title": title, "body": body, **extra},
                         user)["id"]

    def answer(self, question, user="bob", body="A"):
        return self.call(201, "POST", f"/questions/{question}/answers", {"body": body}, user)["id"]

    def vote(self, kind, post, user, value):
        return self.call(200, "PUT", f"/{kind}/{post}/vote", {"value": value}, user)

    def ids(self, target):
        return [item["id"] for item in self.call(200, "GET", target)["items"]]


class ExampleTests(ServiceCase):
    def test_example_1_create_and_read(self):
        response = self.service.handle(
            "POST", "/questions",
            {"title": "How do I reverse a list?", "body": "In Python.", "tags": ["Python", "list"]},
            "ann")
        self.assertEqual(response.status, 201)
        number = response.body["id"]
        self.assertEqual(response.headers["Location"], f"/questions/{number}")
        expected = {"id": number, "author": "ann", "title": "How do I reverse a list?",
                    "body": "In Python.", "tags": ["list", "python"], "score": 0,
                    "answer_count": 0, "accepted_answer_id": None}
        self.assertEqual(response.body, expected)
        self.assertEqual(self.call(200, "GET", f"/questions/{number}"), expected)

    def test_example_2_vote_is_a_state(self):
        question = self.ask()
        self.assertEqual(self.vote("questions", question, "bob", 1), {"score": 1, "my_vote": 1})
        self.assertEqual(self.vote("questions", question, "bob", 1), {"score": 1, "my_vote": 1})
        self.assertEqual(self.vote("questions", question, "bob", -1), {"score": -1, "my_vote": -1})
        self.assertEqual(self.vote("questions", question, "cat", 1), {"score": 0, "my_vote": 1})
        self.assertEqual(self.vote("questions", question, "bob", 0), {"score": 1, "my_vote": 0})
        self.assertEqual(self.vote("questions", question, "bob", 0), {"score": 1, "my_vote": 0})
        self.assertEqual(self.call(200, "GET", f"/questions/{question}")["score"], 1)

    def test_example_3_answers_by_score(self):
        question = self.ask()
        first, second, third = (self.answer(question, body=text) for text in "xyz")
        self.vote("answers", third, "cat", 1)
        self.vote("answers", first, "cat", -1)
        items = self.call(200, "GET", f"/questions/{question}/answers")["items"]
        self.assertEqual([item["id"] for item in items], [third, second, first])
        self.assertEqual(items[0], {"id": third, "question_id": question, "author": "bob",
                                    "body": "z", "score": 1, "accepted": False})
        self.assertEqual(self.call(200, "GET", f"/questions/{question}")["answer_count"], 3)

    def test_example_4_pages(self):
        a, b, c = (self.ask(title=t) for t in "abc")
        self.vote("questions", a, "bob", 1)
        page = self.call(200, "GET", "/questions?sort=score&limit=2")
        self.assertEqual([q["id"] for q in page["items"]], [a, c])
        rest = self.call(200, "GET", "/questions?sort=score&limit=2&cursor="
                         + quote(page["next_cursor"]))
        self.assertEqual([q["id"] for q in rest["items"]], [b])
        self.assertIsNone(rest["next_cursor"])


class ListingTests(ServiceCase):
    def test_empty_listing(self):
        self.assertEqual(self.call(200, "GET", "/questions"), {"items": [], "next_cursor": None})
        self.assertEqual(self.call(200, "GET", f"/questions/{self.ask()}/answers"), {"items": []})

    def test_ties_newest_first_for_questions_oldest_first_for_answers(self):
        a, b = self.ask(), self.ask()
        self.assertEqual(self.ids("/questions?sort=score"), [b, a])
        self.assertEqual(self.ids("/questions"), [b, a])
        x, y = self.answer(a), self.answer(a)
        self.assertEqual(self.ids(f"/questions/{a}/answers"), [x, y])

    def test_answers_never_appear_among_questions(self):
        question = self.ask()
        self.answer(question)
        self.assertEqual(self.ids("/questions"), [question])
        self.assertEqual(self.ids("/questions?sort=score"), [question])

    def test_exact_page_has_no_next_cursor(self):
        self.ask(), self.ask()
        self.assertIsNone(self.call(200, "GET", "/questions?limit=2")["next_cursor"])
        self.assertIsNotNone(self.call(200, "GET", "/questions?limit=1")["next_cursor"])

    def test_default_and_maximum_limit(self):
        for _ in range(MAX_LIMIT + 1):
            self.ask()
        self.assertEqual(len(self.ids("/questions")), DEFAULT_LIMIT)
        self.assertEqual(len(self.ids(f"/questions?limit={MAX_LIMIT}")), MAX_LIMIT)

    def test_new_question_does_not_shift_the_next_page(self):
        ids = [self.ask() for _ in range(4)]
        page = self.call(200, "GET", "/questions?limit=2")
        self.ask()
        self.assertEqual(self.ids(f"/questions?limit=2&cursor={page['next_cursor']}"),
                         [ids[1], ids[0]])

    def test_negative_scores_page_correctly(self):
        ids = [self.ask() for _ in range(3)]
        for question in ids:
            self.vote("questions", question, "bob", -1)
        page = self.call(200, "GET", "/questions?sort=score&limit=1")
        self.assertEqual(self.ids(f"/questions?sort=score&cursor={page['next_cursor']}"),
                         [ids[1], ids[0]])

    def test_pages_cross_from_a_tie_into_lower_scores(self):
        ids = [self.ask(tags=["t"]) for _ in range(9)]
        for question in ids[::3]:
            self.vote("questions", question, "bob", -1)
        self.vote("questions", ids[4], "bob", 1)
        expected = [ids[n] for n in (4, 8, 7, 5, 2, 1, 6, 3, 0)]
        for query in ("sort=score", "sort=score&tag=t"):
            for limit in range(1, 11):
                found, cursor = [], ""
                while cursor is not None:
                    page = self.call(200, "GET", f"/questions?{query}&limit={limit}{cursor}")
                    found.append([q["id"] for q in page["items"]])
                    self.assertLessEqual(len(found), len(ids))  # a stuck cursor must not hang
                    after = page["next_cursor"]
                    cursor = None if after is None else "&cursor=" + quote(after)
                self.assertEqual(sum(found, []), expected)
                self.assertTrue(all(len(items) == limit for items in found[:-1]))

    def test_tag_filter(self):
        a = self.ask(tags=["SQL"])
        self.ask(tags=["sqlite"])
        c = self.ask(tags=["sql", " Sql ", "db"])
        self.assertEqual(self.ids("/questions?tag=sql"), [c, a])
        self.assertEqual(self.ids("/questions?tag=SQL&sort=score"), [c, a])
        self.assertEqual(self.ids("/questions?tag=none"), [])
        self.assertEqual(self.call(200, "GET", f"/questions/{c}")["tags"], ["db", "sql"])
        d = self.ask(tags=["c++", "été"])
        self.assertEqual(self.ids("/questions?tag=" + quote("c++")), [d])
        self.assertEqual(self.ids("/questions?tag=" + quote("été")), [d])

    def test_bad_query_values(self):
        self.ask(), self.ask()
        by_new = self.call(200, "GET", "/questions?limit=1")["next_cursor"]
        for query in ("limit=0", f"limit={MAX_LIMIT + 1}", "limit=-1", "limit=x", "limit=",
                      "limit=" + quote("٣"), "limit=1&limit=2", "sort=old", "tag=", "tag=%20",
                      "cursor=", "cursor=zzz", f"sort=score&cursor={by_new}"):
            with self.subTest(query):
                self.call(400, "GET", "/questions?" + query)


class VoteTests(ServiceCase):
    def test_flip_moves_the_score_by_two(self):
        answer = self.answer(self.ask())
        self.vote("answers", answer, "cat", -1)
        self.assertEqual(self.vote("answers", answer, "cat", 1)["score"], 1)

    def test_no_vote_on_own_post(self):
        question = self.ask("ann")
        answer = self.answer(question, "bob")
        for value in (1, 0, -1):
            self.call(403, "PUT", f"/questions/{question}/vote", {"value": value}, "ann")
        self.call(403, "PUT", f"/answers/{answer}/vote", {"value": 1}, "bob")
        self.assertEqual(self.vote("answers", answer, "ann", 1)["score"], 1)

    def test_bad_values(self):
        question = self.ask()
        for value in (2, -2, True, False, 1.0, "1", None, [1]):
            with self.subTest(value=value):
                self.call(400, "PUT", f"/questions/{question}/vote", {"value": value}, "bob")
        self.call(400, "PUT", f"/questions/{question}/vote", {}, "bob")
        self.assertEqual(self.call(200, "GET", f"/questions/{question}")["score"], 0)

    def test_question_and_answer_votes_do_not_mix(self):
        question = self.ask()
        answer = self.answer(question)
        self.vote("answers", answer, "cat", 1)
        self.vote("questions", question, "cat", -1)
        self.assertEqual(self.call(200, "GET", f"/questions/{question}")["score"], -1)
        self.assertEqual(
            self.call(200, "GET", f"/questions/{question}/answers")["items"][0]["score"], 1)

    def test_id_of_the_other_kind_is_not_found(self):
        question = self.ask()
        self.call(404, "PUT", f"/answers/{question}/vote", {"value": 1}, "cat")
        last = [self.answer(question) for _ in range(3)][-1]
        self.call(404, "PUT", f"/questions/{last}/vote", {"value": 1}, "cat")
        self.call(404, "GET", f"/questions/{last}")
        self.call(404, "POST", f"/questions/{last}/answers", {"body": "x"}, "cat")

    def test_many_threads(self):
        question = self.ask()
        failures = []

        def work(number):
            for value in (1, -1, 1):
                got = self.service.handle("PUT", f"/questions/{question}/vote", {"value": value},
                                          f"user{number}")
                if got.status != 200:
                    failures.append(got)

        threads = [threading.Thread(target=work, args=(n,)) for n in range(30)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        self.assertEqual(failures, [])
        self.assertEqual(self.call(200, "GET", f"/questions/{question}")["score"], 30)


class ErrorTests(ServiceCase):
    def test_unknown_ids_and_paths(self):
        question = self.ask()
        for number in ("0", "-1", "999", "x", "1.0", f"0{question}", "٣", "9" * 18, "9" * 30,
                       "9" * 5000):
            with self.subTest(number=number[:40]):
                self.call(404, "GET", f"/questions/{number}")
                self.call(404, "GET", f"/questions/{number}/answers")
                self.call(404, "POST", f"/questions/{number}/answers", {"body": "x"}, "bob")
                self.call(404, "PUT", f"/questions/{number}/vote", {"value": 1}, "bob")
                self.call(404, "PUT", f"/answers/{number}/vote", {"value": 1}, "bob")
        for path in ("", "/", "/nope", "/questions/", f"/questions/{question}/", "/questions\n"):
            self.call(404, "GET", path)

    def test_wrong_method_names_the_allowed_ones(self):
        response = self.service.handle("DELETE", "/questions")
        self.assertEqual(response.status, 405)
        self.assertEqual(response.headers["Allow"], "GET, POST")
        self.call(405, "POST", f"/questions/{self.ask()}/vote", {"value": 1}, "bob")

    def test_writes_need_a_user(self):
        question = self.ask()
        for user in (None, "", "  ", "u" * (MAX_USER_CHARS + 1)):
            self.call(401, "POST", "/questions", {"title": "T", "body": "B"}, user)
            self.call(401, "POST", f"/questions/{question}/answers", {"body": "B"}, user)
            self.call(401, "PUT", f"/questions/{question}/vote", {"value": 1}, user)
        self.ask("u" * MAX_USER_CHARS)

    def test_check_order(self):
        self.call(401, "POST", "/questions", None, None)                       # user, then body
        self.call(400, "PUT", "/questions/999/vote", {"value": 5}, "bob")      # body, then post

    def test_question_validation(self):
        good = {"title": "T", "body": "B"}
        bad = [None, [], "text", {}, {"title": "T"}, {"body": "B"},
               {**good, "title": "  "}, {**good, "title": 5}, {**good, "body": ""},
               {**good, "title": "t" * (MAX_TITLE_CHARS + 1)},
               {**good, "body": "b" * (MAX_TEXT_CHARS + 1)},
               {**good, "title": "\ud800"}, {**good, "tags": "sql"}, {**good, "tags": None},
               {**good, "tags": [1]}, {**good, "tags": [" "]},
               {**good, "tags": ["t" * (MAX_TAG_CHARS + 1)]},
               {**good, "tags": [str(n) for n in range(MAX_TAGS + 1)]}]
        for body in bad:
            with self.subTest(body=str(body)[:60].encode("ascii", "replace")):
                self.call(400, "POST", "/questions", body, "ann")
        self.assertEqual(self.ids("/questions"), [])
        self.ask(title="t" * MAX_TITLE_CHARS, body="b" * MAX_TEXT_CHARS,
                 tags=[str(n) * MAX_TAG_CHARS for n in range(MAX_TAGS)])

    def test_title_is_trimmed_and_body_is_kept(self):
        question = self.call(200, "GET", f"/questions/{self.ask(title=' T ', body=' B ')}")
        self.assertEqual((question["title"], question["body"]), ("T", " B "))

    def test_title_length_is_checked_after_trimming(self):
        title = "é" * MAX_TITLE_CHARS
        question = self.ask(title=f"  {title}\n")
        self.assertEqual(self.call(200, "GET", f"/questions/{question}")["title"], title)
        self.call(400, "POST", "/questions", {"title": f" {title}x ", "body": "B"}, "ann")

    def test_query_text_is_only_data(self):
        text = "'); DROP TABLE votes; --"
        question = self.ask(user=text, title=text, body=text, tags=[text])
        self.assertEqual(self.ids("/questions?tag=" + quote(text)), [question])
        self.vote("questions", question, "bob", 1)


class AcceptTests(ServiceCase):
    def accept(self, status, question, answer, user="ann"):
        return self.call(status, "PUT", f"/questions/{question}/accepted-answer",
                         {"answer_id": answer}, user)

    def test_accepted_answer_comes_first(self):
        question = self.ask()
        low, high = self.answer(question), self.answer(question)
        self.vote("answers", high, "cat", 1)
        self.assertEqual(self.accept(200, question, low)["accepted_answer_id"], low)
        items = self.call(200, "GET", f"/questions/{question}/answers")["items"]
        self.assertEqual([(i["id"], i["accepted"]) for i in items], [(low, True), (high, False)])
        self.accept(200, question, high)
        self.assertEqual(self.ids(f"/questions/{question}/answers"), [high, low])
        self.accept(200, question, low)
        self.assertIsNone(self.accept(200, question, None)["accepted_answer_id"])
        self.assertEqual(self.ids(f"/questions/{question}/answers"), [high, low])

    def test_rules(self):
        question, other = self.ask(), self.ask()
        answer, foreign = self.answer(question), self.answer(other)
        self.accept(403, question, answer, "bob")
        self.accept(404, 999, answer)
        for bad in (foreign, 999, 0, -1, True, "1", 10 ** 30):
            self.accept(400, question, bad)
        self.call(400, "PUT", f"/questions/{question}/accepted-answer", {}, "ann")
        self.assertIsNone(self.call(200, "GET", f"/questions/{question}")["accepted_answer_id"])


class RetryTests(ServiceCase):
    BODY = {"title": "T", "body": "B"}

    def test_same_key_creates_once(self):
        first = self.service.handle("POST", "/questions", self.BODY, "ann", "k1")
        self.vote("questions", first.body["id"], "bob", 1)
        again = self.service.handle("POST", "/questions", self.BODY, "ann", "k1")
        self.assertEqual(again, first)
        self.assertEqual(len(self.ids("/questions")), 1)

    def test_keys_belong_to_one_user_and_no_key_means_no_memory(self):
        self.call(201, "POST", "/questions", self.BODY, "ann", "k1")
        self.call(201, "POST", "/questions", self.BODY, "bob", "k1")
        self.call(201, "POST", "/questions", self.BODY, "ann", "k2")
        self.ask(), self.ask()
        self.assertEqual(len(self.ids("/questions")), 5)

    def test_same_key_with_another_request(self):
        question = self.call(201, "POST", "/questions", self.BODY, "ann", "k1")["id"]
        self.call(409, "POST", "/questions", {"title": "X", "body": "B"}, "ann", "k1")
        self.call(409, "POST", f"/questions/{question}/answers", {"body": "B"}, "ann", "k1")

    def test_answers_and_failed_requests(self):
        question = self.ask()
        path = f"/questions/{question}/answers"
        self.call(400, "POST", path, {"body": ""}, "bob", "k")
        first = self.call(201, "POST", path, {"body": "A"}, "bob", "k")
        self.assertEqual(self.call(201, "POST", path, {"body": "A"}, "bob", "k"), first)
        self.assertEqual(self.call(200, "GET", f"/questions/{question}")["answer_count"], 1)

    def test_bad_keys(self):
        for key in ("", " ", "k" * (MAX_KEY_CHARS + 1)):
            self.call(400, "POST", "/questions", self.BODY, "ann", key)
        self.call(201, "POST", "/questions", self.BODY, "ann", "k" * MAX_KEY_CHARS)


class WsgiTests(unittest.TestCase):
    def setUp(self):
        self.service = QAService()
        self.addCleanup(self.service.close)
        self.app = make_wsgi_app(self.service)

    def http(self, method, path, raw=b"", query="", **environ):
        environ = {"REQUEST_METHOD": method, "PATH_INFO": path, "QUERY_STRING": query,
                   "CONTENT_LENGTH": str(len(raw)), "wsgi.input": io.BytesIO(raw), **environ}
        setup_testing_defaults(environ)
        environ["wsgi.errors"] = io.StringIO()
        seen = {}

        def start_response(status, headers, exc_info=None):
            seen["status"], seen["headers"] = int(status.split()[0]), dict(headers)

        payload = b"".join(self.app(environ, start_response))
        self.assertEqual(seen["headers"]["Content-Length"], str(len(payload)))
        self.assertEqual(seen["headers"]["Content-Type"], "application/json")
        return seen["status"], seen["headers"], json.loads(payload)

    def test_round_trip(self):
        raw = json.dumps({"title": "Où?", "body": "B", "tags": ["été"]}).encode()
        status, headers, made = self.http("POST", "/questions", raw, HTTP_X_USER_ID="ann",
                                          HTTP_IDEMPOTENCY_KEY="k")
        self.assertEqual((status, made["title"]), (201, "Où?"))
        self.assertEqual(self.http("POST", "/questions", raw, HTTP_X_USER_ID="ann",
                                   HTTP_IDEMPOTENCY_KEY="k")[2], made)
        self.assertEqual(self.http("GET", headers["Location"])[2], made)
        listing = self.http("GET", "/questions", query="limit=5&tag=" + quote("été"))[2]
        self.assertEqual(listing, {"items": [made], "next_cursor": None})
        vote = self.http("PUT", headers["Location"] + "/vote", b'{"value": 1}',
                         HTTP_X_USER_ID="bob")
        self.assertEqual((vote[0], vote[2]), (200, {"score": 1, "my_vote": 1}))

    def test_bad_bodies(self):
        for raw in (b"", b"{", b"\xff", b"[" * 100_000, b"[]"):
            self.assertEqual(self.http("POST", "/questions", raw, HTTP_X_USER_ID="ann")[0], 400)
        self.assertEqual(self.http("POST", "/questions", b"{}", HTTP_X_USER_ID="ann",
                                   CONTENT_LENGTH="-1")[0], 400)

    def test_size_limit(self):
        good = b'{"title": "T", "body": "B"}'
        self.assertEqual(self.http("POST", "/questions", good.ljust(MAX_BODY_BYTES),
                                   HTTP_X_USER_ID="ann")[0], 201)
        for length in (str(MAX_BODY_BYTES + 1), "9" * 5000):
            self.assertEqual(self.http("POST", "/questions", b"", HTTP_X_USER_ID="ann",
                                       CONTENT_LENGTH=length)[0], 413)

    def test_errors_keep_status_and_headers(self):
        self.assertEqual(self.http("GET", "/nope")[0], 404)
        self.assertEqual(self.http("GET", "/questions/\xc3\xa9")[0], 404)
        self.assertEqual(self.http("POST", "/questions", b"{}")[0], 401)
        status, headers, _ = self.http("DELETE", "/questions")
        self.assertEqual((status, headers["Allow"]), (405, "GET, POST"))

    def test_unexpected_failure_hides_details(self):
        class Broken:
            def handle(self, *args, **kwargs):
                raise RuntimeError("secret detail")

        self.app = make_wsgi_app(Broken())
        status, _, body = self.http("GET", "/questions")
        self.assertEqual(status, 500)
        self.assertNotIn("secret", json.dumps(body))


class BruteForce:
    """Plain lists that recount every score from the vote log on each read."""

    def __init__(self):
        self.questions, self.answers, self.log = [], [], []

    def score(self, kind, post):
        latest = {}
        for k, p, user, value in self.log:
            if (k, p) == (kind, post):
                latest[user] = value
        return sum(latest.values())

    def listing(self, sort, tag):
        rows = [q for q in self.questions if tag is None or tag in q["tags"]]
        rows.sort(key=lambda q: q["id"], reverse=True)
        if sort == "score":
            rows.sort(key=lambda q: -self.score("questions", q["id"]))
        return [(q["id"], self.score("questions", q["id"]),
                 sum(a["question"] == q["id"] for a in self.answers)) for q in rows]

    def answers_of(self, question, accepted):
        rows = [a["id"] for a in self.answers if a["question"] == question]
        return sorted(rows, key=lambda a: (a != accepted, -self.score("answers", a), a))


class RandomTests(ServiceCase):
    def pages(self, query, limit):
        items, cursor = [], None
        while True:
            suffix = f"&cursor={quote(cursor)}" if cursor else ""
            page = self.call(200, "GET", f"/questions?{query}&limit={limit}{suffix}")
            self.assertLessEqual(len(page["items"]), limit)
            self.assertLess(len(items), 200)  # a stuck cursor must not hang the test
            items += [(q["id"], q["score"], q["answer_count"]) for q in page["items"]]
            cursor = page["next_cursor"]
            if cursor is None:
                return items

    def test_against_brute_force(self):
        rng = random.Random(8)
        users = [f"u{n}" for n in range(6)]
        for _ in range(12):
            self.service = QAService()
            self.addCleanup(self.service.close)
            model, accepted = BruteForce(), {}
            for _ in range(120):
                user, roll = rng.choice(users), rng.random()
                if roll < 0.15 or not model.questions:
                    tags = rng.sample(["a", "b", "c"], rng.randint(0, 2))
                    model.questions.append(
                        {"id": self.ask(user, tags=tags), "author": user, "tags": tags})
                elif roll < 0.35:
                    question = rng.choice(model.questions)["id"]
                    model.answers.append({"id": self.answer(question, user), "author": user,
                                          "question": question})
                elif roll < 0.42 and model.answers:
                    answer = rng.choice(model.answers)
                    owner = next(q["author"] for q in model.questions
                                 if q["id"] == answer["question"])
                    self.call(200, "PUT", f"/questions/{answer['question']}/accepted-answer",
                              {"answer_id": answer["id"]}, owner)
                    accepted[answer["question"]] = answer["id"]
                else:
                    kind = "answers" if model.answers and rng.random() < 0.5 else "questions"
                    post = rng.choice(getattr(model, kind))
                    value = rng.choice((-1, 0, 1))
                    target = f"/{kind}/{post['id']}/vote"
                    if post["author"] == user:
                        self.call(403, "PUT", target, {"value": value}, user)
                    else:
                        model.log.append((kind, post["id"], user, value))
                        self.assertEqual(self.vote(kind, post["id"], user, value),
                                         {"score": model.score(kind, post["id"]),
                                          "my_vote": value})
            for sort in ("newest", "score"):
                for tag in (None, "a", "b"):
                    query = f"sort={sort}" + (f"&tag={tag}" if tag else "")
                    for limit in (1, 3, 100):
                        self.assertEqual(self.pages(query, limit), model.listing(sort, tag))
            for question in model.questions:
                number = question["id"]
                self.assertEqual(self.ids(f"/questions/{number}/answers"),
                                 model.answers_of(number, accepted.get(number)))


if __name__ == "__main__":
    unittest.main()
