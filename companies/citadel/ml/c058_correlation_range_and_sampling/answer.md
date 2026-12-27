# c058 answers: Range of a correlation, and turning uniform samples into another distribution

The report gives the two questions, one follow-up and short solution notes. The solutions below are the standard ones. Most of the other follow-ups were chosen for practice.

## What to say first

**Part A:** The range for 0.8 and 0.9 is about $[0.4585, 0.9815]$. In general it is $ab \pm \sqrt{(1-a^2)(1-b^2)}$, because a correlation matrix must be positive semidefinite.

**Part B:** I use the inverse CDF when it is easy to compute. For the normal I use Box-Muller, which draws a random radius and a random angle.

## Part A: the range of a correlation

### 1. The range itself

**One-breath answer:** Standardize the variables and split $Y$ and $Z$ into a part along $X$ and a leftover part. The leftovers can have any correlation from $-1$ to $1$, and that gives the whole range.

**Math:** Give all three variables mean 0 and variance 1. Then write

$$
Y = aX + \sqrt{1-a^2}\,E_Y, \qquad Z = bX + \sqrt{1-b^2}\,E_Z,
$$

where $E_Y$ and $E_Z$ have mean 0, variance 1 and zero correlation with $X$. Let $s=\operatorname{corr}(E_Y,E_Z)$. The cross terms vanish, so

$$
\operatorname{corr}(Y,Z) = ab + s\sqrt{(1-a^2)(1-b^2)}, \qquad -1\le s\le 1.
$$

Therefore

$$
ab-\sqrt{(1-a^2)(1-b^2)} \;\le\; \operatorname{corr}(Y,Z) \;\le\; ab+\sqrt{(1-a^2)(1-b^2)}.
$$

If $|a|=1$ or $|b|=1$, one leftover part is zero and the range is the single point $ab$.

**Every value occurs:** Take $X$, $E_Y$ and $W$ as independent standard normals. Set $E_Z = sE_Y+\sqrt{1-s^2}\,W$ for any $s$ in $[-1,1]$. This construction reaches each value in the range, including both ends.

**Intuition:** $X$ forces the amount $ab$ of shared movement. The remaining movement in $Y$ and $Z$ is free, and it can agree fully or oppose fully.

**Reported numbers:** With $a=0.8$ and $b=0.9$,

$$
0.72\pm\sqrt{0.36\times0.19}=0.72\pm\sqrt{0.0684}\approx0.72\pm0.2615 .
$$

The range is about $[0.4585, 0.9815]$. The lower end is positive, which agrees with $a^2+b^2=1.45>1$.

**Worked number:** With $a=0.8$ and $b=0.6$, the center is $0.48$ and the half-width is $0.6\times 0.8=0.48$. The range is $[0, 0.96]$.

**Next follow-up:** What does $s$ mean? It is the partial correlation of $Y$ and $Z$ given $X$:

$$
\rho_{YZ\cdot X}=\frac{\rho_{YZ}-ab}{\sqrt{(1-a^2)(1-b^2)}}.
$$

The range says only that this partial correlation lies in $[-1,1]$.

### 2. The matrix argument

**One-breath answer:** The variance of any weighted sum is at least zero, so the correlation matrix is positive semidefinite. Its determinant is then at least zero, and that is a quadratic condition on the unknown.

**Math:** Let $r=\operatorname{corr}(Y,Z)$ and

$$
R=\begin{pmatrix}1&a&b\\a&1&r\\b&r&1\end{pmatrix}, \qquad
\det R = 1+2abr-a^2-b^2-r^2 .
$$

Completing the square gives

$$
\det R\ge 0 \iff (r-ab)^2 \le (1-a^2)(1-b^2).
$$

**Why the determinant is enough:** A symmetric matrix is positive semidefinite when all its principal minors are at least zero. The $1\times1$ minors equal 1. The $2\times2$ minors are $1-a^2$, $1-b^2$ and $1-r^2$. The first two hold by assumption, and $|r|\le1$ follows from the range by Cauchy-Schwarz on $(a,\sqrt{1-a^2})$ and $(b,\sqrt{1-b^2})$.

**Careful:** The determinant alone does not prove positive semidefiniteness. For $a=b=r=2$ it equals 5, yet no correlation can be 2. State that every entry lies in $[-1,1]$.

**Check at the edge:** With $a=b=1$, the determinant is $1+2r-2-r^2=-(r-1)^2$. It is at least zero only when $r=1$.

**Intuition:** A value of $r$ outside the range would let you build a weighted sum with negative variance.

**Next follow-up:** Is every positive semidefinite matrix with unit diagonal a real correlation matrix? Yes. Factor it as $R=LL^\top$ and set $V=LG$ with $G$ a vector of independent standard normals. The covariance of $V$ is $R$.

### 3. The geometric argument

**One-breath answer:** Centered variables behave like vectors, and correlation is the cosine of the angle between them. The angle from $Y$ to $Z$ lies between the difference and the sum of their angles to $X$.

**Math:** Let $a=\cos\alpha$ and $b=\cos\beta$ with both angles in $[0,\pi]$. The range is then

$$
\cos(\alpha+\beta)\;\le\;\operatorname{corr}(Y,Z)\;\le\;\cos(\alpha-\beta).
$$

The left bound also holds when $\alpha+\beta>\pi$. The largest possible angle is then $2\pi-\alpha-\beta$, which has the same cosine. The cosine addition formula turns these into $ab\mp\sqrt{(1-a^2)(1-b^2)}$.

**Intuition:** Fix a pole $X$. The vector $Y$ lies on a circle at angle $\alpha$ from the pole, and $Z$ lies on a circle at angle $\beta$. The extremes occur when all three vectors share one plane.

**Next follow-up:** What does equality mean for the data? The three vectors are linearly dependent, so $\det R=0$. One variable is then an exact linear function of the other two when $|a|,|b|<1$.

### 4. Is positive correlation transitive?

**One-breath answer:** No. Two positive correlations force a third positive one only when $a^2+b^2>1$.

**Math:** For $a,b>0$ the lower end is positive exactly when

$$
a^2b^2>(1-a^2)(1-b^2)\iff a^2+b^2>1 .
$$

When both equal $\rho>0$, the range is $[2\rho^2-1,\,1]$. The lower end is positive only when $\rho>1/\sqrt2\approx0.707$.

**Intuition:** $Y$ can share one half of $X$ while $Z$ shares the other half. Take $X=Y+Z$ with $Y$ and $Z$ independent and of equal variance. Then $a=b=0.707$ and $\operatorname{corr}(Y,Z)=0$.

**Next follow-up:** If you must guess $\operatorname{corr}(Y,Z)$ from $a$ and $b$ alone, what do you say? I guess $ab$, the center of the range. It is exact when the partial correlation given $X$ is zero, as in a one-factor model whose residuals are uncorrelated.

### 5. Many variables with one common correlation

**One-breath answer:** For $n$ variables with the same pairwise correlation $\rho$, the lowest value is $-1/(n-1)$.

**Math:** The sum of $n$ standardized variables has variance

$$
\operatorname{Var}\Big(\sum_i X_i\Big)=n+n(n-1)\rho\ge0 \quad\Rightarrow\quad \rho\ge-\frac{1}{n-1}.
$$

The matrix $(1-\rho)I+\rho\,\mathbf{1}\mathbf{1}^\top$ has eigenvalue $1+(n-1)\rho$ once and $1-\rho$ repeated $n-1$ times. The bound is therefore sufficient as well as necessary.

**Intuition:** Two variables can be exact opposites. Many variables cannot all oppose each other.

**Next follow-up:** Which variables reach the bound? Take independent, equal-variance variables and subtract their average from each one. The results sum to zero and have pairwise correlation $-1/(n-1)$.

### 6. Fixed marginal distributions

**One-breath answer:** The formula assumes free marginals. Fixed marginals can make the reachable range smaller, because some shapes cannot be linear functions of each other.

**Math:** For a pair with CDFs $F$ and $G$, the highest correlation comes from $(F^{-1}(U),G^{-1}(U))$. The lowest comes from $(F^{-1}(U),G^{-1}(1-U))$. For the lognormals $e^{N}$ and $e^{2N}$ with $N$ standard normal, the limits are

$$
\rho_{\max}=\frac{e^{2}-1}{\sqrt{(e-1)(e^4-1)}}\approx0.666,\qquad
\rho_{\min}=\frac{e^{-2}-1}{\sqrt{(e-1)(e^4-1)}}\approx-0.090 .
$$

**Intuition:** Correlation 1 requires an exact linear relation. Two lognormals of different shape cannot have one.

**Next follow-up:** For which marginals is the three-variable formula always exact? It is exact for jointly normal variables, because every positive semidefinite $R$ defines a normal vector.

### 7. When estimates break the constraint

**One-breath answer:** Correlations from one complete dataset always satisfy the constraint. Violations appear when each pair uses different dates, or when someone sets entries by hand.

**Math:** With complete data, the sample matrix is $\hat R=\frac1T\tilde X^\top\tilde X$ for standardized columns, so $w^\top\hat Rw=\frac1T\|\tilde Xw\|^2\ge0$. Pairwise deletion removes this structure.

**Fixes:**

- Use the same complete rows for every pair, if enough rows remain.
- Clip negative eigenvalues to zero and rescale the diagonal back to 1.
- Compute the nearest correlation matrix with alternating projections.
- Shrink toward a valid target: $(1-\lambda)\hat R+\lambda I$. For a unit diagonal, the smallest eigenvalue becomes $(1-\lambda)\lambda_{\min}+\lambda$.

**Intuition:** A negative eigenvalue describes a portfolio with negative variance, and an optimizer will put weight on it.

**Next follow-up:** Why shrink when the matrix is already valid? Very small eigenvalues are mostly noise when $T$ is close to $n$. The inverse in a mean-variance problem magnifies that noise.

### 8. Three variables with every correlation equal to -1/2

This is the reported follow-up.

**One-breath answer:** Take three unit vectors in a plane at 120 degrees from each other. Turn the two plane coordinates into two independent standard normals.

**Math:** With a common correlation $\rho$,

$$
\det R=1+2\rho^3-3\rho^2=(1-\rho)^2(1+2\rho).
$$

At $\rho=-1/2$ the determinant is zero. The eigenvalues are $0, 1.5, 1.5$, so $R$ is valid and has rank 2. With independent standard normals $G_1$ and $G_2$, set

$$
X=G_1,\qquad Y=-\tfrac12G_1+\tfrac{\sqrt3}{2}G_2,\qquad Z=-\tfrac12G_1-\tfrac{\sqrt3}{2}G_2 .
$$

Each has variance 1, each pair has covariance $-1/2$, and $X+Y+Z=0$.

**Intuition:** The three vectors sum to zero, so each variable is the exact negative of the sum of the other two.

**A version with no normals:** Roll a fair three-sided die, and let $X$, $Y$ and $Z$ indicate the three faces. Each has variance $2/9$, and each pair has covariance $-1/9$. Every correlation is therefore $-1/2$.

**Next follow-up:** Can all three correlations be lower than $-1/2$? No. The variance of the sum of the standardized variables would be $3+6\rho<0$.

## Part B: from uniform draws to another distribution

### 9. Inverse-CDF sampling

**One-breath answer:** Apply the inverse CDF of the target to a uniform draw. The result has exactly the target distribution.

**Math:** Define $F^{-1}(u)=\inf\{x: F(x)\ge u\}$. Then $F^{-1}(u)\le x\iff u\le F(x)$, so

$$
P\big(F^{-1}(U)\le x\big)=P\big(U\le F(x)\big)=F(x).
$$

For the exponential with rate $\lambda$, $F(x)=1-e^{-\lambda x}$ and

$$
X=-\frac{\ln(1-U)}{\lambda}.
$$

At $U=0.5$ and $\lambda=1$ this gives $0.6931$.

**Intuition:** Pick a random height on the vertical axis of the CDF plot and read across to the curve. Steep parts of the curve catch more heights, and steep parts have high density.

**Next follow-up:** How do you handle a discrete distribution? The same formula works. Build cumulative weights and binary search for $U$, which costs $O(\log k)$ per draw. The alias method costs $O(k)$ to set up and $O(1)$ per draw.

### 10. Box-Muller for the normal

**One-breath answer:** Two independent normals form a point in the plane with a uniform angle and an exponential squared radius. Both are easy to draw from uniforms.

**Math:** With independent $U_1,U_2$, set

$$
R=\sqrt{-2\ln U_1},\quad \Theta=2\pi U_2,\quad N_1=R\cos\Theta,\quad N_2=R\sin\Theta .
$$

**Proof:** $R^2=-2\ln U_1$ is exponential with mean 2, so $R$ has density $re^{-r^2/2}$ on $r>0$. The angle is independent with density $1/(2\pi)$. The change to Cartesian coordinates has $r\,dr\,d\theta=dx\,dy$, so the joint density is

$$
f(x,y)=\frac{1}{2\pi}\,re^{-r^2/2}\cdot\frac1r=\frac{1}{\sqrt{2\pi}}e^{-x^2/2}\cdot\frac{1}{\sqrt{2\pi}}e^{-y^2/2}.
$$

The density factors, so $N_1$ and $N_2$ are independent standard normals.

**Intuition:** The one-dimensional normal has no elementary CDF. The extra factor $r$ from the area element makes the radius integral elementary in two dimensions.

**The 60-second Jacobian:** Invert the map first:

$$
u_1=e^{-(x^2+y^2)/2},\qquad u_2=\frac{\theta(x,y)}{2\pi},
$$

where $\theta(x,y)$ is the angle of the point $(x,y)$. With $r^2=x^2+y^2$,

$$
\det\frac{\partial(u_1,u_2)}{\partial(x,y)}=\det\begin{pmatrix}-xu_1&-yu_1\\ -\dfrac{y}{2\pi r^2}&\dfrac{x}{2\pi r^2}\end{pmatrix}=-\frac{u_1}{2\pi}.
$$

The uniform density is 1, so the output density is the absolute value of this determinant:

$$
f(x,y)=\frac{1}{2\pi}e^{-(x^2+y^2)/2}.
$$

In the report's words for the two pieces, $R^2$ is exponential with rate $1/2$ and $\Theta$ is uniform on $(0,2\pi)$.

**Worked number:** With $u_1=0.5$ and $u_2=0.125$, the radius is $1.1774$ and the angle is $\pi/4$. Both outputs are $0.8326$.

**Next follow-up:** How do you get mean $\mu$ and variance $\sigma^2$? Return $\mu+\sigma N_1$.

### 11. Why not invert the normal CDF directly?

**One-breath answer:** You can, but $\Phi^{-1}$ has no elementary formula, so you need a numerical approximation. Good rational approximations exist, and libraries use them.

**Math:** The draw is $N=\Phi^{-1}(U)$. The Beasley-Springer-Moro method uses a rational function of $U-\tfrac12$ in the center, where $|U-\tfrac12|<0.42$. In the tails it uses a polynomial in $\ln(-\ln m)$ with $m=\min(U,1-U)$, and it restores the sign by symmetry. Do not recite the coefficients. A Newton step on $\Phi(x)=u$ is $x\leftarrow x-\dfrac{\Phi(x)-u}{\varphi(x)}$.

**Intuition:** Inversion uses one uniform per normal and keeps the order of the inputs. Box-Muller mixes two inputs.

**Next follow-up:** When is inversion the better choice? It suits quasi-Monte Carlo, common random numbers, antithetic pairs with $U$ and $1-U$, and draws from a truncated normal. For truncation to $[l,h]$, use $\Phi^{-1}\big(\Phi(l)+U(\Phi(h)-\Phi(l))\big)$.

### 12. The polar method without sine and cosine

**One-breath answer:** Draw a point in the square, keep it if it falls inside the unit disc, and use its own direction as the random angle.

**Math:** Draw $V_1,V_2$ uniform on $(-1,1)$ and set $S=V_1^2+V_2^2$. Reject unless $0<S<1$. Then

$$
N_i=V_i\sqrt{\frac{-2\ln S}{S}},\qquad i=1,2 .
$$

Given acceptance, $S$ is Uniform(0, 1) and is independent of the direction. The acceptance probability is $\pi/4\approx0.785$.

**Intuition:** $V_i/\sqrt S$ is the cosine or sine of a uniform angle, so no trigonometric call is needed.

**Next follow-up:** Why might Box-Muller still win on a GPU? The polar method has a random number of loop steps, and branching hurts vectorized hardware. Box-Muller does the same work for every draw.

### 13. Rejection sampling

**One-breath answer:** Draw from an easy density $g$ that covers the target after scaling. Keep the draw with probability equal to the ratio of the target to the cover.

**Math:** Find $M$ with $f(x)\le Mg(x)$ for all $x$. Draw $X\sim g$ and accept if $U\le f(X)/(Mg(X))$. Accepted draws have density $f$, because

$$
P(X\in dx,\ \text{accept})=g(x)\frac{f(x)}{Mg(x)}dx=\frac{f(x)}{M}dx .
$$

The acceptance rate is $1/M$ for normalized densities. For a normal target and a Laplace(0, 1) cover, the best constant is $M=\sqrt{2e/\pi}\approx1.315$, so about 76% of draws are accepted.

**Intuition:** Throw points evenly under the cover curve and keep those that also fall under the target curve.

**Next follow-up:** Why does it fail in high dimension? The constant $M$ usually grows exponentially with dimension, so almost every draw is rejected. MCMC or importance sampling is then a better choice, and each has its own cost.

### 14. A uniform point in a disc

**One-breath answer:** Use a uniform angle and the square root of a uniform for the radius.

**Math:** The area within radius $r$ of a unit disc is a fraction $r^2$ of the total, so $F(r)=r^2$ and $r=\sqrt{U}$.

**Intuition:** A plain uniform radius puts too many points near the center, because inner rings have less area.

**Next follow-up:** What is the version for a ball in $d$ dimensions? Normalize a vector of $d$ independent normals for the direction, and use $U^{1/d}$ for the radius.

### 15. Correlated normals, and the link between the two parts

**One-breath answer:** Multiply independent normals by the Cholesky factor of the correlation matrix. The factor exists exactly when the matrix satisfies the range in Part A.

**Math:** For two variables, set $Y=\rho N_1+\sqrt{1-\rho^2}\,N_2$ and $X=N_1$. For the matrix $R$ of concept 2 with $|a|<1$, the factor is

$$
L=\begin{pmatrix}1&0&0\\ a&\sqrt{1-a^2}&0\\ b&\dfrac{r-ab}{\sqrt{1-a^2}}&\sqrt{1-b^2-\dfrac{(r-ab)^2}{1-a^2}}\end{pmatrix}.
$$

The last entry is real exactly when $(r-ab)^2\le(1-a^2)(1-b^2)$.

**Intuition:** Each new variable copies what it must from earlier ones and then adds fresh noise. An impossible correlation would need noise with negative variance.

**Next follow-up:** How do you get correlated uniforms? Apply $\Phi$ to each correlated normal. This is a Gaussian copula. The Pearson correlation changes to $\frac{6}{\pi}\arcsin(\rho/2)$, so $\rho=0.5$ becomes about $0.483$.

### 16. Floating-point problems

**One-breath answer:** Protect the log from zero, and remember that a finite number of random bits limits the tails.

**Math:** Generators often return values in $[0,1)$. Use $\ln(1-U)$, because $1-U$ lies in $(0,1]$. If the smallest nonzero step is $2^{-53}$, the largest Box-Muller radius is $\sqrt{-2\ln2^{-53}}\approx8.57$. With a step of $2^{-32}$ it is only about $6.66$.

**Intuition:** The sampler cannot return a value rarer than its finest uniform step.

**Next follow-up:** Does the tail limit matter? It rarely matters for ordinary averages. It can matter for rare-event risk, where I would sample the tail directly with importance sampling.

### 17. Testing a sampler

**One-breath answer:** Fix the seed, compare moments and quantiles with their known values, and run a goodness-of-fit test. Then test the independence of the paired outputs.

**Math:** The Kolmogorov-Smirnov statistic is $D_n=\sup_x|\hat F_n(x)-F(x)|$, and the 5% critical value is about $1.36/\sqrt n$ for large $n$. For $n$ standard normal draws, the sample mean has standard error $1/\sqrt n$, and the sample variance has standard error about $\sqrt{2/n}$.

**Intuition:** Moments catch gross errors. The CDF test catches a wrong shape. The tails need their own count, because the CDF test is weak there.

**Next follow-up:** Which bug do mean and variance both miss? A sum of 12 uniforms minus 6 has mean 0 and variance 1, but it is not normal. Its excess kurtosis is $-0.1$ and it never leaves $[-6,6]$.

## A short sketch for checking the math

```python
import numpy as np

def corr_range(a, b):
    half = np.sqrt((1 - a * a) * (1 - b * b))
    return a * b - half, a * b + half

def box_muller(u1, u2):
    """Map independent uniforms in [0, 1) to two independent normals."""
    radius = np.sqrt(-2.0 * np.log1p(-u1))  # 1 - u1 is never zero
    angle = 2.0 * np.pi * u2
    return radius * np.cos(angle), radius * np.sin(angle)

def three_normals(a, b, r, n, rng):
    """Columns X, Y, Z with corr(X,Y)=a, corr(X,Z)=b, corr(Y,Z)=r."""
    R = np.array([[1, a, b], [a, 1, r], [b, r, 1.0]])
    L = np.linalg.cholesky(R)  # needs r strictly inside corr_range(a, b)
    u = rng.random((2, 2, n))
    g = np.concatenate([box_muller(u[0, k], u[1, k]) for k in range(2)])
    g = g.reshape(4, n)[:3]
    return (L @ g).T
```

The code uses $1-u_1$ inside the log. The worked example uses $u_1=0.5$, so both forms give the same number there.

## Rapid-fire questions

1. **What is the range of $\operatorname{corr}(Y,Z)$ given $a$ and $b$?** It is $ab\pm\sqrt{(1-a^2)(1-b^2)}$.
2. **What is the range for $a=b=0.9$?** It is $[0.62, 1]$.
3. **What is the range for $a=b=0.5$?** It is $[-0.5, 1]$.
4. **What is the range when $a=0.6$ and $b=0$?** It is $[-0.8, 0.8]$.
5. **What happens when $a=1$?** The range is the single value $b$.
6. **What happens when $a=b=0$?** The range is all of $[-1,1]$.
7. **When do two positive correlations force a third positive one?** They do when $a^2+b^2>1$.
8. **Can three variables all have pairwise correlation $-0.6$?** No, because the lowest common value for three variables is $-0.5$.
9. **What is the width of the range?** It is $2\sqrt{(1-a^2)(1-b^2)}$.
10. **Does zero correlation mean independence?** No. If $X$ is standard normal, then $X$ and $X^2$ have zero correlation and are dependent.
11. **Does rescaling a variable change the range?** No. A positive rescale changes nothing, and a sign flip of $Y$ mirrors the range.
12. **How do you sample an exponential with rate $\lambda$?** Return $-\ln(1-U)/\lambda$.
13. **How do you sample a standard Cauchy?** Return $\tan(\pi(U-\tfrac12))$.
14. **What is the distribution of $F(X)$ when $F$ is the continuous CDF of $X$?** It is Uniform(0, 1). This fact supports calibration checks for probabilistic forecasts.
15. **What is the density of $\sqrt U$?** It is $2x$ on $[0,1]$, which is also the density of the maximum of two uniforms.
16. **How do you sample the maximum of $n$ uniforms with one draw?** Return $U^{1/n}$.
17. **What is the distribution of $-2\ln U$?** It is exponential with mean 2, which is chi-squared with 2 degrees of freedom.
18. **How many uniforms does Box-Muller use per normal?** It uses one per normal, because two uniforms give two normals.
19. **How many uniforms does the polar method use per normal on average?** It uses $4/\pi\approx1.27$.
20. **What is the acceptance rate of rejection sampling?** It is $1/M$ when both densities are normalized.
21. **Can you reuse one uniform for both the radius and the angle?** No. The two must be independent, or the output is not a pair of independent normals.
22. **How do you simulate a fair coin from a coin of unknown bias?** Flip twice, return the first flip if the two differ, and otherwise repeat.
23. **What is the range for $a=0.8$ and $b=0.9$?** It is about $[0.4585, 0.9815]$.
24. **What is the rank of the matrix when all three correlations are $-1/2$?** It is 2, because the eigenvalues are $0, 1.5, 1.5$.
25. **What is $X+Y+Z$ for standardized variables with all correlations $-1/2$?** It is zero with probability 1, because its variance is zero.
26. **What is the absolute Jacobian determinant of the inverse Box-Muller map?** It is $e^{-(x^2+y^2)/2}/(2\pi)$.
27. **What is the rate of the exponential variable $R^2$?** The rate is $1/2$, so the mean is 2.
28. **Which rational approximation computes $\Phi^{-1}$?** The Beasley-Springer-Moro method is one.

## How to run this round

- **Clarify first:** Ask whether the marginals are free, and ask which target distribution they want.
- **Lead with one proof:** Use the residual argument for Part A, because it gives the bound and the construction together. Offer the matrix or angle view if asked.
- **Check a simple case aloud:** Try $a=b=0$, then $a=1$. Both answers are obvious, so they catch algebra errors.
- **Name the general rule before the special trick:** State inverse-CDF sampling, say why the normal needs more, and then derive Box-Muller.
- **Read for speed:** The report's preparation advice names three problem books: 50 Challenging Problems in Probability, Heard on the Street, and A Practical Guide to Quantitative Finance Interviews. It says these screens draw on such puzzles at a quick spoken pace.
- **Connect the parts:** The Cholesky factor in concept 15 uses both answers, and it is a strong way to finish.
- **Prepare the close:** Rehearse a 90-second answer on why Citadel GQS and why quant research. One report says that this close was graded harder than the math.
