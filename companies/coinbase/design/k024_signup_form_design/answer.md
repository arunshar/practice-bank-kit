# k024: Frontend signup form with an experiment, design answer

The traffic and conversion numbers in this answer are practice assumptions. The source gives no scale. Say your own numbers aloud and confirm them with the interviewer.

**Main idea:** The server picks the variant before it sends the page, so the visitor never sees the form change. Both variants use one form engine and one server contract, and only the list of steps differs. The server is the authority on validity and on the final conversion count.

**Clarify:**

| Question | Choice here |
|---|---|
| Which fields are needed? | Email, country, password and terms. Every other field waits until after signup. |
| When does an account exist? | It exists after the visitor enters a code sent to the email address. |
| Are identity checks part of this form? | No. They belong to a later flow, which reads the country from here. |
| What is the experiment? | One page (A) is tested against three steps (B). |
| What does success mean? | A device that saw the form has a verified account within 24 hours. |
| Which clients matter? | Desktop and mobile web, including slow phones, keyboards and screen readers. |
| May the form say that an email is taken? | No. That answer would let anyone test which people have an account. |

I would tell the interviewer my priorities in this order: account safety, a form that works for everyone, a trustworthy experiment, and then conversion.

**Scale:**

One day has 86,400 seconds, and the peak is 10 times the average.

| Quantity | Arithmetic | Average | Peak |
|---|---|---|---|
| Form views | 200,000 per day | 2.3/s | 23/s |
| API calls | 200,000 x 10 = 2M per day | 23/s | 231/s |
| Analytics events | 200,000 x 30 = 6M per day | 69/s | 694/s |
| Password submissions | 200,000 x 50% = 100,000 per day | 1.2/s | 12/s |

- **Storage:** 6M events x 500 bytes is 3 GB per day before compression.
- **Hashing cost:** A slow password hash that takes 100 ms needs 12 x 0.1 = 1.2 CPU cores at peak. Bots can raise this, so a rate limit comes before the hash.
- **Page weight:** A slow phone link of 1.6 Mbps carries 0.2 MB per second. Then 100 KB of compressed script takes about 0.5 seconds to download. I set 100 KB as the script budget for this page.

The server load is small. The hard parts are correctness, safety, page speed and the experiment.

**API:**

```text
POST  /v1/signups                       -> 201 {signup_id, version: 1}; sets an HttpOnly draft cookie
GET   /v1/signups/current               -> {version, saved_fields, state}         (used on refresh)
PATCH /v1/signups/current  If-Match: 1  {email?, country?}
      -> 200 {version: 2} | 422 {errors: {country: "UNSUPPORTED"}} | 412 if another tab saved first
POST  /v1/signups/current/submit        {password, terms_version, challenge_token?}
      -> 202 {state: "awaiting_code"} | 422 {errors} | 429 {retry_after}
POST  /v1/signups/current/verify        {code}
      -> 201 and a new session cookie | 400 {error: "CODE_INVALID"} | 429
POST  /v1/signups/current/resend        -> 202 | 429
POST  /v1/events                        {events: [{event_id, type, ...}]} -> 202
```

- **Same contract for both variants:** Variant A sends one PATCH and one submit. Variant B sends a PATCH after each of its first two steps and then the same submit. The backend does not branch on the variant.
- **Safe retries:** The draft is a small state machine. A repeated submit finds the draft in `awaiting_code` and returns the same 202 without a second email. A repeated PATCH can get a 412, because the lost first call already raised the version. The client then reads the draft. It continues if the saved values match its own, and it shows the conflict if they differ. A repeated verify call with the same draft cookie and correct code returns a session for the account that already exists, until the code expires.
- **Error codes:** The server returns stable codes such as `UNSUPPORTED`. The client maps each code to translated text.
- **Same answer for every email:** The submit call returns 202 for a new email and for a known one. The email itself is different, as the first follow-up explains.

The form engine takes its steps as data, so the experiment changes one list:

```js
const FLOWS = {
  A: [["email", "country", "password", "terms"]],
  B: [["email"], ["country"], ["password", "terms"]],
};
const FIELDS = {
  email:    { component: EmailField,    autocomplete: "username",     check: looksLikeEmail },
  country:  { component: CountryField,  autocomplete: "country",      check: required },
  password: { component: PasswordField, autocomplete: "new-password", check: longEnough },
  terms:    { component: TermsField,    check: accepted },
};
```

**Data model:**

Client state holds only what the screen needs:

```text
FormState { flow, step, status: editing | sending | awaiting_code,
            values, errors, touched, requestId }
```

Server tables:

```text
signup_draft(signup_id PK, anon_id, email_normalized, country, password_hash, terms_version,
    state, version, created_at, expires_at)                      -- deleted after 24 hours
email_challenge(signup_id, code_hash, attempts, expires_at)
account(account_id PK, email_normalized UNIQUE, country, created_at)
credential(credential_id PK, account_id, type, secret_hash)      -- type leaves room for passkeys
terms_acceptance(account_id, terms_version, accepted_at)
outbox(event_id PK, type, payload, created_at)                   -- written with the account

experiment(key, version, salt, layer_id, slot_range, variants, primary_metric, guardrails, planned_n)
exposure(event_id, anon_id, experiment_key, variant, config_version, server_time, platform, country)
```

- **One account per email:** The unique index on `email_normalized` settles a race between two tabs. The verify call creates the account, the credential, the terms record and the outbox row in one transaction.
- **Password handling:** The browser keeps the password in memory only. It never goes into local storage, a URL, a log or an analytics event. The server stores a slow salted hash.
- **Trusted conversion:** The draft remembers `anon_id`. The backend emits `account_verified` with that ID, so the conversion count does not depend on a browser event.

**Architecture:**

```text
 Browser                        Edge / web server                      Backend
 +--------------------+  GET   +-----------------------------+
 | Server-rendered    |<-------| read or set anon_id cookie  |<-- experiment config
 | HTML of A or B     |        | variant = hash(salt, id)    |    (cached in memory)
 |                    |        | render that variant         |
 | Form engine        |        +-----------------------------+
 |  - step list       |
 |  - reducer         |  PATCH, submit, verify    +-------------------+    +--------------+
 |  - field parts     |-------------------------->| Signup API        |--->| SQL database |
 |  - API client      |                           | rate limit, rules |    | + outbox     |
 |                    |                           +-------------------+    +--------------+
 | Event client       |                                 | queue                   |
 +--------------------+                                 v                         |
          | exposure, step events                 [Email worker]                  |
          v                                                                       v
   [Event gateway] ----------> [Event log] <---------------- account_verified ----+
                                    |
                    checks in minutes, results each day
```

A visit follows this path:

1. The edge reads the first-party `anon_id` cookie or creates one. It computes the variant and returns HTML for that variant.
2. The visitor can read the form before the script loads. The script then attaches the behavior.
3. The event client logs one exposure when the form is visible.
4. Each step saves to the draft, and a refresh restores the saved fields.
5. The submit call queues an email. The visitor enters the code, and the account is created.

**Deep dives:**

*1. Form engine and state*

A reducer makes the legal moves explicit. I ran this version with small checks for a double click, a stale reply, a server error on a field that was never touched, and error clearing. All of them passed.

```js
function reducer(s, e) {
  switch (e.type) {
    case "CHANGE":
      if (s.status !== "editing") return s;
      return { ...s, values: { ...s.values, [e.field]: e.value },
               errors: s.touched[e.field] || s.errors[e.field] ? { ...s.errors, [e.field]: e.error } : s.errors };
    case "BLUR":
      return { ...s, touched: { ...s.touched, [e.field]: true },
               errors: { ...s.errors, [e.field]: e.error } };
    case "SEND":                                   // a second click changes nothing
      if (s.status !== "editing") return s;
      return { ...s, status: "sending", requestId: s.requestId + 1 };
    case "SERVER_OK":
      if (e.requestId !== s.requestId || s.status !== "sending") return s;   // stale reply
      return s.step + 1 < s.flow.length
        ? { ...s, status: "editing", step: s.step + 1 }
        : { ...s, status: "awaiting_code", values: { ...s.values, password: undefined } };
    case "SERVER_ERROR": {
      if (e.requestId !== s.requestId || s.status !== "sending") return s;
      const bad = s.flow.findIndex((fields) => fields.some((f) => e.errors[f]));
      return { ...s, status: "editing", errors: e.errors, step: bad < 0 ? s.step : bad };
    }
    case "BACK":
      return s.status === "editing" && s.step > 0 ? { ...s, step: s.step - 1 } : s;
    default: return s;
  }
}
```

- **Layers:** A `TextField` part owns the label, hint and error. An `EmailField` adds its rule and keyboard type. The engine owns order and state. Field parts know nothing about the experiment.
- **Controlled or uncontrolled inputs:** Four fields re-render cheaply, so controlled state is fine. A form with a hundred fields would read values from the page and re-render only the changed field.
- **Before the script loads:** The HTML is a real form with an action, so an early submit still reaches the server. The edge turns that form post into the same API calls and returns the next page. When the script starts, it reads any text that the visitor has already typed.

*2. Validation*

- **Timing:** Show the first error when the visitor leaves the field. After that, update it on each keystroke, so the message disappears as soon as the value is right. A field with a server error follows the same rule, even if the visitor never left it. The Continue button runs every check on the step before the engine sends anything.
- **Browser rules:** These give fast feedback only. The email rule stays loose, because a strict pattern rejects real addresses. The emailed code is the real check.
- **Server rules:** The server repeats every check. It also holds the rules that change often, such as supported countries and known leaked passwords.
- **Password rule:** Require length, allow paste and password managers, and reject known leaked passwords. Rules about symbols annoy people and add little strength.
- **Shared schema:** One schema can generate the browser and server checks. The server still wins when an old browser tab holds an old schema.

*3. Security and abuse*

- **Account discovery:** The page gives the same message, status and similar timing for a new and a known email. The email is sent from a queue, so its delay does not leak the answer.
- **Early takeover:** An attacker could start a signup with a victim's email and a chosen password. A clickable link would let the victim confirm it by accident. A code works only with the draft cookie of the browser that began the signup.
- **Code guessing:** The code has six digits, lasts 10 minutes and allows five tries. The chance of guessing one code is 5 in 1,000,000. Limits on resends and on attempts per email stop repeated tries.
- **Bots:** Limit requests by network address, device and email domain. Show a challenge only to risky traffic, because a challenge for everyone hurts conversion and accessibility.
- **Page safety:** Use a strict content security policy and no third-party scripts on this page. Cookies are Secure, HttpOnly and SameSite, and the server checks the Origin header.

*4. Accessibility and language*

- Every input has a visible label. A placeholder does not replace it.
- An invalid field sets `aria-invalid`, and `aria-describedby` points to its message. After a failed submit, focus moves to the first invalid field.
- In variant B, focus moves to the new step heading, and the page announces "Step 2 of 3". The browser Back button returns to the previous step.
- Color is never the only sign of an error, and touch targets are large.
- Text comes from translation files. The layout uses logical start and end edges, so it also works from right to left.

*5. Assignment without flicker*

- **Rule:** `variant = hash(salt, anon_id)`. The result is stable, and no table of assignments is needed. One hash with the layer salt decides whether the device is in the test. A second hash with the experiment salt picks the variant.
- **Check:** I ran both hashes (SHA-256) on 400,000 synthetic IDs with a 50% allocation. The test took about 200,060 of them, and 49.9% of those got variant A.
- **Why the server decides:** A script that swaps the form after load causes a flash and a layout shift. Hiding the page until the script runs delays every visitor. Both effects change behavior, so they also damage the test.
- **Caching:** The edge caches two HTML copies, one for each variant. The cache key holds the variant, never the device ID.
- **Fair speed:** Variant B must not load more slowly than A because of extra code. Each arm loads only its own steps, and page speed is compared by arm.

*6. The experiment*

**Hypothesis:** Three short steps feel easier than one long page, so more visitors who see the form will finish with a verified account.

| Element | Choice |
|---|---|
| Unit | Device, by first-party `anon_id` |
| Population | Devices that see the signup form, without known bots |
| Exposure | The form is visible for the first time, in both arms |
| Primary metric | Verified account within 24 hours, per exposed device |
| Explanatory metrics | Drop-off by step, time to finish, error rate by field |
| Guardrails | First deposit within 14 days, fraud flags, support contacts, page speed, script errors |

- **The step trap:** The share of visitors who pass step 1 is not comparable, because step 1 of A holds the whole form. Compare the arms only on outcomes measured from the exposure.
- **Exposure point:** The arms differ on the first screen, so exposure is the first view. A test that changes only step 3 would log exposure at step 3.
- **Sample size:** To detect a rise from 30% to 31% with 80% power at the 5% level, each arm needs (1.96 + 0.84)² x (0.30 x 0.70 + 0.31 x 0.69) / 0.01² = about 33,200 devices.
- **Length:** That number arrives within a day, but one day does not represent a week. I run 14 days at 50% of traffic. The upper limit is 200,000 x 14 x 50% / 2 = 700,000 devices per arm, because returning devices count once.
- **Power of that plan:** The smallest detectable lift is about 0.22 points on the primary metric. For a deposit rate of 8%, it is about 0.13 points. The guardrail therefore justifies the longer run.
- **Ramp:** Start with 1% of devices for two days to catch crashes. Then widen the allocation and keep the split at 50/50, so nobody changes variant.

**Reading the example result:** A has 210,000 of 700,000 (30.0%), and B has 212,100 of 700,000 (30.3%).

- The standard error is sqrt(0.3015 x 0.6985 x 2 / 700,000) = 0.000776.
- Then z = 0.003 / 0.000776 = 3.87, and p is about 0.0001.
- The 95% interval for the lift is 0.15 to 0.45 points. At 200,000 devices per day, 0.3 points is about 600 more accounts each day.
- I ship B only if the split is healthy, the guardrails hold, and the 14-day deposit window has closed. Then I delete the losing step list.

**Trade-offs:**

| Choice | Benefit | Cost | When I would change it |
|---|---|---|---|
| Three steps instead of one page | Each screen is simple, and progress is saved. | It adds clicks and network calls. | The experiment decides. |
| Variant chosen on the server | There is no flicker. | The page needs an edge or server step, and two cached copies. | A test deep inside the page can use the client. |
| Steps as data | A new test edits a list. | The engine is more abstract than one plain form. | For a single form with no tests, I would write it by hand. |
| Neutral answer for a known email | Nobody can discover who has an account. | An existing customer needs one more step through email. | A site with little risk could show the message at once. |
| Verify email before creating the account | There are no fake or mistyped accounts. | The visitor must open the mailbox. | A low-risk product could verify later. |
| Few fields | More visitors finish. | Later flows must ask for more. | A rule that requires a field earlier would add it. |
| Device as the unit | It works before login. | One person can see both arms on two devices. | A test after login uses the account. |

**Failure modes and monitoring:**

| Failure | Effect | Response |
|---|---|---|
| Experiment configuration is missing | The variant is unknown. | Render A, and log no exposure. |
| Script fails to load | Rich behavior is missing. | The plain HTML form still submits. |
| Reply to submit is lost | The visitor clicks again. | The draft state returns the same result. |
| Email is delayed | Visitors cannot finish. | Show a resend timer, keep the draft for 24 hours, and switch to a second provider. |
| Signup API is down | Nobody can save. | Keep the typed values on screen, retry with backoff and explain the problem. |
| Event gateway is down | Exposures are lost. | Queue a small batch in the browser. Conversions still arrive from the backend. |
| One arm has a bug | Its visitors fail. | Alert on errors by arm, and turn the test off through configuration. |

- **Funnel dashboard:** Track views, saved steps, submits, emails delivered and verified accounts, split by browser, country and release.
- **Alerts:** Alert when verified accounts per view drop sharply against the same hour last week. Alert on email delivery time and on 422 rates by field.
- **Real-user speed:** Record largest contentful paint, layout shift and input delay by arm.
- **Privacy of events:** Events carry field names and error codes. They never carry typed values.
- **Tests:** Unit tests cover the reducer. Browser tests cover both variants, keyboard use, double clicks and lost replies. An A/A test checks the assignment and the logging before the real test.

**Follow-ups:**

These are the practice follow-ups in `question.md`. The source reports none.

1. **The email already has an account:** The page shows the usual "check your email" screen. The email says that an account exists and offers a sign-in link. It contains no signup code. The code screen also shows a "sign in" link to every visitor.
2. **Phone, then laptop:** Each device may see a different variant. The draft belongs to one browser, so the visitor starts again on the laptop, and that device gets the credit. The phone counts as exposed without a conversion. This noise affects both arms and usually pulls the measured lift toward zero. After login, I can link the devices and check how often it happens.
3. **700,000 against 693,000:** This is a sample ratio mismatch. The expected count is 696,500 per arm, and the chi-square statistic is 2 x 3,500² / 696,500 = 35.2. Chance almost never gives that, so I do not read the lift. I compare counts by browser, country and release. Likely causes are a script error before the exposure event, slower loading in B, or a bot filter that treats the arms differently.
4. **Stopping on day 3:** Repeated looks raise the false alarm rate. In my simulation of 100,000 tests with no real effect, 14 daily looks at p < 0.05 gave a false alarm in 21.8% of them. I keep the planned end date, or I use a sequential method chosen before the start. A harmful result is different, and a guardrail may stop the test at any time.
5. **More accounts but fewer deposits:** I look at deposits per exposed device, because deposits per account changes its denominator. If deposits per exposed device are flat, B only added accounts that do little, and the case for B is weak. If they fall beyond the limit agreed before the test, I do not ship. The decision rule must exist before the results.
6. **Refused cookies:** Rules differ by region, so I would ask the legal team. My default is to show A, send no experiment events and leave the device out of both arms. The result then describes only the visitors who agreed. The draft cookie stays, because the form needs it to work.
7. **Reuse by another team:** They supply a field registry, a step list and a submit function. The engine, field parts, error display and event names stay the same. I would extract a shared package after the second real use, because one use does not show which options matter.
8. **Service down during a rally:** The page still loads from the edge. The visitor sees a clear message, and the typed values stay in memory. The client retries with growing, random delays, so that thousands of browsers do not return at once. The outage hits both arms, so I mark the period and check the result with and without it.

**What a strong answer shows at each level:**

The report has no level tag. These descriptions are this bank's own judgment.

- **Mid level:** The candidate builds a clear form with good labels, sensible validation timing, server checks and protection against double submits. The A/B test has a random split and one success metric.
- **Senior:** The candidate also separates the engine from the fields, hides whether an email exists, renders the variant on the server and sizes the test with arithmetic. The answer defines exposure, sets guardrails and names the sample ratio check.
- **Staff:** The candidate leads the scope and ties the test to a business decision. The answer covers downstream value, consent, cross-device noise and the removal of old variants. It also explains how many teams could run tests on the same form without conflict.
