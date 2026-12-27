# c064 answers: Uniform variables seen through conditioning

## Short answers to the three parts

1. $X \mid X < a \sim U(0,a)$, because the conditional CDF is $x/a$ on $[0,a]$.
2. The comparison has two cases:

$$
P(X<Y \mid X<a,\,Y<b)=\begin{cases}1-\dfrac{a}{2b}, & a\le b\\[2mm] \dfrac{b}{2a}, & a>b\end{cases}
$$

3. For $0<z<1$, the CDF is $F_Z(z)=z(1-\ln z)$ and the density is $f_Z(z)=-\ln z$. The mean is $E[Z]=1/4$.

**Values for the example table:**

| Part | Input | Value |
|---|---|---|
| 1 | $a=0.5$, $x=0.2$ | $0.4$ |
| 2 | $a=0.5$, $b=1$ | $0.75$ |
| 2 | $a=1$, $b=0.5$ | $0.25$ |
| 2 | $a=b=0.6$ | $0.5$ |
| 3 | $z=0.25$ | CDF $\approx 0.5966$, density $\approx 1.3863$ |

**How to open:** "I will treat $U(0,a)$ as a $U(0,1)$ draw that landed below $a$. I will prove that first, and then use it to replace each condition with a smaller uniform variable."

## Concept 1: Truncating a uniform gives a uniform

**One breath:** Conditioning on $X<a$ removes everything above $a$ and rescales the rest by $1/a$. A flat density stays flat, so the result is $U(0,a)$.

**Math:** For $0\le x\le a$, the event $X\le x$ lies inside $X\le a$, so

$$
P(X\le x\mid X<a)=\frac{P(X\le x,\;X<a)}{P(X<a)}=\frac{P(X\le x)}{P(X<a)}=\frac{x}{a}.
$$

At $x=a$ the overlap is $\{X<a\}$, and it has the same probability as $\{X\le a\}$. The conditional CDF is 0 for $x<0$ and 1 for $x>a$. This is the CDF of $U(0,a)$, and a CDF determines the distribution, so the proof is complete.

**Intuition:** Throw darts evenly at a stick of length 1 and ignore every dart beyond $a$. The darts you keep are still spread evenly over the first $a$ units.

**Next follow-up:** What are $X\mid X>a$ and $X\mid c<X<d$?

**Answer:** They are $U(a,1)$ for $a<1$ and $U(c,d)$ for $0\le c<d\le 1$. In general, a density $f$ conditioned on a set $S$ of positive probability becomes

$$
f_{X\mid X\in S}(x)=\frac{f(x)\,\mathbf 1\{x\in S\}}{P(X\in S)}.
$$

A constant $f$ stays constant on $S$. Other distributions keep their shape on $S$, but they usually leave their original family.

## Concept 2: Independence survives separate conditions

**One breath:** The condition is one statement about $X$ and one statement about $Y$. The joint probability factors, so the truncated variables $X'\sim U(0,a)$ and $Y'\sim U(0,b)$ are still independent.

**Math:** For $0\le x\le a$ and $0\le y\le b$,

$$
P(X\le x,\,Y\le y\mid X<a,\,Y<b)=\frac{P(X\le x)\,P(Y\le y)}{P(X<a)\,P(Y<b)}=\frac{x}{a}\cdot\frac{y}{b}.
$$

**Intuition:** The point $(X,Y)$ is uniform on the unit square. The condition cuts out the rectangle $(0,a)\times(0,b)$, and a uniform point on a rectangle has independent coordinates.

**Next follow-up:** Which condition breaks independence?

**Answer:** Any event that ties the two together can break it. Given $X+Y<1$, the point is uniform on a triangle. A large $X$ then forces a small $Y$, and the conditional covariance is $-1/36$. To check this, use $E[X]=1/3$ and $E[XY]=1/12$, which give $1/12-1/9=-1/36$.

## Concept 3: Comparing two truncated uniforms

**One breath:** Replace the conditions with $X'\sim U(0,a)$ and $Y'\sim U(0,b)$. Then integrate over the variable with the shorter range, because the other CDF is linear over that whole range.

**Math:** If $a\le b$, fix $X'=x$. Since $x\le b$, $P(Y'>x)=1-x/b$, so

$$
P(X'<Y')=\int_0^a\Bigl(1-\frac{x}{b}\Bigr)\frac{1}{a}\,dx=1-\frac{a}{2b}.
$$

If $a>b$, fix $Y'=y$. Since $y\le a$, $P(X'<y)=y/a$, so

$$
P(X'<Y')=\int_0^b\frac{y}{a}\cdot\frac{1}{b}\,dy=\frac{b}{2a}.
$$

**Checks:** Both formulas give $1/2$ at $a=b$. As $b\to 0$ with $a$ fixed, the answer goes to 0. Swapping $a$ and $b$ gives the complement, because ties have probability 0.

**Intuition:** The answer is the share of an $a\times b$ rectangle that lies above the line $y=x$. When $a\le b$, the part below the line is a triangle of area $a^2/2$, and $a^2/2$ divided by $ab$ is $a/(2b)$.

**Next follow-up:** Can you do it without an integral?

**Answer:** Use the conditioning idea a second time. For $a\le b$, split on whether $Y'$ is above $a$. This happens with probability $1-a/b$, and then $X'<Y'$ is certain. Otherwise $Y'$ is below $a$, so it is $U(0,a)$ and the chance is $1/2$ by symmetry. The total is

$$
\Bigl(1-\frac ab\Bigr)+\frac ab\cdot\frac12=1-\frac{a}{2b}.
$$

This version is the best one to say aloud, because it uses exactly the idea that the candidate reported.

**If only $X<a$ is known:** Set $b=1$, which gives $1-a/2$.

## Concept 4: Minimum and maximum of the two

**One breath:** The same split works. When $Y'$ is above $a$, the order is fixed. When it is below $a$, there are two independent uniforms on $(0,a)$, whose minimum and maximum have means $a/3$ and $2a/3$.

**Math:** For $a\le b$,

$$
E[\min(X',Y')]=\Bigl(1-\frac ab\Bigr)\frac a2+\frac ab\cdot\frac a3=\frac a2-\frac{a^2}{6b}.
$$

The minimum and maximum add up to $X'+Y'$, so

$$
E[\max(X',Y')]=\frac{a+b}{2}-E[\min(X',Y')]=\frac b2+\frac{a^2}{6b}.
$$

If $a>b$, swap $a$ and $b$ in both formulas.

**Intuition:** When $b$ is much larger than $a$, $Y'$ is almost never the smaller one. The minimum then has mean close to $a/2$, and the maximum has mean close to $b/2$.

**Next follow-up:** Why are the means $a/3$ and $2a/3$ for two uniforms on $(0,a)$?

**Answer:** The scaled maximum has CDF $t^2$ on $(0,1)$, so its mean is $\int_0^1 t\cdot 2t\,dt=2/3$. By symmetry, the scaled minimum has mean $1/3$. The two points cut the interval into three gaps with equal means.

## Concept 5: A uniform whose upper end is uniform

**One breath:** Write $Z=AV$ with $A$ and $V$ independent $U(0,1)$. Condition on $A$, integrate, and the CDF is $z(1-\ln z)$.

**Math:** Given $A=a$, scaling shows that $aV\sim U(0,a)$, so $AV$ has the required conditional distribution. For $0<z<1$,

$$
P(V\le z/a)=\min(1,\,z/a).
$$

The integral therefore splits at $a=z$:

$$
F_Z(z)=\int_0^z 1\,da+\int_z^1\frac za\,da=z-z\ln z=z(1-\ln z).
$$

The CDF is 0 for $z\le 0$ and 1 for $z\ge 1$. Differentiating gives

$$
f_Z(z)=(1-\ln z)+z\Bigl(-\frac1z\Bigr)=-\ln z,\qquad 0<z<1.
$$

**Direct check:** Averaging the conditional densities gives $f_Z(z)=\int_z^1\frac1a\,da=-\ln z$. The lower limit is $z$ because $Z=z$ is possible only when $A>z$.

**Intuition:** Small upper ends squeeze their draws close to 0, so the density is infinite at 0. The area under it is still 1. Only an upper end close to 1 can give a value close to 1, so the density falls to 0 there.

**Common mistake:** Many people integrate $1/a$ from 0 to 1. That integral diverges, and it ignores the condition $z<a$.

**Next follow-up:** What is the median of $Z$?

**Answer:** Solve $z(1-\ln z)=1/2$ numerically. The result is about $0.187$, which is below the mean of $0.25$ because the distribution is right-skewed.

## Concept 6: Mean and variance by conditioning

**One breath:** Given $A$, the mean of $Z$ is $A/2$. Averaging gives $1/4$ without the density.

**Math:** The tower rule gives

$$
E[Z]=E\bigl[E[Z\mid A]\bigr]=E[A/2]=\frac14.
$$

The law of total variance gives

$$
\operatorname{Var}(Z)=E\Bigl[\frac{A^2}{12}\Bigr]+\operatorname{Var}\Bigl(\frac A2\Bigr)=\frac1{36}+\frac1{48}=\frac7{144}.
$$

**Second route:** Independence gives $E[Z^k]=E[A^k]E[V^k]=1/(k+1)^2$. So $E[Z^2]=1/9$, and $1/9-1/16=7/144$.

**Intuition:** The first variance term is the spread inside a fixed interval. The second term is the spread that comes from not knowing the interval.

**Next follow-up:** How correlated are $Z$ and $A$?

**Answer:** The covariance is $E[A^2V]-E[A]E[Z]=\frac16-\frac18=\frac1{24}$. Dividing by $\sqrt{\frac1{12}\cdot\frac7{144}}$ gives $\sqrt{3/7}\approx 0.655$.

## Concept 7: Inferring the upper end from the draw

**One breath:** Bayes' rule says that the posterior of $A$ given $Z=z$ is proportional to $1/a$ on $(z,1)$. Shorter intervals explain a given point better, so the posterior prefers $A$ close to $z$.

**Math:** The prior is 1, and the likelihood is $1/a$ for $a>z$, so

$$
f_{A\mid Z}(a\mid z)=\frac{1}{a\,(-\ln z)},\quad z<a<1,\qquad E[A\mid Z=z]=\frac{1-z}{-\ln z}.
$$

**Example:** At $z=0.25$ the posterior mean is $0.75/\ln 4\approx 0.541$.

**Intuition:** A wide interval spreads its probability thinly, so it gives each single point a low density.

**Next follow-up:** What is the maximum likelihood estimate of $A$ from one draw?

**Answer:** It is $\hat a=z$, because $1/a$ is largest at the smallest allowed $a$. It is always too low, since $E[\hat a\mid a]=a/2$. The estimate $2z$ is unbiased, but it can exceed 1.

## Concept 8: Fixing the upper end versus redrawing both

**One breath:** Part 3 fixes $A$ first and then draws below it. Conditioning independent $X$ and $A$ on $X<A$ is a different experiment, because it favors large values of $A$.

**Math:** Given $A=a$, the event $X<A$ has probability $a$. After conditioning on that event, $A$ has density $2a$ instead of 1. For the kept $X$,

$$
f_{X\mid X<A}(x)=\int_x^1 2a\cdot\frac1a\,da=2(1-x),\qquad E[X\mid X<A]=\frac13.
$$

In part 3 the density is $-\ln z$ and the mean is $1/4$.

**Intuition:** The kept $X$ is the smaller of two independent uniforms, so its mean is $1/3$. In part 3 a small $A$ is never thrown away, so it pulls the mean of $Z$ down.

**Next follow-up:** Does this contradict part 1?

**Answer:** It does not. For each fixed $a$, the draw is $U(0,a)$ in both experiments. The two experiments differ only in the weights they give to the values of $a$.

## Concept 9: Products of uniforms and the log transform

**One breath:** $-\ln U$ is exponential with rate 1. A product of $n$ uniforms becomes a sum of $n$ exponentials, which is a Gamma variable with shape $n$.

**Math:** First, $P(-\ln U>t)=P(U<e^{-t})=e^{-t}$ for $t\ge 0$. Let $Z_n=U_1\cdots U_n$ and $L=-\ln z$ for $0<z<1$. Then

$$
P(Z_n\le z)=P(\text{Gamma}(n,1)\ge L)=z\sum_{k=0}^{n-1}\frac{L^k}{k!},\qquad f_{Z_n}(z)=\frac{L^{\,n-1}}{(n-1)!}.
$$

With $n=2$ this gives $z(1-\ln z)$ and $-\ln z$, which match part 3.

**Intuition:** Each factor adds an independent exponential step on the log scale. In a rate 1 Poisson process, the sum measures the waiting time to the $n$th arrival. Fewer than $n$ arrivals by time $L$ means that the sum is above $L$.

**Next follow-up:** How does a typical product compare with the mean product?

**Answer:** The mean is $2^{-n}$. A typical value is near $e^{-n}$, because $-\ln Z_n$ divided by $n$ tends to 1. Rare large products hold up the mean, and repeated random growth factors show the same effect.

## Concept 10: Simulating the truncated uniform

**One breath:** Part 1 justifies rejection sampling, where you draw $U(0,1)$ until the value is below $a$. Scaling as $aU$ gives the same distribution with one draw.

**Math:** Each trial is accepted with probability $a$, so the number of trials is geometric with mean $1/a$. Scaling works because $P(aU\le x)=x/a$ on $[0,a]$.

**Intuition:** The two methods give the same distribution but different values. Rejection keeps the original draw, and scaling moves every draw.

**Next follow-up:** What is the expected number of trials when $A\sim U(0,1)$ is drawn once and then held fixed?

**Answer:** It is infinite, because

$$
E[1/A]=\int_0^1\frac{da}{a}=\infty.
$$

Every run still ends with probability 1. Rare tiny values of $A$ cause very long runs. If you redraw both variables on each trial, the acceptance rate is $1/2$ and the mean is 2 trials, but you then sample the different distribution in Concept 8.

## Rapid fire

1. **What is $P(X<0.2\mid X<0.5)$ for $X\sim U(0,1)$?** It is $0.4$.
2. **What is the mean of $X$ given $X<a$?** It is $a/2$.
3. **What is the variance of $X$ given $X<a$?** It is $a^2/12$.
4. **What is the mean of $X$ given $X>a$?** It is $(1+a)/2$.
5. **What is $P(X<Y\mid X<0.5)$ for independent uniforms?** It is $0.75$.
6. **What is $P(X<Y\mid X<0.8,\,Y<0.2)$?** It is $0.2/1.6=0.125$.
7. **What is $P(X<Y\mid X<0.3,\,Y<0.4)$?** It is $1-0.3/0.8=0.625$.
8. **When does the comparison depend only on $a/b$?** It always does, because scaling both variables by the same positive number keeps their order.
9. **What is $E[X\mid X<Y]$ for independent uniforms?** It is $1/3$, the mean of the smaller one.
10. **What is $E[Z]$ in part 3?** It is $1/4$.
11. **What is $\operatorname{Var}(Z)$?** It is $7/144\approx 0.0486$.
12. **What is $f_Z$ at $z=e^{-1}$?** It is 1.
13. **Does an infinite density at 0 cause a problem?** It does not, because $\int_0^1-\ln z\,dz=1$.
14. **What is the distribution of $-\ln U$?** It is exponential with rate 1.
15. **What is the distribution of $-\ln Z$?** It is Gamma with shape 2 and rate 1.
16. **What is the density of a product of three uniforms?** It is $(\ln z)^2/2$ on $(0,1)$.
17. **Is $Z/A$ independent of $A$?** It is, because $Z/A=V$.
18. **Is $Z$ independent of $A$?** It is not, because $Z<A$ always holds.
19. **Is an exponential variable truncated to $T<t$ still exponential?** It is not, because its range is now bounded. The excess $T-t$ given $T>t$ is exponential, by the memoryless property.
20. **Does part 1 change if the condition is $X\le a$?** It does not, because $P(X=a)=0$.
21. **What is the mean number of rejection trials for $a=0.1$?** It is 10.

## What a strong answer sounds like

- The candidate states the conditioning idea, proves it in three lines, and then reuses it.
- The candidate says why independence survives before using it.
- The candidate explains the split at $a=b$ in part 2 and the split at $a=z$ in part 3.
- The candidate checks limits, such as $a=b$ giving $1/2$ and $F_Z(1)=1$.
- The candidate gets $E[Z]$ from the tower rule and uses the density only as a check.
