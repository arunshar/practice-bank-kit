# a001: Fix a buggy repository with an AI assistant (online assessment part 2)

**Metadata:** kind: coding | topic: AI-usage and collaboration probes | roles: SWE, MLE, including new-grad and intern tracks | level: SDE II in one report, untagged in the listing | round: online assessment, 60 minutes | reported: Aug, Sep and Nov 2026 (last asked 11 Nov 2026) | mentions: 42 | difficulty: medium | frequency: very high

**Source:** a reported Amazon interview (Aug to Nov 2026). The full question page was available. The real repositories were not, so all code in this folder is a small stand-in.

## Problem

You open a browser workspace that holds a full-stack repository with bugs in it. The repository has a README, a test suite that you can run, and an AI assistant panel. The prompt usually lists two to four behaviors that are broken.

You must reproduce each broken behavior, find the module that causes it, repair it with help from the assistant, and make the tests pass. The time limit is 60 minutes, and you try to pass as many tests as you can. Some bugs are left out of the prompt on purpose, and sometimes a test fixture is broken too. Candidates who notice and fix those get extra credit. The grading looks at how you run the engineering loop, and it gives little weight to algorithm skill.

This entry has two exercises for the base problem, which is the loan repository.

1. **Repair exercise:** Open `practice_repo/`, read its `README.md`, and run `python3 check_loans.py`. The README lists three issues. Fix `loans.py` until all six checks pass. This is the closest match to the real task. Work on a copy of the folder, so that you can repeat the drill.
2. **Contract exercise:** Write `LoanService` from the contract below. The bank's tests check this class.

Every handler returns a `Response(status, body)`. An error body has the key `error` with a short message.

| Call | Success | Errors |
|---|---|---|
| `LoanService(balances)` | It maps each user to a starting balance. | `ValueError` for a balance that is not a non-negative integer |
| `balance(user)` | It returns the balance. | `ValueError` for an unknown user |
| `create_loan(borrower, amount)` | 201, `{"loan": {id, borrower, lender, amount, status}}` with lender `None` and status `open` | 404 unknown user, 400 bad amount |
| `list_loans(user)` | 200, `{"loans": [...]}` with loans that the user borrowed or funded, by ascending id | 404 unknown user |
| `fund_loan(lender, loan_id)` | 200, the loan becomes `funded` and the money goes to the borrower | 404 unknown user or loan, 403 own loan, 409 not open, 400 insufficient balance |
| `repay_loan(borrower, loan_id)` | 200, the loan becomes `repaid` and the full amount goes to the lender | 404 unknown user or loan, 403 not the borrower, 409 not funded, 400 insufficient balance |

## Examples

These examples come from the source:

- **Loan repository:** The prompt lists three issues. After you fix them, 5 of 6 tests pass. The last failure is about repaying a loan with insufficient balance, and the prompt never mentions it.
- **Password reset repository:** The code comes from `randint`, and `generated_at` is stored with it. Verification checks `now <= generated_at + 30s`. A separate file for the tests and URLs has undefined variables, and you must repair it before any test can run. The new password must be saved to the user profile.
- **Rate limit and blocklist repository:** You add throttling middleware and a moderation hook. The hook blocks flagged keywords and blacklisted users.
- **Blog request body:** `{"title": "string", "content": "string", "excerpt": "string", "category": "string", "tags": ["string"], "readTime": 5}`
- **Blog request header:** `X-User-Id: <user_id>`

This example is mine, for the contract exercise:

```text
app = LoanService({"ana": 100, "cy": 40})
app.create_loan("ana", 41)   -> 201, loan 1 is open
app.fund_loan("cy", 1)       -> 400, balances stay at 100 and 40
app.create_loan("cy", 50)    -> 201, loan 2 is open
app.fund_loan("ana", 2)      -> 200, balances become 50 and 90
app.repay_loan("cy", 2)      -> 200, balances become 100 and 40
```

## Constraints

- **Time:** You have 60 minutes. The source suggests 5 minutes to get oriented, 10 to reproduce, 35 to fix, and 10 for the last run and the submission.
- **Tests:** They check the status code and the message that the API returns. A change in the front end alone does not pass them.
- **Assistant:** The notes disagree about it. One says that it can do heavy editing. Others say that it helps with syntax and lookups, narrows a bug to a file, function and line range, and does not give the fix. On some versions it sees only the open file.
- **Load:** About six failing tests in 60 minutes is normal.
- **Size limits:** The source gives no input sizes.

## Variants

The behaviors below come from the source. The class names, signatures and any value marked "mine" are my stand-ins. All ids start at 1. A few reported details appear only in the process notes at the end, because they have no code to write.

1. **Password reset:** The code is never generated, verification ignores the 30-second limit, and the new password is not saved.
   - `PasswordResetService(passwords, clock, randint)` takes the current passwords and two optional replacements for the clock and the random source.
   - `request_code(user)` returns 201 with `code`, a string of six digits. It calls `randint(100000, 999999)`.
   - `verify_code(user, code)` returns 200, or 400 for a missing, wrong or expired code.
   - `reset_password(user, code, new_password)` makes the same checks, saves the password and uses up the code. A blank password gives 400.
   - `check_password(user, password)` returns a bool. An unknown user gives 404 on the first three calls and `False` here.
2. **Rate limit and blocklist:** You add both features to an existing repository.
   - `RateLimiter(limit, window_seconds).allow(user, now)` returns a bool.
   - `find_banned_words(text, banned)` returns the banned words that the text contains, in lowercase and alphabetical order.
   - `PostGuard(limit, window_seconds, blocked_words, blocked_users).submit(user, text, now)` returns 201, 403 or 429. A 403 for keywords also has the key `words`.
3. **Return fraud scoring:** A risk score over rating, item value and account age marks an item as non-returnable. Six numeric thresholds or weights along the scoring path are wrong.
   - `return_risk_score(rating, item_value, account_age_days)` adds 40 points for a rating below 3, 35 for a value of at least 500, and 25 for an account younger than 30 days. These numbers are mine.
   - `is_returnable(...)` is true when the score is below 60, which is also my number.
4. **Issue creation API:** Validate the required property, generate a new id, save the issue, and return the status that the tests require.
   - `IssueTracker().create_issue(payload)` returns 201 with `issue`, which has `id`, `title` and `description`. The required property is `title` (mine), and `description` defaults to an empty string.
   - `get_issue(issue_id)` returns 200 with `issue`, or 404.
5. **Comments on issues, similar to Jira:** New and changed comments are not saved or shown. The usual cause is an object that is never written back or never linked to its issue.
   - `create_comment(user, issue_id, text)` returns 201 and `update_comment(user, comment_id, text)` returns 200. Both have the key `comment` with `id`, `issue_id`, `author` and `text`.
   - `list_comments(issue_id)` returns 200 with `comments`.
   - A missing user gives 401, and an edit of another user's comment gives 403.
6. **Review moderation:** Adding and editing a review must both use the existing bad-content checker. A violation returns 403 in place of 201, raises and saves the user's violation count, and records the bad words. After 3 strikes `isFlagged` becomes true, and the flagged user stays blocked.
   - `ReviewService(bad_words)` has `add_review(user, text)`, `edit_review(user, review_id, text)` and `get_review(review_id)`. The success key is `review` with `id`, `author` and `text`. A 403 for bad content also has the key `words`, and a missing user gives 401.
   - `moderation_record(user)` returns `violationCount`, `violatedWords` and `isFlagged`.
7. **Movie watch lists:** You create, update and delete lists, and add or remove movies. Six unit tests cover adding to a missing list, adding a duplicate, removing, and a bulk add followed by a remove. The bugs are missing status codes, missing existence checks, and movies that are never saved.
   - `WatchListService(movie_ids)` has `create_list(name)`, `get_list(list_id)`, `rename_list(list_id, name)`, `delete_list(list_id)`, `add_movies(list_id, movie_ids)` and `remove_movie(list_id, movie_id)`.
   - Creating and adding return 201, and the other calls return 200. The key is `list` with `id`, `name` and `movies`, and a delete returns the key `deleted` with the id.
   - A missing list or movie gives 404, and a duplicate gives 409.
8. **Movie recommendations (Django and React):** The "Recommended For You" section stays empty after a user watches and rates movies. You fix `GET /api/ratings/recommendations/user`. It returns up to 10 movies with an average rating of at least 7.0. A rating above 5 multiplies the score of movies in similar genres by 1.2. A rating of 5 or lower pushes the list toward other genres. A movie that was watched but never rated counts in favor of its own genres. The assistant sees only the selected file.
   - `recommend_movies(movies, ratings, watched)` returns movie ids, best first. It takes `Movie` records.
9. **Movie search (Spring Boot), in two versions:** In the simple version, a partial title finds nothing because the query keeps its capital letters while stored titles are lowercase. The denser version matches part of the title, the stars or all fields, ignores case, sorts by popularity with secondary keys, and returns only published movies.
   - `search_movies(movies, query, field)` returns movie ids. `field` is `"title"`, `"stars"` or `"all"`, and `"all"` is the default.
10. **Return-policy and return-routing engines (C++):** One codebase has a rule engine and a JSON parser, and several bugs sit in the parser and the helpers. Another is spread over files such as `parser.cpp` and `engine.cpp`. The source gives no rules, so the function below is a Python stand-in with my rules.
    - `route_return(raw_request)` reads a JSON object with `days_since_delivery`, `price`, `condition` (`new`, `opened` or `damaged`) and `final_sale`.
    - The first rule that fits decides. A final sale or more than 30 days gives `deny`, damaged gives `recycle`, a price of at least 100 gives `inspect`, and everything else gives `restock`.
    - Bad input raises `ValueError`.
11. **Actor and movie notifications:** Users follow actors, and admins add movies with casts. A follower must hear about a new movie with a followed actor. In the Java version the tests do not cover every listed bug, so you must also check each behavior in the UI.
    - `NotificationService(admins)` has `follow(user, actor)`, `add_movie(user, title, cast)` and `notifications(user)`.
    - A new follow returns 201 and a repeated one returns 200, both with `actor`. `add_movie` returns 201 with `title` and `notified`, the number of users told. `notifications` returns a list of titles, oldest first.
12. **Blog posts (Django and React):** You repair `POST /api/posts/`. The handler reads `request.data`, requires `title`, `content` and `category`, fills defaults for the other fields, and links the post to the user in `X-User-Id`. It returns 201 with the expected JSON, including `_id` and a nested `author`, and the post appears under "My Posts". The named tests are `test_create_post_with_expected_response_structure_and_values` and `test_save_created_post_to_database`.
    - `BlogService(users)` maps user ids to names. `create_post(headers, data)` returns the post as the whole body, and `my_posts(headers)` returns 200 with `posts`.
13. **Car rental (Node):** "My Cars" shows cars of other users, a new car never appears, and edits are lost on refresh. One commenter heard that this repository is common.
    - `CarRentalService()` has `add_car(user, model)`, `my_cars(user)` and `edit_car(user, car_id, model)`. The keys are `car` and `cars`, and a car has `id`, `owner` and `model`.

These reported versions describe the setting and do not define code that I could model:

- **Framework choice:** You pick one of four backend frameworks and fix two planted bugs in a small CRUD service. Django and Spring Boot are named, and C++ is also mentioned. You cannot switch after you start.
- **Object-oriented service:** It has six unit tests, and each failing test hides more than one defect. Candidates tend to pass five and run out of time.
- **Node.js and Mongoose CRUD:** About six tests fail, and the bugs are in how the Mongoose models are used.
- **C++ harness:** You read `README.md` and run `test.sh`. Failures can be syntax errors, wrong logic or unfinished functions. The assistant may refuse to answer directly or to edit files, and you must save time for a required code push.
- **Other names:** The page also lists a warehouse repository without details. Another title names a movie review website with rate limiting and inappropriate-word bugs, which variants 2 and 6 cover together.

## Process notes

The source reports these details about the assessment itself.

- **Deadline:** The invitation email gives 7 days. Some candidates say that a recruiter allowed one month. Ask your own recruiter, and use the date in the email if you have no contact.
- **Whole assessment:** Since late September 2026, new graduates and interns may get one algorithm problem of about 40 minutes and then this section of about 60 minutes. A work simulation and multiple-choice questions on the Leadership Principles come after it. The simulation shows an email-style inbox, and you choose the best reply. A work-style survey is also part of it.
- **Preparation:** Practice the whole loop on a small repository, including the `npm install` or `pip install` step. Prepare one short prompt that you can reuse. Read all of the README and the test files first, because test names can reveal bugs that the prompt leaves out.
- **Typical bugs:** Most are small. Examples are `==` in place of `!=`, `< 0` in place of `<= 0`, a state change that is never saved, and an off-by-one error.
- **Partial results:** Some candidates heard from a recruiter after passing 4 of 6 tests. One SDE II candidate had a greedy problem and a Spring Boot repository, did not solve the repository part, and still reached the phone screen.
- **SDE II view of the assistant:** Another SDE II candidate found the assistant of little use and relied on the function definitions in the README.
- **Unanswered request:** A commenter asked for the C++ questions and their test cases, and nobody replied with them.

## Follow-ups

The source shows no follow-up questions. These are mine, because a later round may ask about how you used the assistant.

1. How do you decide whether to accept a patch that the assistant wrote?
2. All listed tests pass with 12 minutes left. What do you do next?
3. The test suite does not start at all. How do you proceed?
4. Two requests fund loans from the same balance at the same moment. What breaks, and how do you fix it?
5. What must change in the password reset before it is safe in production?
6. The service now runs on ten servers. What happens to the rate limiter?

## Assumptions

Every choice here is mine unless it says otherwise.

- **Error order:** When several errors apply, the order is 401, 404, 403, 409, then 400.
- **Validation:** Amounts must be positive integers, and booleans do not count as integers. Text is blank when it has only whitespace. An id of 0, a negative id or `True` is unknown and gives 404. A missing user is `None` or an empty string.
- **Failed requests:** A rejected request changes no saved record. The review violation count is the one exception, and the source requires it.
- **Loans:** There is no interest and no partial repayment. A balance equal to the amount is enough.
- **Code expiry:** The code is valid when `now` equals `generated_at + 30`, as the source's formula says. A newer code replaces the older one.
- **Throttle edge:** An accepted request counts while less than `window_seconds` have passed. At exactly `window_seconds` it no longer counts. Rejected requests do not count. Times must not go backwards, or `ValueError` is raised. The limit must be a positive integer, and the window must be a positive number.
- **Guard order:** The user blocklist comes first, then the throttle, then the keywords. A post with a blocked keyword still uses up one request.
- **Bad words:** A match is a whole word and ignores case, so "badge" does not match "bad". An accented letter matches itself in either Unicode form, and "café" does not match "cafe". Each banned entry is one word, or `ValueError` is raised.
- **Strikes:** One rejected request is one strike, however many bad words it has. The recorded words are the distinct ones of each request. The third strike sets the flag. A flagged user gets 403 for clean text too, and the count stops at 3.
- **Risk inputs:** The rating is from 0 to 5. A negative or non-finite value raises `ValueError`.
- **Watch lists:** A bulk add is all or nothing. A repeated id inside one call is a duplicate, and an empty call gives 400. Ids of deleted lists are not reused.
- **Recommendations:** Similar means at least one shared genre. A candidate gets 1.2x once if it shares a genre with a liked movie. It gets 1.2x once more if some movie was rated 5 or below and the candidate shares no genre with any such movie. The multiplied average is the score. Ties go to the higher average, then the smaller id. Rated and watched movies are left out. Ratings are from 0 to 10, and an unknown movie id raises `ValueError`.
- **Search:** "All fields" means the title and the stars. A match lies inside the title or inside one star's name. The secondary keys are the title without case, then the id. A blank query returns nothing, and an unknown field raises `ValueError`.
- **Notifications:** A user gets one message per movie, even after following several cast members. A follow does not bring up older movies.
- **Blog defaults:** The excerpt is the first 100 characters of the content, the tags are an empty list, and the read time is one minute per 200 words, rounded up. The `_id` is text. The author has `_id` and `name`. A missing or unknown user gives 401, header names ignore case, and a body that is not a JSON object gives 400.
- **Storage:** Everything lives in memory, and one thread makes all calls.
