# l079: Answer bank for CI/CD and package management

**How to use this file:** Say the one-breath answer first and then stop. Use the math or the intuition when the manager asks for more. Concepts 1 to 4 were reported as real questions, so learn them first. Concepts 5 to 14 are this bank's coverage of a domain whose other questions were not reported.

**Numbers:** Every worked number uses the practice data in question.md or a value stated beside it. None of them describes LinkedIn.

**Default positions:** These are this bank's choices. The report states none of them.

- **Monorepo policy:** Each external library has one shared version, and every exception has an owner and an end date.
- **Push or pull:** A webhook starts the build, a periodic poll is the safety net, and the workers fetch the code themselves.
- **Meaning of CD:** The answers assume continuous delivery with an automated rollout.

## Reported questions

### 1. Library versions when projects move into a monorepo

**One breath:** I move to one approved version of each external library, declared in one place. First I take an inventory of every project's resolved versions. Then I import projects with their old versions still working, and I converge library by library, with the riskiest ones planned separately. A project that cannot move yet gets a temporary exception with an owner and an end date. CI blocks any new divergence.

**Migration steps:**

1. Export the full resolved dependency graph of each project, including indirect dependencies.
2. Group the libraries by conflict. Most agree already or differ by a patch, and a few differ by a major version.
3. Import each repository with its history and its lockfile unchanged, and keep its tests green.
4. Add a central version catalog, and make projects refer to it without their own version numbers.
5. Converge the easy libraries with automated changes. For a breaking upgrade, migrate callers in small batches, with a compatibility layer if needed.
6. Replace published internal libraries with direct source dependencies, so one commit can change a library and its callers.
7. Turn on the check that rejects new versions outside the catalog, and track the exception count down to zero.

**Math:** Let $v_\ell$ be the number of versions of library $\ell$ in use. The version debt is

$$D = \sum_{\ell} (v_\ell - 1)$$

The goal is $D = 0$. With 200 libraries, of which 30 have two versions and 5 have three, $D = 30 + 10 = 40$. This one number makes progress visible every week.

**Intuition:** Separate repositories let each team delay an upgrade, and the cost stays hidden until two teams must work together. One version makes that cost visible early and pays it once.

**Next follow-up:** What if one team cannot upgrade a major version for six months?

**Answer:** I allow a second version under a different name, limited to that team's targets. Two versions are safe only if they never meet in one process, or if the language isolates them. In Java, two copies of a class on one classpath cause errors such as `NoSuchMethodError`, so I would shade the old copy or keep it in a separate service. The exception has an owner and an end date, and CI stops other teams from using it.

**Second follow-up:** What is the downside of one version?

**Answer:** Upgrades become large, because the person who upgrades must fix every caller. The organization needs automated refactoring tools, good tests and a clear rule about who does the work. I would have the platform team own the shared upgrades and let product teams review the changes in their own code.

### 2. Flaky tests

**One breath:** A flaky test passes and fails on the same code. I detect it by finding different results for the same commit, and I quarantine it so it stops blocking merges. I assign it to an owner with a deadline, and I fix the cause. Retries reduce the pain, but every retry must be recorded, because a silent retry can hide a real race condition.

**Mechanism:**

- **Detect:** Store every result with the commit, the test and the environment. A pass and a fail on the same inputs mark a flake. New tests run many times before they can block merges.
- **Contain:** A quarantined test still runs and reports, but it does not block. The quarantine has a size limit and an end date.
- **Fix:** The common causes are fixed sleeps, shared state, test order, real clocks, unseeded randomness, network calls and leaked resources.
- **Prevent:** Provide fake clocks, isolated ports and temporary databases, and run tests in random order.

**Math:** If $n$ independent tests each flake with probability $p$, a correct change passes with probability

$$P(\text{clean}) = (1-p)^n$$

For $n = 1000$ and $p = 0.001$, this is about $0.368$. About 63% of correct changes would fail. With one retry per failed test and independent runs, the flake rate falls to $p^2 = 10^{-6}$, and the pass rate rises to about $0.999$.

The danger is on the other side. Suppose a real race makes a test fail 5% of the time. With one retry, the test passes with probability $1 - 0.05^2 = 0.9975$, so the race almost always gets through.

To see at least one failure with confidence $c$ from a test that flakes at rate $p$, the number of runs is

$$k \ge \frac{\ln(1-c)}{\ln(1-p)}$$

For $p = 0.01$ and $c = 0.95$, this gives $k = 299$ runs.

**Intuition:** A smoke alarm that rings at random teaches people to ignore smoke. The largest cost of flakiness is that engineers stop believing red builds.

**Next follow-up:** Should you delete a flaky test?

**Answer:** Sometimes I should. If nobody fixes it by the deadline, the team must choose between deleting it and accepting a known gap in coverage. I first check whether it is the only test of an important path. If it is, I replace it with a smaller deterministic test. I also check whether the product itself has the race.

### 3. Push or pull between the source host and CI

**One breath:** Both are used, and they answer different questions. For the trigger, I prefer a webhook, because it is fast and costs nothing when nothing changes. For the code itself, the worker always pulls the exact commit. I also run a slow poll that compares branch heads with the builds we have, because webhooks can be lost. If CI sits behind a firewall and cannot accept inbound calls, polling or an outbound long connection becomes the right main path.

**Math:** Polling $R$ repositories every $I$ seconds costs $R/I$ requests per second and adds a mean delay of $I/2$. For $R = 10{,}000$ and $I = 30$, this is about 333 requests per second with a mean delay of 15 seconds. A webhook costs one request per change. A safety poll every 10 minutes costs about 17 requests per second and limits the delay of a missed event to about 10 minutes.

**Webhook handling:**

- Check the signature, store the event in a durable queue, and answer quickly. Do the work later.
- Expect duplicates and events out of order. Use the key (repository, commit, pipeline) so that the same event creates one build.
- Treat the event as a hint, and read the current state from the source host before acting.

**Intuition:** The webhook is a doorbell, and the poll is a regular look at the porch. The doorbell is fast, and the look catches the visitor when the doorbell fails.

**Next follow-up:** The interviewer insists that pulling is correct. What do you say?

**Answer:** I ask which part they mean, because the argument is often about two different layers. I might say, "I agree that workers should pull the source, and that polling is right when CI cannot expose an endpoint. For the trigger I would start with webhooks for latency and keep a poll for correctness. Is there a constraint here that rules out inbound calls?" Then I design for the constraint they give. The report describes a long argument on this point, and a long argument costs more than either choice.

### 4. Showing live build output in the UI

**One breath:** The worker captures standard output and standard error, splits them into numbered chunks, and sends them to a log service. The service appends chunks to a short-term store and later writes the full log to object storage. The browser first loads the existing log and then receives new chunks over server-sent events or a WebSocket. Each chunk has an offset, so a reconnect continues from the last one seen.

**Data path:** worker, log ingest, append-only stream keyed by (build, step), then two readers. One reader serves live viewers, and the other compacts the log into object storage.

**Math:** With $B$ running builds that each write $r$ bytes per second, ingest is $B \cdot r$. For $B = 2000$ and $r = 50$ KB/s, ingest is 100 MB/s. Outgoing traffic depends on the $V$ open viewers, and it is $V \cdot r$. For 300 viewers it is 15 MB/s, so ingest is the larger load here. If the worker flushes every $f$ seconds, the mean added delay is $f/2$.

**Details that show depth:**

- Mask secrets on the worker, before any byte leaves the machine. A secret can be split across two chunks, so the masker keeps a small overlap.
- Buffer to local disk when the log service is down, so the build does not stop.
- Set a size limit per step, and mark the log clearly when it is cut.
- Send only the visible window to the browser, because a page with a million lines will freeze.

**Intuition:** It is a file that grows while people read it. Every reader needs only a bookmark, which is the offset.

**Next follow-up:** Would you choose server-sent events or a WebSocket?

**Answer:** I would choose server-sent events. Log data flows one way, the protocol runs over plain HTTP, and the browser reconnects by itself with the last event ID. A WebSocket is worth its extra work when the user must also send input, such as in a debug terminal.

## CI/CD concepts

### 5. CI, continuous delivery and continuous deployment

**One breath:** Continuous integration means that everyone merges small changes often, and an automated build and test run checks each one. Continuous delivery means that every passing change is ready to release, and a person may still press the button. Continuous deployment removes the button, so every passing change goes to production.

**Math:** If each change is bad with probability $p$, a release of $b$ changes is bad with probability

$$P(\text{bad release}) = 1 - (1-p)^b$$

For $p = 0.02$, a release of 1 change is bad 2% of the time, and a release of 5 changes is bad about 9.6% of the time. The larger release also leaves 5 suspects to search.

**Intuition:** Small releases fail less often, and the cause is easy to find when they do fail.

**Next follow-up:** How do you measure whether CI/CD is working?

**Answer:** I use the four classic DORA measures. They are deployment frequency, lead time for changes, change failure rate and time to recover from a failed deployment. In the classic grouping, the first two measure speed and the last two measure stability. Newer DORA reports add a rework rate for unplanned fixes. I add the 90th percentile of pull request feedback time, because developers feel that number every day. I use these for teams and systems, and never to rank people.

### 6. Making a slow pipeline fast

**One breath:** I measure first, and I look for the critical path. Then I skip work that the change cannot affect, reuse cached results, run independent steps in parallel, and put the fast checks first. More machines help only until the longest chain of steps becomes the limit.

**Math:** Let $W$ be the total work, $L$ the longest dependent chain, and $P$ the number of workers. Greedy scheduling gives

$$\max\left(\frac{W}{P},\, L\right) \le T \le \frac{W}{P} + L$$

For $W = 600$ minutes, $L = 12$ minutes and $P = 50$, the time is between 12 and 24 minutes. Adding workers without end can never go below 12 minutes, so the next step is to shorten $L$.

With cache hit rate $h$, the mean step time is $h\,t_{\text{hit}} + (1-h)\,t_{\text{miss}}$. For $h = 0.9$, a 5-second hit and a 300-second miss, it is 34.5 seconds.

**Intuition:** A pipeline is a kitchen. More cooks help with chopping, but the bread still needs its time in the oven.

**Next follow-up:** How do you choose which tests to run?

**Answer:** I use the build graph. A change marks its targets as affected, and every target that depends on them is affected too. I run those tests before the merge and the full suite on a schedule after it. The graph must be complete, so undeclared dependencies must fail the build. Prediction from past failures can shrink the set further, but the full run stays as the safety net.

### 7. Caching and reproducible builds

**One breath:** A build step is safe to cache when its output depends only on its declared inputs. The cache key is a hash of the sources, the dependency versions, the tool versions, the flags and the environment. A hermetic build blocks undeclared inputs such as the network or a tool that happens to be on the machine. A reproducible build gives the same bytes every time.

**Math:** The key is

$$k = H(\text{sources},\ \text{dependency digests},\ \text{toolchain},\ \text{flags},\ \text{environment})$$

If any real input is missing from $k$, two different builds can share one key, and the cache returns a wrong result.

**Intuition:** The cache is a lookup table for a function. It works only when the function has no hidden arguments.

**Next follow-up:** Who may write to the shared cache?

**Answer:** Only trusted CI workers may write, and developers may read. A laptop or an untrusted pull request could store a bad artifact under a valid key, and everyone would then use it.

### 8. Merge queues

**One breath:** Two changes can each pass alone and break the main branch together, for example when one renames a function and the other adds a call to the old name. A merge queue tests each change on top of the latest main branch plus the changes ahead of it. It merges only the combination that passed. Batching or speculative runs keep it fast.

**Math:** With $\lambda$ changes per hour and a validation time of $T$ hours, a queue that runs one batch at a time needs a batch size of at least

$$b \ge \lambda T$$

For 20 changes per hour and $T = 0.5$, $b \ge 10$ before counting any failures. One change at a time handles only 2 per hour, so that queue would grow without limit.

If a change fails with probability $p$, a batch of $b$ passes with probability $(1-p)^b$. For $p = 0.05$ and $b = 8$, this is about 0.66. If a failed batch is split in half until each bad change is found, the expected number of runs is

$$1 + \sum_{j=1}^{\log_2 b} 2^j\left(1-(1-p)^{b/2^{j-1}}\right)$$

This equals about 3.2 runs for the 8 changes, or 0.40 runs per change.

**Intuition:** The queue tests the future state of the main branch before that state exists.

**Next follow-up:** What does a flaky test do to a merge queue?

**Answer:** It does more damage there than anywhere else. One random failure rejects a whole batch and restarts the changes behind it. The queue therefore needs a strict quarantine and a small set of stable required tests.

### 9. Artifacts and promotion

**One breath:** I build once, give the artifact an immutable identity, and promote the same bytes from test to staging to production. Only the configuration differs between environments. A rebuild for each environment would mean that production runs something nobody tested.

**Math:** The identity is a content digest, $d = \text{SHA256}(\text{bytes})$. A tag such as `latest` is a pointer that can move, so $\text{tag} \to d$ can change over time, while $d$ always names the same bytes.

**Intuition:** The digest is a fingerprint, and the tag is a sticky note that anyone can move.

**Next follow-up:** How do you find which commit is running in production?

**Answer:** Each artifact carries provenance, which is a signed record of the source commit, the builder and the inputs. The deployment system stores the digest for each environment. The path then goes from the running digest to the provenance and to the commit.

### 10. Rollout strategies and rollback

**One breath:** A rolling update replaces instances in small groups. Blue-green keeps two full environments and switches the traffic. A canary sends a small share of traffic to the new version and compares its health with the old one. My default is a canary with automatic rollback, and I use feature flags to separate deployment from release.

**Math:** With baseline error rate $p$ and a rise of $\delta$ to detect, a rough sample size per group for 80% power at the 5% two-sided level is

$$n \approx \frac{16\,p(1-p)}{\delta^2}$$

For $p = 0.01$ and $\delta = 0.005$, $n$ is about 6,300 requests in each group. At 10 canary requests per second, that takes about 11 minutes. A canary that lasts one minute would miss this problem.

**Intuition:** The canary limits how many users can be hurt while you collect enough evidence to decide.

**Next follow-up:** Why is a database change hard to roll back, and what do you do?

**Answer:** Code can return to the old version, but the data has already changed. I use the expand and contract pattern. First I add the new column. Then the code writes both columns while a job fills in the old rows. Next the readers move to the new column, and the old column is removed much later. Until that last step, the previous code version still works with the data, so I can roll the code back. Dropping the old column cannot be undone without a backup, so I wait until nothing reads or writes it.

### 11. Build capacity and scheduling

**One breath:** Build load has sharp peaks, so I size the worker pool from the arrival rate and the build time, scale it on queue wait, and share it fairly between teams. Merge queue and production fixes go first. When a new commit arrives on a pull request, the older run is cancelled.

**Math:** Little's law gives the mean number of running builds as $N = \lambda S$. For 600 builds per hour at 10 minutes each, $N = 100$. At a target utilization of 70%, the pool needs $100/0.7 \approx 143$ workers. Waiting time climbs steeply as utilization approaches 100%, so the spare capacity is deliberate.

**Intuition:** A highway at 95% capacity is a traffic jam, and a small burst is enough to stop it.

**Next follow-up:** How do you keep one build safe from another?

**Answer:** Each job gets a fresh virtual machine or a strongly isolated container that is destroyed afterward. Credentials are short-lived and limited to the job. Code from an outside contributor gets no secrets and no write access to the cache.

## Package management concepts

### 12. Version ranges, resolution and lockfiles

**One breath:** The manifest states which versions I accept, and the lockfile records the exact versions and hashes that were chosen. The resolver finds a set of versions that satisfies every constraint. An application commits its lockfile so that every install is the same. A library publishes ranges, because its users make the final choice.

**Semantic versioning:** In `MAJOR.MINOR.PATCH`, a major change may break callers, a minor change adds features, and a patch fixes bugs. It is a promise by the author, and the author can be wrong.

**Math:** For one library, the allowed set is the intersection of all requirements:

$$A = \bigcap_i C_i$$

In the practice data, $[1.2, 2.0) \cap [1.5, 3.0) = [1.5, 2.0)$. Versions 1.5 and 1.9 qualify. A resolver that prefers the newest picks 1.9. A resolver with minimal version selection picks 1.5, because it takes the highest of the stated minimums. In general, resolution with ranges and one version per package is NP-complete, so real resolvers use search with backtracking or a SAT-style solver.

**Intuition:** The manifest is a shopping list, and the lockfile is the receipt.

**Next follow-up:** Why not pin every version in a library's manifest?

**Answer:** Two libraries that pin different exact versions of the same dependency can never be installed together when only one version is allowed. Exact pins belong in the application, where one team controls the final set.

### 13. Diamond dependencies

**One breath:** A diamond appears when my application uses A and B, and both use C at different versions. If the versions are compatible, the resolver picks one. If they are not, I upgrade A or B, isolate the two copies, or replace a dependency. What happens by default depends on the package manager.

**How common tools behave:**

| Tool | Default behavior on a conflict |
|---|---|
| pip | It allows one version per environment, and it backtracks or fails |
| npm | It can nest several versions in different folders |
| Maven | It picks the version nearest to the root of the tree |
| Gradle | It picks the highest requested version |
| Cargo | It can keep versions that are not semver-compatible side by side |

**Math:** With $k$ dependencies that each pick one of $m$ versions, a simple search has up to $m^k$ combinations. For $m = 10$ and $k = 8$, that is $10^8$. This is why a resolver learns from each conflict and skips the combinations that share it.

**Intuition:** Two guests ask for different room temperatures. You can find an overlap, give them separate rooms, or ask one of them to change.

**Next follow-up:** Nested copies avoid the conflict. Why not always allow them?

**Answer:** Copies increase size and leave more places to patch. They also break code that shares state or types. An object made by one copy of C may be rejected by the other copy, even though the class name is the same.

### 14. Registries and supply chain security

**One breath:** Builds install only through an internal registry that proxies and caches the public ones. That gives availability when a public package disappears, one place to scan and block, and an audit record. Lockfile hashes stop changed bytes, scoped names stop dependency confusion, and an SBOM tells me quickly who uses a vulnerable version.

**Math:** If a build needs $d$ outside services and each is up with probability $a$, all of them are up with probability $a^d$. For $a = 0.999$ and $d = 5$, this is about 0.995. For packages that are already stored, a cached proxy replaces the factors of the public registries with its own availability. The proxy must therefore be highly available.

**Main attacks and defenses:**

- **Dependency confusion:** An attacker publishes a public package with the name of an internal one. The defense is a reserved name scope and one configured source for each scope.
- **Typosquatting:** An attacker uses a name close to a popular one. The defense is an approval step for new packages.
- **Compromised release:** A real package ships bad code. The defenses are a lockfile, a short waiting period before new releases are used, and no install scripts by default.
- **Build tampering:** Someone changes the artifact during the build. The defenses are isolated builders and signed provenance.

**Intuition:** A dependency is code from a stranger that runs with your permissions.

**Next follow-up:** A critical vulnerability is announced in a common library. What do you do in the first hour?

**Answer:** I query the SBOM store for every deployed artifact that contains the affected versions, including indirect use. I rank them by exposure, and I block the bad versions in the registry. I raise the version in the central catalog and send automated changes to the owners. I report progress by the share of deployed services fixed, because a merged change does not protect users until it is running.

## General follow-ups

- **Why did you choose this approach?** Name the constraint, the option you rejected, and the cost you accepted.
- **What would you do differently?** Name one decision, the signal you missed, and the check you would now add.
- **Whom else did you talk to?** Name the roles, what each one changed in your plan, and where they disagreed. Use only real events.

## Rapid-fire questions

1. **What is the difference between a build and a pipeline?** A build turns source into an artifact. A pipeline is the full set of steps around it, including tests and deployment.
2. **What is trunk-based development?** Everyone merges small changes into one main branch at least daily, and flags hide unfinished work.
3. **Why pin a CI action or image by digest?** A tag can move to different code, and a digest cannot.
4. **What does "shift left" mean?** It means running a check earlier, where a fix is cheaper.
5. **When should a pipeline fail fast?** It should stop early when later steps cannot give useful information. It should continue when the developer benefits from seeing all failures at once.
6. **What is the test pyramid?** It is many fast unit tests, fewer integration tests and very few end-to-end tests.
7. **How should CI jobs get cloud credentials?** They should exchange a short-lived identity token for a limited role, so no long-lived key is stored.
8. **What is a feature flag's main cost?** Old flags leave dead paths and untested combinations, so each flag needs a removal date.
9. **What is the difference between rollback and roll forward?** Rollback returns to the last good version. Roll forward ships a fix, and it is needed when the old version cannot read the new data.
10. **What is GitOps?** The desired state lives in Git, and an agent in the cluster pulls it and corrects any drift. It is a good example of pull in deployment.
11. **What does an indirect dependency mean?** It is a package that your own dependency needs, and you did not ask for it directly.
12. **What is a phantom dependency?** It is a package that your code imports without declaring it. It works only because another package installed it.
13. **What does `^1.4.2` allow in npm?** It allows versions from 1.4.2 up to, but not including, 2.0.0.
14. **What does `^0.4.2` allow in npm?** It allows versions from 0.4.2 up to, but not including, 0.5.0, because a 0.x minor release may break callers.
15. **What is the difference between `npm install` and `npm ci`?** The first may update the lockfile. The second deletes the installed modules, installs exactly the lockfile and fails when it does not match the manifest.
16. **Can you overwrite a published version?** You should never do it. Publish a new version, and mark the bad one as yanked or deprecated.
17. **What is an SBOM?** It is a list of every component and version inside an artifact.
18. **What is a BOM in Maven?** It is a file that fixes a set of compatible versions, so projects can import them together.
19. **Is a monorepo the same as a monolith?** It is not. A monorepo is about where the code lives, and a monolith is about how it is deployed.
20. **How does a large monorepo stay fast in Git?** It uses partial clone, sparse checkout and a file system monitor, so each developer handles only the needed files.
21. **Who should own a broken main branch?** The author of the change reverts first and investigates later. An automatic revert is better when the bad change is known.
22. **How do you deprecate an internal library?** Announce a replacement, block new users, migrate the callers with automated changes, and delete it when the use count is zero.
23. **What is the first metric you would check for a slow CI?** I would split the 90th percentile feedback time into queue wait and run time, because they need different fixes.
24. **Why should a deployment be idempotent?** A retry after a timeout must leave the system in the same state as a single run.
