# l078: Answer bank for out-of-date job posts

## Choices made in this answer

- **Meaning of stale:** A post is stale when it is visible and open to applications, but the employer is no longer taking new candidates for the role.
- **Near neighbors:** A live post with an old salary or description has a content error, and a fake post is a trust problem. Both stay out of the main metric.
- **Goal:** The goal is to cut the effort that job seekers waste on stale posts, without hiding live jobs.
- **Signals:** The answer assumes that poster activity, applicant outcomes, feed status and member reports can be used within privacy rules.

## The spoken answer

**Clarify first:** Ask three questions. What counts as stale? Do most posts come from people or from employer feeds? Is the main pain wasted applications, lost trust or recruiter workload?

**Two-minute version:** "I will call a post stale when it still accepts applications but the employer has stopped taking candidates. The harm is wasted effort, so my main metric is the share of applications that go to stale posts. I need a guardrail on live jobs that we hide by mistake, because hiding every doubtful post would also improve the first metric. I would first measure the problem with a random audit. The first release would fix the certain cases, such as a feed that says the job is closed, and would give posters a one-tap way to confirm or close. Next I would build a calibrated probability that each open post is stale. A low probability changes nothing, a middle one lowers the rank and asks the poster, and a very high one pauses the post with an easy undo. I would test it by randomizing whole job markets, because applicants and jobs affect each other. I would keep a small random holdout so that the labels stay honest."

**Order of delivery:** Cover definition, metric, size, simple fixes, model, actions, experiment and monitoring. Stop after the simple fixes and ask where the manager wants depth.

## Concept 1: Defining a stale post

**One-breath answer:** A post is stale when it is still open on the site after the employer has stopped taking new candidates, whether or not anybody has told us.

**Math:** Let $T_i$ be the time when employer $i$ stops taking candidates, and let $C_i$ be the time when the post closes on the site. The post is stale at time $t$ when

$$
y_i(t) = \mathbb{1}[\,T_i \le t < C_i\,]
$$

The stale time of the post is $D_i = \max(0, C_i - T_i)$.

**Intuition:** Age alone does not make a post stale. A hard role can be live after 120 days, and an easy one can be filled in five. The gap between the real event and our record of it is the problem.

**Next follow-up:** Which cases sit near the border?

**Answer:** A paused role is stale while it is paused. A post that hires all year is live as long as somebody reviews applicants. A post with an old salary is live but has a content error. A post that never had an opening behind it belongs to the trust team. I would track these groups separately because each needs a different fix.

## Concept 2: The main metric

**One-breath answer:** I would track the share of applications that go to posts that were already stale, because that number counts wasted effort directly.

**Math:** Let $a_i$ be the applications to post $i$ in a week, and let $a_i^{s}$ be the ones sent while the post was stale.

$$
\text{WastedApplyRate} = \frac{\sum_i a_i^{s}}{\sum_i a_i}
$$

Two supporting views replace applications with open posts (inventory) or with impressions (exposure).

**Worked example:** Suppose 900 live posts get 200 impressions each and 100 stale posts get 50 each. The inventory stale rate is $100/1000 = 10\%$. The exposure stale rate is $5000/185000 \approx 2.7\%$. The same site looks quite different under the two views.

**Intuition:** A stale post that nobody sees does little harm. A stale post at the top of search wastes the time of many applicants.

**Next follow-up:** The stale rate fell after launch. How could that be bad news?

**Answer:** We may have hidden many live jobs, or job seekers may apply less overall. Posters may also have learned to click the confirm button without reading. I would read the metric next to its guardrails and next to an independent audit.

## Concept 3: Guardrails and supporting metrics

**One-breath answer:** The main guardrail is the share of live posts that we hide by mistake, followed by good applications per live job, poster complaints and paid-post revenue.

**Math:** Let $r_i = 1$ when the system pauses or closes post $i$.

$$
\text{WrongRemovalRate} = P(r = 1 \mid y = 0) = \frac{\text{live posts removed}}{\text{all live posts}}
$$

The precision of removals is $P(y = 1 \mid r = 1)$. With stale prevalence $\pi$, true positive rate TPR and false positive rate FPR it equals

$$
\text{Precision} = \frac{\pi\,\text{TPR}}{\pi\,\text{TPR} + (1-\pi)\,\text{FPR}}
$$

**Worked example:** With $\pi = 0.10$, TPR $= 0.80$ and FPR $= 0.05$, precision is $0.080/(0.080 + 0.045) = 0.64$. About one removal in three would hit a live job, so a false positive rate of 5% is far too high for automatic removal.

**Intuition:** Live posts outnumber stale ones, so even a small error rate on live posts creates many mistakes.

**Next follow-up:** Which success metric would you like to have but cannot measure quickly?

**Answer:** I would like the share of applications that lead to a real reply or a hire. It arrives weeks later and many outcomes happen off the site. I would use the reply rate within 14 days as an early proxy, and check over a longer period that it moves with hires.

## Concept 4: Measuring the size without full labels

**One-breath answer:** I would draw a random audit sample, check those posts by hand or by contacting posters, and weight the results back to the whole site.

**Math:** Split the posts into strata $h$ with $N_h$ posts each and check $n_h$ random posts from each. With sample stale rate $\hat p_h$ and $N = \sum_h N_h$,

$$
\hat p = \sum_h \frac{N_h}{N}\,\hat p_h,
\qquad
\widehat{\mathrm{Var}}(\hat p) \approx \sum_h \left(\frac{N_h}{N}\right)^2 \frac{\hat p_h(1-\hat p_h)}{n_h}
$$

**Worked example:** A simple rule flags 10,000 of 100,000 posts. We check 200 flagged posts and find 120 stale, which is 60%. We check 400 unflagged posts and find 8 stale, which is 2%. The estimate is $0.1 \times 0.60 + 0.9 \times 0.02 = 7.8\%$. The raw sample rate of $128/600 \approx 21.3\%$ would be badly wrong. The rule finds about $6000/7800 \approx 77\%$ of all stale posts.

**Intuition:** We look harder where stale posts are likely, and the weights undo that choice.

**Next follow-up:** Some posters never reply to the audit. What do you do?

**Answer:** Nonreply is probably linked to staleness, so dropping those posts biases the rate downward. I would report bounds by treating every nonreply as live and then as stale. I would also try a second channel, such as the employer's own careers page, on a random part of the nonreplies.

## Concept 5: Snapshots overstate long-lived posts

**One-breath answer:** A snapshot of open posts over-counts posts that stay open for a long time, so I would report both the share of open posts that are stale and the share of new posts that ever become stale.

**Math:** In a steady state, let $L_i$ be the days that a post is open and $D_i$ the days that it is stale. The snapshot stale rate is

$$
\frac{E[D]}{E[L]}
$$

**Worked example:** Suppose 90% of posts close on time after 30 days. The other 10% are live for 30 days and then stay open and stale for 60 more. Only 10% of posts ever go stale, but the snapshot rate is $(0.1 \times 60)/(0.9 \times 30 + 0.1 \times 90) = 6/36 \approx 16.7\%$.

**Intuition:** A long-lived post is present on more days, so any single day is more likely to catch it.

**Next follow-up:** What does this say about the fix?

**Answer:** Shortening the tail helps a lot. In this example, cutting stale time from 60 days to 10 gives $1/(27 + 4) \approx 3.2\%$, even though the same 10% of posters still forget to close.

## Concept 6: Signals

**One-breath answer:** I would group signals into direct evidence of closure, poster behavior, applicant outcomes, member reports and the post itself, and I would trust them in about that order.

- **Direct evidence:** The employer feed dropped the job, the apply link is dead, or the hiring system says it is filled.
- **Poster behavior:** Days since the poster last viewed applicants, replied or edited the post. A poster who left the company is also a strong sign.
- **Applicant outcomes:** Many recent applications with no views, or a hire marked for this role.
- **Member reports:** Several independent people say that the job is closed.
- **The post:** Its age against the usual fill time for that role and region, a start date in the past, or repeated reposting.

**Math:** Start from the prior odds and multiply by the likelihood ratio of each signal, if the signals are independent given the true state.

$$
\frac{P(y=1\mid s)}{P(y=0\mid s)} = \frac{\pi}{1-\pi}\prod_j \frac{P(s_j\mid y=1)}{P(s_j\mid y=0)}
$$

**Worked example:** The prior is 0.10, so the odds are $1/9$. Three silent weeks are 6 times as likely for a stale post, so the odds become $6/9$ and the probability is 0.40. A feed that dropped the job has a ratio of 30, so the odds become 20 and the probability is about 0.952.

**Intuition:** Silence raises suspicion. A closure notice from the source nearly settles the matter.

**Next follow-up:** Can you multiply all the signals this way?

**Answer:** No. Silence and unviewed applicants describe nearly the same fact, so multiplying both counts it twice and gives false confidence. A trained model with interactions handles the overlap, and calibration then checks its probabilities.

## Concept 7: Predicting staleness over time

**One-breath answer:** I would model the chance that the role ends in each week, given that it was still open the week before, and then account for how often posters close their own posts.

**Math:** Let $h_k(x) = \sigma(\beta_k + w^\top x_k)$ be the hazard in week $k$. The chance that the role has ended by week $t$ is

$$
F(t\mid x) = 1 - \prod_{k=1}^{t}\bigl(1 - h_k(x)\bigr)
$$

Suppose a poster closes the post at once with probability $q$ and otherwise never closes it. Among posts that are still open,

$$
P(\text{stale}\mid \text{open at } t) = \frac{(1-q)\,F(t)}{1 - F(t) + (1-q)\,F(t)}
$$

**Worked example:** With a weekly hazard of 0.10, the role has ended by week 8 with probability $1 - 0.9^8 \approx 0.57$. If 80% of posters close on time, the chance that an open post is stale is only about $0.114/0.544 \approx 0.21$.

**Intuition:** An open post is mild evidence that the job is live, because most posters do close filled jobs. Ignoring that fact would more than double the estimate here.

**Next follow-up:** Why use survival analysis when a classifier on past posts would be simpler?

**Answer:** Many posts are still open today, so their end date is unknown. This is called right censoring. Dropping those posts biases the model toward short fill times. The weekly hazard form uses every week that we did observe, and it can be trained as an ordinary logistic regression or boosted trees on rows of one post and one week.

## Concept 8: Labels

**One-breath answer:** Closures by posters and feeds give many cheap labels, but they are late and biased, so I would keep a small random audit as the trusted test set.

**Math:** If an audit picks post $i$ with probability $e_i > 0$, weight each loss by its inverse.

$$
\hat{\mathcal{L}} = \frac{1}{N}\sum_{i \in \text{audit}} \frac{\ell(y_i, \hat p_i)}{e_i}
$$

This is an unbiased estimate of the average loss over all $N$ posts.

**Intuition:** The closure date tells us when the poster clicked, and the job may have been filled weeks before. Posters who never click are the cases we care about most, and they leave no label.

**Next follow-up:** How do you keep getting labels after the system starts removing posts?

**Answer:** Removal hides the outcome that we would have seen. I would leave a small random share of flagged posts untouched, for example 1%, and audit them. I would log the action probability for every post so that later evaluation can reweight. The holdout should exclude posts with certain evidence of closure, because leaving those open harms people for no new knowledge.

## Concept 9: Calibration

**One-breath answer:** The actions depend on thresholds, so a score of 0.9 must mean that about 90% of such posts are stale.

**Math:** Split the predictions into bins $B_m$ and compare the mean score with the observed rate.

$$
\text{ECE} = \sum_m \frac{|B_m|}{n}\,\bigl|\overline{y}(B_m) - \overline{p}(B_m)\bigr|
$$

**Intuition:** Ranking quality tells us which post is worse. Calibration tells us whether to act at all.

**Next follow-up:** The training set was balanced to half stale. What breaks?

**Answer:** The scores come out too high, because the real rate is lower. If the shift affects only the class mix, multiply the predicted odds by the ratio of real prior odds to training prior odds. At a real rate of 0.10 that factor is $1/9$, so a score of 0.90 has odds of 9 that become 1, which is a probability of 0.50. Then check the result on the random audit, overall and by post source.

## Concept 10: Choosing an action

**One-breath answer:** I would compare the expected cost of keeping, asking and pausing, which gives two thresholds and a middle zone where we ask the poster.

**Math:** Let $c_s$ be the cost of keeping a stale post, $c_\ell$ the cost of pausing a live one, $c_a$ the cost of asking, and $\rho$ the chance of a truthful reply. If nobody replies, we take the better of the other two actions.

$$
R_{\text{keep}} = p\,c_s,\qquad R_{\text{pause}} = (1-p)\,c_\ell,\qquad
R_{\text{ask}} = c_a + (1-\rho)\min(R_{\text{keep}}, R_{\text{pause}})
$$

Without the option to ask, pause when

$$
p > \frac{c_\ell}{c_\ell + c_s}
$$

**Worked example:** Take $c_s = 1$, $c_\ell = 9$, $c_a = 0.2$ and $\rho = 0.5$. The simple threshold is 0.90. Asking beats keeping when $0.5\,p > 0.2$, so $p > 0.40$. Asking beats pausing when $4.5\,(1-p) > 0.2$, so $p < 0.956$. We therefore leave posts below 0.40 alone, ask between 0.40 and about 0.956, and pause above that.

**Intuition:** A question is cheap and gives information, so it wins whenever we are unsure.

**Next follow-up:** When do you act without asking?

**Answer:** I act when the evidence is nearly certain, such as a closed job in the employer's own system. I still send a notice with a one-tap undo. The undo rate is then a cheap running check on wrong removals, although it is a lower bound because some posters will not notice.

## Concept 11: Ranking before removal

**One-breath answer:** Lowering a doubtful post in search reduces harm smoothly and can be reversed, so I would use it before any removal.

**Math:** Let $v_i$ be the value of showing post $i$ if it is live, and $c$ the cost of showing it if it is stale.

$$
\text{score}_i = (1-p_i)\,v_i - p_i\,c
$$

**Worked example:** With $c = 0.5$, a post with $v = 1.0$ and $p = 0.4$ scores $0.6 - 0.2 = 0.40$. A post with $v = 0.7$ and $p = 0.05$ scores $0.665 - 0.025 = 0.64$ and ranks higher.

**Intuition:** A good match that is probably gone is worth less than a fair match that is surely open.

**Next follow-up:** Does demotion create a feedback loop?

**Answer:** Yes. A demoted post gets fewer applicants, the poster then has less reason to visit, and the silence raises the score again. I would normalize activity features by exposure, for example applicants viewed per applicant received. I would also give some demoted posts random extra exposure to check them.

## Concept 12: The poster's side

**One-breath answer:** The poster knows the truth, so the best product fix makes telling us almost free and makes forgetting harmless.

- **One tap:** A message asks whether the role is still open, with the choices open, paused and filled.
- **Expiry with renewal:** Every post has an end date based on its role type. Real activity extends it without any message.
- **Prompt at the right time:** Ask when the poster marks a hire or stops viewing applicants.
- **A reason to answer:** A recently confirmed label can help the post attract applicants.

**Math:** Let $r_1$ be the reply rate to the first message, and suppose each later message keeps a fraction $\gamma < 1$ of the previous rate. The gain of message $k$ among posters who have not replied is $p\,c_s\,r_1\gamma^{k-1}$, so stop when

$$
p\,c_s\,r_1\,\gamma^{k-1} < c_a
$$

**Worked example:** With $p = 0.6$, $c_s = 1$, $r_1 = 0.5$, $\gamma = 0.5$ and $c_a = 0.1$, the gains are 0.30, 0.15 and 0.075. Send two messages and stop.

**Intuition:** Most forgotten posts come from forgetting, not from bad intent.

**Next follow-up:** What about a poster who always says that the job is still open?

**Answer:** I treat the reply as a signal with its own reliability for each poster. If that poster confirms jobs but never views applicants, the reply loses weight. Behavior such as reviewing or answering applicants counts more than a click. The model can then ask for less and rely on actions.

**Next follow-up:** Why not close every post after 30 days?

**Answer:** It is a fair first baseline and very easy to explain. It hides hard-to-fill jobs that are still live, and it leaves jobs filled on day 5 open for 25 more days. It may also push posters to repost, which adds duplicates. A renewal date set by role type, extended by real activity, keeps the simplicity and removes most of that harm.

## Concept 13: The system that keeps posts fresh

**One-breath answer:** Closure events flow through a stream to a post-state service, which is the source of truth, and every surface checks that state before it shows the post or accepts an application.

**Flow:** Feeds, poster actions and reports become events. A rule step handles certain closures at once. A daily or hourly job scores the rest. A policy service picks the action, and the state change goes to search, recommendations and email.

**Math:** The delay that a member sees is the sum of the stages.

$$
\Delta = \Delta_{\text{detect}} + \Delta_{\text{decide}} + \Delta_{\text{propagate}}
$$

If a feed is polled every $\tau$ hours and jobs close at uniformly random times, then $E[\Delta_{\text{detect}}] = \tau/2$.

**Worked example:** Polling every 24 hours adds 12 hours on average, while indexing may take one minute. A push from the employer's system helps far more than a faster index.

**Intuition:** Detection takes hours or days and propagation takes minutes, so the effort should go into detection first.

**Next follow-up:** What are the failure cases?

**Answer:** Events can arrive twice or out of order, so each carries a version and the state service ignores older ones. A broken feed can look like thousands of closures, so a limit on closures per employer stops the automatic action and alerts a person. Emails are built early, so they must check state again at send time. The apply page makes the final check.

## Concept 14: The experiment

**One-breath answer:** I would randomize whole job markets, such as a region and occupation pair, because members and posts affect each other inside a market.

**Math:** For a rate $p_0$ and a smallest effect of interest $\delta$, at 80% power and a 5% two-sided test, a standard rule of thumb is

$$
n \approx \frac{16\,p_0(1-p_0)}{\delta^2}\ \text{per arm}
$$

With clusters of size $m$ and intraclass correlation $\rho_c$, multiply by the design effect $1 + (m-1)\rho_c$.

**Worked example:** To move a wasted apply rate of 10% by 0.5 points, $n \approx 16 \times 0.09/0.005^2 = 57{,}600$ applications per arm. With 500 applications per market and $\rho_c = 0.01$, the design effect is 5.99, so we need about 345,000 applications per arm. That is roughly 690 markets per arm, or 1,380 in total. If there are fewer markets, run for longer or compare each market with its own past to reduce the noise.

**Intuition:** If only half of the members see fewer stale posts, they send more applications to the same live jobs. The control group then faces more competition, and the simple comparison is biased.

**Next follow-up:** Would you ever randomize by member or by poster?

**Answer:** Yes. Randomizing by member is a quick first check on a ranking change, with the warning that interference may distort it. Randomizing by poster suits the confirmation message, because the direct result is whether that poster replies. The launch decision should rest on the market-level test. Its main metric needs audited labels in both arms, because the model's own score cannot grade the model.

## Concept 15: Monitoring and fairness

**One-breath answer:** After launch I would watch the audited stale rate, the undo rate, calibration and message load, and I would split each by post source, employer size, role type and region.

**Math:** For groups $g$ and $g'$, compare the wrong removal rates.

$$
\Delta_{\text{FPR}} = \bigl|P(r=1\mid y=0, g) - P(r=1\mid y=0, g')\bigr|
$$

**Intuition:** A small employer may check applicants once a week and handle hiring by email. The model could read that as silence and hide a real job.

**Next follow-up:** What would you do if small employers have twice the wrong removal rate?

**Answer:** I would first check whether features such as logins per week mostly measure company size. I would compare each poster with their own usual pace, and I would require the ask step before any pause in that group. I would then audit again, because the fix could raise the stale rate for the same group.

## Rollout plan

1. Run the stratified audit and publish the baseline.
2. Ship the certain rules, which are closed feeds, dead links and the final check at apply time.
3. Ship the one-tap confirmation and renewal dates.
4. Train the hazard model, calibrate it, and run it silently next to the rules.
5. Use the score for ranking, then for messages, and last for pauses with undo.
6. Run the market-level experiment before the full launch, and keep the small holdout.

## Common mistakes

- The candidate starts with a model before defining stale or naming a metric.
- The candidate uses post age as the definition.
- The candidate gives a stale-rate metric without a guardrail for live jobs.
- The candidate treats poster clicks as the truth.
- The candidate proposes a plain member-level test and never mentions interference.
- The candidate forgets the poster, who has the answer.

## Rapid-fire

1. **What is a stale post?** It still accepts applications after the employer has stopped taking candidates.
2. **What is the main metric?** It is the share of applications sent to stale posts.
3. **What is the first guardrail?** It is the share of live posts that are paused or closed by mistake.
4. **Why not count stale posts only?** That count ignores how many people see each post.
5. **What would you ship first?** I would ship rules for certain closures and a one-tap confirmation.
6. **What is the strongest signal?** It is a closure notice from the employer's own hiring system.
7. **Is a silent poster proof?** No. Silence raises the probability, and some posters work outside the site.
8. **What is right censoring here?** The post is still open, so we do not yet know when the role ends.
9. **Why does a hazard model fit?** It uses the weeks that we observed for open posts, and it gives a probability at any age.
10. **Why is accuracy a poor model metric?** With 10% stale posts, a model that always says live scores 90%.
11. **Which offline metrics would you use?** I would use recall at a fixed high precision, the area under the precision-recall curve, and calibration error.
12. **What threshold would you use for pausing?** It follows the costs, $c_\ell/(c_\ell + c_s)$, and moves higher when asking is possible.
13. **Demote or remove?** Demote when unsure, and remove only when nearly certain.
14. **How should you split the data?** Split by time and keep all weeks of one post on the same side, so that no future activity leaks in.
15. **Which feature would leak the label?** Any field written at closure, such as the closing reason, leaks it.
16. **How do member reports go wrong?** Rivals or upset applicants can file false reports, so weight reporters by past accuracy and require independent ones.
17. **How do you handle posts that hire all year?** Let employers mark them, and require proof of recent applicant review.
18. **Would you use a language model?** It can read dates and closing notes in the text. It cannot know that a role was filled, so its output is one more feature.
19. **What if the poster left the company?** Send the question to another job admin at the employer, and lower the rank until someone replies.
20. **What should an applicant to a closed job get?** They should get a clear closed notice and similar open jobs.
21. **What if a feed suddenly drops all its jobs?** Treat it as a broken feed, hold the closures and alert a person.
22. **How would you know in a week that launch went wrong?** The undo rate and poster complaints would rise, and applications to live jobs would fall.
23. **What is the simplest baseline?** Expire each post after the usual fill time for its role type unless the poster renews it.
