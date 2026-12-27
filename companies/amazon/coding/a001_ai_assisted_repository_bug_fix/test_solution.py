"""Tests for a001. Everything here goes through the public names in question.md."""
import random
import unittest
from fractions import Fraction

from solution import (
    BlogService, CarRentalService, IssueTracker, LoanService, Movie, NotificationService,
    PasswordResetService, PostGuard, RateLimiter, ReviewService, WatchListService,
    find_banned_words, is_returnable, recommend_movies, return_risk_score, route_return,
    search_movies,
)


class LoanTests(unittest.TestCase):
    def setUp(self):
        self.app = LoanService({"ana": 100, "bo": 100, "cy": 40})

    # The first six tests mirror the six checks of the source's loan example.
    def test_create_loan(self):
        reply = self.app.create_loan("ana", 60)
        self.assertEqual(reply.status, 201)
        self.assertEqual(reply.body["loan"], {"id": 1, "borrower": "ana", "lender": None,
                                              "amount": 60, "status": "open"})

    def test_view_existing_loans(self):
        self.app.create_loan("ana", 60)
        self.app.create_loan("bo", 10)
        self.app.create_loan("ana", 5)
        reply = self.app.list_loans("ana")
        self.assertEqual((reply.status, [x["id"] for x in reply.body["loans"]]), (200, [1, 3]))
        self.assertEqual(self.app.list_loans("cy").body["loans"], [])

    def test_fund_moves_money_and_equal_balance_is_enough(self):
        self.app.create_loan("ana", 100)
        reply = self.app.fund_loan("bo", 1)
        self.assertEqual((reply.status, reply.body["loan"]["status"]), (200, "funded"))
        self.assertEqual((self.app.balance("ana"), self.app.balance("bo")), (200, 0))
        self.assertEqual([x["id"] for x in self.app.list_loans("bo").body["loans"]], [1])

    def test_fund_with_insufficient_balance(self):
        self.app.create_loan("ana", 41)
        self.assertEqual(self.app.fund_loan("cy", 1).status, 400)
        self.assertEqual((self.app.balance("ana"), self.app.balance("cy")), (100, 40))
        self.assertEqual(self.app.list_loans("ana").body["loans"][0]["status"], "open")

    def test_repay_loan(self):
        self.app.create_loan("cy", 50)
        self.app.fund_loan("ana", 1)
        reply = self.app.repay_loan("cy", 1)
        self.assertEqual((reply.status, reply.body["loan"]["status"]), (200, "repaid"))
        self.assertEqual((self.app.balance("ana"), self.app.balance("cy")), (100, 40))

    def test_repay_loan_with_insufficient_balance(self):
        self.app.create_loan("cy", 50)
        self.app.fund_loan("ana", 1)      # cy has 90
        self.app.create_loan("bo", 41)
        self.app.fund_loan("cy", 2)       # cy has 49, one short of 50
        self.assertEqual(self.app.repay_loan("cy", 1).status, 400)
        self.assertEqual((self.app.balance("cy"), self.app.balance("ana")), (49, 50))
        self.assertEqual(self.app.list_loans("cy").body["loans"][0]["status"], "funded")

    def test_repay_with_exactly_enough(self):
        self.app.create_loan("cy", 50)
        self.app.fund_loan("ana", 1)
        self.app.create_loan("bo", 40)
        self.app.fund_loan("cy", 2)       # cy has exactly 50
        self.assertEqual(self.app.repay_loan("cy", 1).status, 200)
        self.assertEqual(self.app.balance("cy"), 0)

    def test_rejected_requests(self):
        for amount in (0, -1, True, 1.5, "5"):
            self.assertEqual(self.app.create_loan("ana", amount).status, 400)
        self.assertEqual(self.app.list_loans("ana").body["loans"], [])
        self.assertEqual(self.app.create_loan("nobody", 5).status, 404)
        self.assertEqual(self.app.list_loans("nobody").status, 404)
        self.app.create_loan("ana", 5)
        self.assertEqual(self.app.repay_loan("ana", 1).status, 409)
        self.assertEqual(self.app.fund_loan("ana", 1).status, 403)
        for bad_id in (0, -1, 2, True):
            self.assertEqual(self.app.fund_loan("bo", bad_id).status, 404)
            self.assertEqual(self.app.repay_loan("ana", bad_id).status, 404)
        self.app.fund_loan("bo", 1)
        self.assertEqual(self.app.fund_loan("bo", 1).status, 409)
        self.assertEqual(self.app.repay_loan("bo", 1).status, 403)
        self.app.repay_loan("ana", 1)
        self.assertEqual(self.app.repay_loan("ana", 1).status, 409)

    def test_bad_setup(self):
        for amount in (-1, 1.5, True):
            with self.assertRaises(ValueError):
                LoanService({"ana": amount})
        with self.assertRaises(ValueError):
            self.app.balance("nobody")

    def test_response_is_a_copy(self):
        self.app.create_loan("ana", 5).body["loan"]["amount"] = 999
        self.assertEqual(self.app.list_loans("ana").body["loans"][0]["amount"], 5)

    def test_random_against_replay(self):
        """Balances are recomputed from the whole event history after each call."""
        rng = random.Random(1)
        for _ in range(60):
            start = {u: rng.randint(0, 20) for u in "abc"}
            app, loans, events = LoanService(start), [], []

            def replayed(user):
                total = start[user]
                for payer, payee, amount in events:
                    total += amount * ((payee == user) - (payer == user))
                return total

            for _ in range(40):
                user, action = rng.choice("abc"), rng.choice(["create", "fund", "repay"])
                if action == "create":
                    amount = rng.randint(1, 15)
                    self.assertEqual(app.create_loan(user, amount).status, 201)
                    loans.append([user, None, amount, "open"])
                else:
                    number = rng.randint(1, len(loans) + 1)
                    loan = loans[number - 1] if number <= len(loans) else None
                    if loan is None:
                        expected = 404
                    elif (user == loan[0]) == (action == "fund"):
                        expected = 403
                    elif loan[3] != ("open" if action == "fund" else "funded"):
                        expected = 409
                    else:
                        expected = 400 if replayed(user) < loan[2] else 200
                    call = app.fund_loan if action == "fund" else app.repay_loan
                    self.assertEqual(call(user, number).status, expected)
                    if expected == 200 and action == "fund":
                        events.append((user, loan[0], loan[2]))
                        loan[1], loan[3] = user, "funded"
                    elif expected == 200:
                        events.append((user, loan[1], loan[2]))
                        loan[3] = "repaid"
                for name in "abc":
                    self.assertEqual(app.balance(name), replayed(name))
                    mine = [i for i, x in enumerate(loans, 1) if name in x[:2]]
                    self.assertEqual([x["id"] for x in app.list_loans(name).body["loans"]], mine)


class PasswordResetTests(unittest.TestCase):
    def setUp(self):
        self.now = 1000.0
        self.codes = iter([123456, 654321])
        self.app = PasswordResetService({"ana": "old"}, clock=lambda: self.now,
                                        randint=lambda low, high: next(self.codes))

    def test_code_is_valid_through_second_30(self):
        self.assertEqual(self.app.request_code("ana"), (201, {"code": "123456"}))
        self.now = 1030.0
        self.assertEqual(self.app.verify_code("ana", "123456").status, 200)
        self.now = 1030.5
        self.assertEqual(self.app.verify_code("ana", "123456").status, 400)
        self.assertEqual(self.app.reset_password("ana", "123456", "new").status, 400)
        self.assertTrue(self.app.check_password("ana", "old"))

    def test_new_password_is_saved_and_code_is_used_up(self):
        self.app.request_code("ana")
        self.assertEqual(self.app.reset_password("ana", "123456", "new").status, 200)
        self.assertTrue(self.app.check_password("ana", "new"))
        self.assertFalse(self.app.check_password("ana", "old"))
        self.assertEqual(self.app.reset_password("ana", "123456", "again").status, 400)

    def test_new_code_replaces_old_one(self):
        self.app.request_code("ana")
        self.app.request_code("ana")
        self.assertEqual(self.app.verify_code("ana", "123456").status, 400)
        self.assertEqual(self.app.verify_code("ana", "654321").status, 200)

    def test_rejections(self):
        self.assertEqual(self.app.request_code("bo").status, 404)
        self.assertEqual(self.app.verify_code("bo", "1").status, 404)
        self.assertEqual(self.app.verify_code("ana", "123456").status, 400)
        self.app.request_code("ana")
        for code in ("000000", 123456, None):
            self.assertEqual(self.app.verify_code("ana", code).status, 400)
        self.assertEqual(self.app.reset_password("ana", "123456", " ").status, 400)
        self.assertEqual(self.app.verify_code("ana", "123456").status, 200)
        self.assertFalse(self.app.check_password("bo", "old"))

    def test_code_range(self):
        asked = []
        app = PasswordResetService({"ana": "old"}, clock=lambda: 0.0,
                                   randint=lambda low, high: asked.append((low, high)) or high)
        self.assertEqual(app.request_code("ana").body["code"], "999999")
        self.assertEqual(asked, [(100000, 999999)])

    def test_default_code_has_six_ascii_digits(self):
        code = PasswordResetService({"ana": "old"}).request_code("ana").body["code"]
        self.assertEqual(len(code), 6)
        self.assertTrue(set(code) <= set("0123456789"))


class ThrottleTests(unittest.TestCase):
    def test_edge_of_the_period(self):
        limiter = RateLimiter(2, 10)
        self.assertEqual([limiter.allow("a", t) for t in (0, 1, 9, 10, 10, 11)],
                         [True, True, False, True, False, True])
        self.assertTrue(limiter.allow("b", 11))

    def test_validation(self):
        for limit, window in ((0, 1), (-1, 1), (True, 1), (1, 0), (1, -1), (1, float("nan"))):
            with self.assertRaises(ValueError):
                RateLimiter(limit, window)
        limiter = RateLimiter(1, 1)
        limiter.allow("a", 5)
        with self.assertRaises(ValueError):
            limiter.allow("b", 4)
        with self.assertRaises(ValueError):
            limiter.allow("a", float("nan"))

    def test_random_against_full_history(self):
        rng = random.Random(2)
        for _ in range(100):
            limit, window = rng.randint(1, 4), rng.randint(1, 8)
            limiter, accepted, now = RateLimiter(limit, window), [], 0
            for _ in range(60):
                now += rng.randint(0, 3)
                user = rng.choice("ab")
                expected = sum(u == user and now - t < window for u, t in accepted) < limit
                self.assertEqual(limiter.allow(user, now), expected)
                if expected:
                    accepted.append((user, now))

    def test_guard(self):
        guard = PostGuard(2, 10, ["spam"], ["mal"])
        self.assertEqual(guard.submit("mal", "hello", 0).status, 403)
        self.assertEqual(guard.submit("ana", "hello", 0).status, 201)
        reply = guard.submit("ana", "SPAM, spam!", 1)
        self.assertEqual((reply.status, reply.body["words"]), (403, ["spam"]))
        self.assertEqual(guard.submit("ana", "hello", 2).status, 429)
        self.assertEqual(guard.submit("ana", "spam", 2).status, 429)
        self.assertEqual(guard.submit("ana", "spammer", 10).status, 201)
        with self.assertRaises(ValueError):
            PostGuard(1, 1, [""], [])

    def test_banned_words(self):
        self.assertEqual(find_banned_words("Ugly, bad... BAD", ["bad", "UGLY", "x"]), ["bad", "ugly"])
        self.assertEqual(find_banned_words("badge", ["bad"]), [])
        self.assertEqual(find_banned_words("", ["bad"]), [])
        for entry in ("", "two words"):
            with self.assertRaises(ValueError):
                find_banned_words("text", [entry])

    def test_banned_words_with_accents(self):
        # The first letter grows a separate dot mark when its case is folded.
        dotted = "\u0130stanbul"
        self.assertEqual(len(find_banned_words("I love " + dotted, [dotted])), 1)
        joined, split = "caf\u00e9", "cafe\u0301"
        self.assertEqual(find_banned_words(split, [joined]), [joined])
        self.assertEqual(find_banned_words(joined, [split]), [joined])
        self.assertEqual(find_banned_words(split, ["cafe"]), [])


class ReturnRiskTests(unittest.TestCase):
    def test_every_boundary(self):
        self.assertEqual(return_risk_score(3, 499.99, 30), 0)
        self.assertEqual(return_risk_score(2.9, 499.99, 30), 40)
        self.assertEqual(return_risk_score(3, 500, 30), 35)
        self.assertEqual(return_risk_score(3, 499.99, 29), 25)
        self.assertEqual(return_risk_score(0, 500, 0), 100)

    def test_decision(self):
        self.assertTrue(is_returnable(1, 10, 400))
        self.assertFalse(is_returnable(5, 500, 29))  # exactly 60 points
        self.assertFalse(is_returnable(1, 10, 1))

    def test_validation(self):
        for args in ((-1, 1, 1), (5.1, 1, 1), (True, 1, 1), (float("nan"), 1, 1), (3, -1, 1),
                     (3, float("inf"), 1), (3, 1, -1), (3, 1, 1.5)):
            with self.assertRaises(ValueError):
                return_risk_score(*args)


class IssueTests(unittest.TestCase):
    def setUp(self):
        self.app = IssueTracker()
        self.app.create_issue({"title": "one"})
        self.app.create_issue({"title": "two", "description": "d"})

    def test_issue_is_saved_with_a_new_id(self):
        self.assertEqual(self.app.get_issue(1).body["issue"], {"id": 1, "title": "one", "description": ""})
        self.assertEqual(self.app.get_issue(2).body["issue"], {"id": 2, "title": "two", "description": "d"})
        self.assertEqual(self.app.create_issue({"title": "three"}).status, 201)
        for bad in (0, -1, 4, True):
            self.assertEqual(self.app.get_issue(bad).status, 404)

    def test_issue_validation(self):
        for payload in ({}, {"title": " "}, {"title": 3}, {"title": "x", "description": 3}, None):
            self.assertEqual(self.app.create_issue(payload).status, 400)
        self.assertEqual(self.app.get_issue(3).status, 404)

    def test_comment_is_saved_and_linked(self):
        self.assertEqual(self.app.create_comment("ana", 2, "hi").status, 201)
        self.assertEqual([c["text"] for c in self.app.list_comments(2).body["comments"]], ["hi"])
        self.assertEqual(self.app.list_comments(1), (200, {"comments": []}))
        self.assertEqual(self.app.update_comment("ana", 1, "bye").status, 200)
        self.assertEqual([c["text"] for c in self.app.list_comments(2).body["comments"]], ["bye"])

    def test_comment_rejections(self):
        self.assertEqual(self.app.create_comment(None, 1, "x").status, 401)
        self.assertEqual(self.app.create_comment("ana", 9, "x").status, 404)
        self.assertEqual(self.app.create_comment("ana", 1, "").status, 400)
        self.app.create_comment("ana", 1, "mine")
        self.assertEqual(self.app.update_comment(None, 1, "x").status, 401)
        self.assertEqual(self.app.update_comment("bo", 1, "x").status, 403)
        self.assertEqual(self.app.update_comment("ana", 2, "x").status, 404)
        self.assertEqual(self.app.update_comment("ana", 1, " ").status, 400)
        self.assertEqual(self.app.list_comments(1).body["comments"][0]["text"], "mine")
        self.assertEqual(self.app.list_comments(9).status, 404)


class ReviewTests(unittest.TestCase):
    def setUp(self):
        self.app = ReviewService(["awful", "trash"])

    def test_three_strikes_through_both_paths(self):
        self.assertEqual(self.app.add_review("ana", "nice").status, 201)
        first = self.app.add_review("ana", "Trash and awful trash")
        self.assertEqual((first.status, first.body["words"]), (403, ["awful", "trash"]))
        self.assertEqual(self.app.edit_review("ana", 1, "awful").status, 403)
        self.assertEqual(self.app.moderation_record("ana"),
                         {"violationCount": 2, "violatedWords": ["awful", "trash", "awful"],
                          "isFlagged": False})
        self.assertEqual(self.app.edit_review("ana", 1, "still nice").status, 200)
        self.assertEqual(self.app.add_review("ana", "trash").status, 403)
        self.assertTrue(self.app.moderation_record("ana")["isFlagged"])
        self.assertEqual(self.app.add_review("ana", "clean").status, 403)
        self.assertEqual(self.app.edit_review("ana", 1, "clean").status, 403)
        self.assertEqual(self.app.add_review("ana", "trash").status, 403)
        self.assertEqual(self.app.moderation_record("ana")["violationCount"], 3)
        self.assertEqual(self.app.get_review(1).body["review"]["text"], "still nice")
        self.assertEqual(self.app.get_review(2).status, 404)
        self.assertEqual(self.app.add_review("bo", "clean").status, 201)

    def test_rejections(self):
        self.app.add_review("ana", "nice")
        self.assertEqual(self.app.edit_review("bo", 1, "trash").status, 403)
        self.assertEqual(self.app.moderation_record("bo"),
                         {"violationCount": 0, "violatedWords": [], "isFlagged": False})
        self.assertEqual(self.app.edit_review("ana", 0, "x").status, 404)
        self.assertEqual(self.app.add_review("ana", "").status, 400)
        for nobody in (None, ""):
            self.assertEqual(self.app.add_review(nobody, "trash").status, 401)
            self.assertEqual(self.app.edit_review(nobody, 9, "x").status, 401)
        self.assertEqual(self.app.moderation_record("")["violationCount"], 0)


class WatchListTests(unittest.TestCase):
    def setUp(self):
        self.app = WatchListService([1, 2, 3])
        self.app.create_list("weekend")

    def test_bulk_add_then_remove(self):
        self.assertEqual(self.app.add_movies(1, [1, 2, 3]).status, 201)
        self.assertEqual(self.app.remove_movie(1, 2).status, 200)
        self.assertEqual(self.app.get_list(1).body["list"],
                         {"id": 1, "name": "weekend", "movies": [1, 3]})
        self.assertEqual(self.app.remove_movie(1, 2).status, 404)

    def test_missing_list(self):
        for reply in (self.app.add_movies(9, [1]), self.app.remove_movie(9, 1), self.app.get_list(9),
                      self.app.rename_list(9, "x"), self.app.delete_list(9), self.app.get_list(True)):
            self.assertEqual(reply.status, 404)

    def test_rejected_bulk_add_changes_nothing(self):
        self.app.add_movies(1, [1])
        self.assertEqual(self.app.add_movies(1, [1]).status, 409)
        self.assertEqual(self.app.add_movies(1, [2, 1]).status, 409)
        self.assertEqual(self.app.add_movies(1, [2, 2]).status, 409)
        self.assertEqual(self.app.add_movies(1, [2, 7]).status, 404)
        self.assertEqual(self.app.add_movies(1, []).status, 400)
        self.assertEqual(self.app.get_list(1).body["list"]["movies"], [1])

    def test_rename_delete_and_fresh_ids(self):
        self.assertEqual(self.app.rename_list(1, "later").status, 200)
        self.assertEqual(self.app.rename_list(1, "").status, 400)
        self.assertEqual(self.app.get_list(1).body["list"]["name"], "later")
        self.assertEqual(self.app.delete_list(1).status, 200)
        self.assertEqual(self.app.get_list(1).status, 404)
        self.assertEqual(self.app.create_list("new").body["list"]["id"], 2)
        self.assertEqual(self.app.create_list(" ").status, 400)


def slow_recommend(movies, ratings, watched):
    """Pick the best remaining movie again and again, straight from the written rules."""
    seen = [m for m in movies if m.id in ratings or m.id in watched]
    low = [m for m in seen if m.id in ratings and ratings[m.id] <= 5]
    good = [m for m in seen if m not in low]

    def score(movie):
        value = Fraction(str(movie.average_rating))
        if any(g in other.genres for other in good for g in movie.genres):
            value = value * 12 / 10
        if low and not any(g in other.genres for other in low for g in movie.genres):
            value = value * 12 / 10
        return value

    left = [m for m in movies if m not in seen and m.average_rating >= 7]
    result = []
    while left and len(result) < 10:
        best = left[0]
        for m in left[1:]:
            if (score(m), m.average_rating, -m.id) > (score(best), best.average_rating, -best.id):
                best = m
        result.append(best.id)
        left.remove(best)
    return result


class RecommendationTests(unittest.TestCase):
    def test_high_rating_prefers_similar_genres(self):
        movies = [Movie(1, "a", ("scifi",), 8.0), Movie(2, "b", ("scifi",), 7.0),
                  Movie(3, "c", ("drama",), 8.0), Movie(4, "d", ("scifi",), 6.9)]
        self.assertEqual(recommend_movies(movies, {1: 9}, [1]), [2, 3])  # 8.4 beats 8.0

    def test_rating_of_five_prefers_other_genres(self):
        movies = [Movie(1, "a", ("scifi",), 8.0), Movie(2, "b", ("scifi",), 8.0),
                  Movie(3, "c", ("drama",), 7.0)]
        self.assertEqual(recommend_movies(movies, {1: 5}, [1]), [3, 2])
        self.assertEqual(recommend_movies(movies, {1: 5.5}, [1]), [2, 3])

    def test_watched_without_rating_prefers_similar_genres(self):
        movies = [Movie(1, "a", ("scifi",), 5.0), Movie(2, "b", ("scifi",), 7.0),
                  Movie(3, "c", ("drama",), 8.0)]
        self.assertEqual(recommend_movies(movies, {}, [1]), [2, 3])
        self.assertEqual(recommend_movies(movies, {}, []), [3, 2])

    def test_ties_and_limit(self):
        # 7.5 with the boost equals 9.0 without it, so the higher average comes first.
        movies = [Movie(1, "a", ("x",), 1.0), Movie(2, "b", ("x",), 7.5), Movie(3, "c", ("y",), 9.0)]
        self.assertEqual(recommend_movies(movies, {1: 6}, []), [3, 2])
        # 8.3 * 1.2 is exactly 9.96, but binary floating point can land just above it.
        movies = [Movie(1, "a", ("x",), 1.0), Movie(2, "b", ("x",), 8.3), Movie(3, "c", ("y",), 9.96)]
        self.assertEqual(recommend_movies(movies, {1: 6}, []), [3, 2])
        many = [Movie(i, "m", (), 7.0) for i in range(12, 0, -1)]
        self.assertEqual(recommend_movies(many, {}, []), list(range(1, 11)))

    def test_validation(self):
        movies = [Movie(1, "a")]
        for ratings, watched in (({2: 5}, []), ({}, [2]), ({1: 11}, []), ({1: -1}, [])):
            with self.assertRaises(ValueError):
                recommend_movies(movies, ratings, watched)

    def test_random_against_brute_force(self):
        rng = random.Random(3)
        for _ in range(300):
            movies = [Movie(i, "m", tuple(rng.sample("wxyz", rng.randint(0, 2))),
                            rng.choice([6.9, 7.0, 7.5, 8.0, 9.0, 9.6]))
                      for i in range(1, rng.randint(2, 25))]
            ids = [m.id for m in movies]
            rated = rng.sample(ids, rng.randint(0, min(3, len(ids))))
            ratings = {i: rng.choice([1, 5, 5.1, 9]) for i in rated}
            watched = rng.sample(ids, rng.randint(0, min(3, len(ids))))
            self.assertEqual(recommend_movies(movies, ratings, watched),
                             slow_recommend(movies, ratings, watched))


class SearchTests(unittest.TestCase):
    def setUp(self):
        self.movies = [
            Movie(1, "the red door", stars=("Ann Lee",), popularity=5),
            Movie(2, "Red Sky", stars=("Bo Doe",), popularity=9),
            Movie(3, "Blue", stars=("Fred Ray",), popularity=5),
            Movie(4, "Red Secret", popularity=99, published=False),
            Movie(5, "Blue", stars=("Al Red", "Fred Ray"), popularity=5),
        ]

    def test_case_and_fields(self):
        self.assertEqual(search_movies(self.movies, "RED", "title"), [2, 1])
        self.assertEqual(search_movies(self.movies, "red", "stars"), [3, 5])
        self.assertEqual(search_movies(self.movies, " rEd "), [2, 3, 5, 1])
        self.assertEqual(search_movies(self.movies, "red fred"), [])

    def test_blank_and_bad_field(self):
        self.assertEqual(search_movies(self.movies, "  "), [])
        with self.assertRaises(ValueError):
            search_movies(self.movies, "red", "genre")

    def test_random_against_brute_force(self):
        rng = random.Random(4)

        def word(low, high):
            return "".join(rng.choice("aAbB") for _ in range(rng.randint(low, high)))

        def contains(text, query):
            text, query = text.lower(), query.lower()
            return any(text[i:i + len(query)] == query for i in range(len(text)))

        for _ in range(300):
            movies = [Movie(i, word(1, 4), stars=(word(1, 3), word(1, 3)), popularity=rng.randint(0, 2),
                            published=rng.random() < 0.8) for i in range(1, 12)]
            query, field = word(1, 2), rng.choice(["title", "stars", "all"])
            left = [m for m in movies if m.published
                    and (field != "stars" and contains(m.title, query)
                         or field != "title" and any(contains(s, query) for s in m.stars))]
            expected = []
            while left:
                best = min(left, key=lambda m: (100 - m.popularity, m.title.lower(), m.id))
                expected.append(best.id)
                left.remove(best)
            rng.shuffle(movies)
            self.assertEqual(search_movies(movies, query, field), expected)


class RoutingTests(unittest.TestCase):
    @staticmethod
    def request(days="30", price="99.99", condition='"new"', final_sale="false"):
        return ('{"days_since_delivery": %s, "price": %s, "condition": %s, "final_sale": %s}'
                % (days, price, condition, final_sale))

    def test_rules_and_boundaries(self):
        self.assertEqual(route_return(self.request()), "restock")
        self.assertEqual(route_return(self.request(days="31")), "deny")
        self.assertEqual(route_return(self.request(price="100")), "inspect")
        self.assertEqual(route_return(self.request(price="100", condition='"damaged"')), "recycle")
        self.assertEqual(route_return(self.request(condition='"damaged"', final_sale="true")), "deny")

    def test_bad_input(self):
        bad = ["", "[]", "{", "{}", "[" * 200000, self.request(days="-1"), self.request(days="true"),
               self.request(days='"3"'), self.request(price="NaN"), self.request(price="-1"),
               self.request(condition='"old"'), self.request(condition="[]"),
               self.request(final_sale="0")]
        for raw in bad:
            with self.assertRaises(ValueError):
                route_return(raw)


class NotificationTests(unittest.TestCase):
    def test_followers_hear_once_per_movie(self):
        app = NotificationService(["root"])
        self.assertEqual(app.follow("ana", "Kim").status, 201)
        self.assertEqual(app.follow("ana", "Kim").status, 200)
        app.follow("ana", "Lou")
        app.follow("bo", "Max")
        self.assertEqual(app.add_movie("root", "Dawn", ["Kim", "Lou", "Kim"]).body["notified"], 1)
        self.assertEqual(app.add_movie("root", "Dusk", ["Nia"]).body["notified"], 0)
        app.follow("bo", "Kim")
        self.assertEqual(app.add_movie("root", "Noon", ["Kim"]).body["notified"], 2)
        self.assertEqual(app.notifications("ana"), ["Dawn", "Noon"])
        self.assertEqual(app.notifications("bo"), ["Noon"])

    def test_rejections(self):
        app = NotificationService(["root"])
        app.follow("ana", "Kim")
        self.assertEqual(app.follow(None, "Kim").status, 401)
        self.assertEqual(app.follow("ana", "").status, 400)
        self.assertEqual(app.add_movie(None, "Dawn", ["Kim"]).status, 401)
        self.assertEqual(app.add_movie("ana", "Dawn", ["Kim"]).status, 403)
        self.assertEqual(app.add_movie("root", "", ["Kim"]).status, 400)
        self.assertEqual(app.notifications("ana"), [])


class BlogTests(unittest.TestCase):
    BODY = {"title": "string", "content": "string", "excerpt": "string", "category": "string",
            "tags": ["string"], "readTime": 5}

    def setUp(self):
        self.app = BlogService({"u1": "Ana", "u2": "Bo"})

    def test_source_request_body(self):
        reply = self.app.create_post({"X-User-Id": "u1"}, self.BODY)
        self.assertEqual(reply.status, 201)
        self.assertEqual(reply.body, {**self.BODY, "_id": "1", "author": {"_id": "u1", "name": "Ana"}})

    def test_saved_under_my_posts_only(self):
        self.app.create_post({"x-user-id": "u1"}, self.BODY)
        self.assertEqual([p["_id"] for p in self.app.my_posts({"X-User-Id": "u1"}).body["posts"]], ["1"])
        self.assertEqual(self.app.my_posts({"X-User-Id": "u2"}).body["posts"], [])

    def test_defaults(self):
        for words, minutes in ((1, 1), (200, 1), (201, 2)):
            content = " ".join(["w"] * words)
            post = self.app.create_post({"X-User-Id": "u1"},
                                        {"title": "t", "content": content, "category": "c"}).body
            self.assertEqual((post["excerpt"], post["tags"], post["readTime"]),
                             (content[:100], [], minutes))

    def test_body_that_is_not_an_object(self):
        for body in (None, [], "title", 3):
            self.assertEqual(self.app.create_post({"X-User-Id": "u1"}, body).status, 400)
            self.assertEqual(self.app.create_post({}, body).status, 401)

    def test_rejections(self):
        for headers in ({}, {"X-User-Id": "nobody"}):
            self.assertEqual(self.app.create_post(headers, self.BODY).status, 401)
            self.assertEqual(self.app.my_posts(headers).status, 401)
        for change in ({"title": ""}, {"content": None}, {"category": 3}, {"tags": "x"},
                       {"tags": [1]}, {"readTime": 0}, {"readTime": True}, {"excerpt": 1}):
            self.assertEqual(self.app.create_post({"X-User-Id": "u1"}, {**self.BODY, **change}).status, 400)
        self.assertEqual(self.app.my_posts({"X-User-Id": "u1"}).body["posts"], [])


class CarRentalTests(unittest.TestCase):
    def test_three_reported_bugs(self):
        app = CarRentalService()
        self.assertEqual(app.add_car("ana", "Volt").status, 201)
        app.add_car("bo", "Leaf")
        self.assertEqual(app.my_cars("ana").body["cars"], [{"id": 1, "owner": "ana", "model": "Volt"}])
        self.assertEqual(app.edit_car("ana", 1, "Bolt").status, 200)
        self.assertEqual(app.my_cars("ana").body["cars"][0]["model"], "Bolt")
        self.assertEqual([c["id"] for c in app.my_cars("bo").body["cars"]], [2])

    def test_rejections(self):
        app = CarRentalService()
        app.add_car("ana", "Volt")
        self.assertEqual(app.edit_car("bo", 1, "x").status, 403)
        self.assertEqual(app.edit_car("ana", 0, "x").status, 404)
        self.assertEqual(app.edit_car("ana", 1, "").status, 400)
        self.assertEqual(app.add_car("ana", " ").status, 400)
        for reply in (app.add_car(None, "x"), app.my_cars(None), app.edit_car(None, 1, "x")):
            self.assertEqual(reply.status, 401)
        self.assertEqual(app.my_cars("ana").body["cars"][0]["model"], "Volt")


if __name__ == "__main__":
    unittest.main()
