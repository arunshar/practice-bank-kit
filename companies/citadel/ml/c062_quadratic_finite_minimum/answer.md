# c062 answer bank: when a quadratic function has a finite minimum

**Notation:** $S = \tfrac12(Q + Q^\top)$ is the symmetric part of $Q$. $S \succeq 0$ means positive semidefinite (PSD), and $S \succ 0$ means positive definite (PD). $S^{+}$ is the pseudoinverse. $\operatorname{null}(S)$ and $\operatorname{range}(S)$ are the null space and the column space.

## The answer to say first

The function has a finite minimum exactly when two conditions hold.

$$S \succeq 0 \qquad \text{and} \qquad c \in \operatorname{range}(S).$$

The first condition says that no direction curves down. The second says that no flat direction has a slope. When both hold, one minimizer and the minimum value are

$$x^\star = -\tfrac12 S^{+} c, \qquad f^\star = -\tfrac14\, c^\top S^{+} c .$$

The minimizer is unique exactly when $S \succ 0$.

The reported statement gives a symmetric $Q$, so $S = Q$ there. Say "$Q$ is PSD and $c$ is in the range of $Q$". The interviewer expects both parts. The bank writes $S$ so that the same answer also covers a matrix that is not symmetric.

## Five-minute whiteboard plan

1. Note that $Q$ is symmetric. If it were not, replace it with $S$ and say why this changes nothing.
2. State the two conditions before proving anything.
3. Prove that each condition is necessary by finding a direction where $f$ goes to $-\infty$.
4. Prove sufficiency by completing the square around a stationary point.
5. Finish with uniqueness, the minimum value, and one example such as $f(x) = x_1^2 + x_2$, which is convex but unbounded below.

## 1. Only the symmetric part matters

**One-breath answer:** A scalar equals its own transpose, so $x^\top Q x = x^\top S x$, and the skew part of $Q$ adds nothing.

**Math:** Write $Q = S + K$ with $K = \tfrac12(Q - Q^\top)$ and $K^\top = -K$. Then

$$x^\top K x = (x^\top K x)^\top = x^\top K^\top x = -x^\top K x \;\Rightarrow\; x^\top K x = 0 .$$

The gradient is $\nabla f(x) = (Q + Q^\top)x + c = 2Sx + c$, and the Hessian is $2S$.

**Intuition:** The function only sees the sum $Q_{ij} + Q_{ji}$, because both entries multiply the same product $x_i x_j$.

**Next follow-up:** Can I test the eigenvalues of $Q$ directly?

**Answer:** No, unless $Q$ is symmetric. Case E has $Q = \begin{pmatrix}1 & 4\\ 0 & 1\end{pmatrix}$, and both of its eigenvalues are 1. Its symmetric part has eigenvalues 3 and $-1$, and $f(1,-1) = -2$. Scaling that point sends $f$ to $-\infty$.

## 2. The curvature condition is necessary

**One-breath answer:** If some direction has negative curvature, the quadratic term beats the linear term far out, so $f$ goes to $-\infty$.

**Math:** Suppose $d^\top S d < 0$ for some $d$. Then

$$f(td) = t^2\, d^\top S d + t\, c^\top d \to -\infty \quad \text{as } t \to \infty .$$

**Intuition:** Along any line through the origin, $f$ is a parabola in one variable, or a straight line when the curvature is zero. A parabola that opens downward has no minimum, whatever its linear term is.

**Next follow-up:** Can a clever choice of $c$ rescue an indefinite $S$?

**Answer:** No. The term $t^2$ grows faster than $t$, so $c$ has no effect on this failure.

## 3. The slope condition is necessary

**One-breath answer:** On the null space of $S$ the function is purely linear, and a nonzero linear function has no lower bound.

**Math:** $S$ is symmetric, so $\operatorname{range}(S) = \operatorname{null}(S)^\perp$. Split $c = r + n$ with $r \in \operatorname{range}(S)$ and $n \in \operatorname{null}(S)$. If $c \notin \operatorname{range}(S)$, then $n \neq 0$ and

$$f(-tn) = t^2\, n^\top S n - t\, c^\top n = -t\,\lVert n \rVert^2 \to -\infty .$$

**Intuition:** Picture a trough that is curved across and flat along its length. A tilt along its length makes a ball roll forever. A tilt across it only moves the resting line.

**Next follow-up:** What are equivalent ways to state $c \in \operatorname{range}(S)$?

**Answer:** These statements are equivalent.

- The system $2Sx = -c$ has a solution, so $f$ has a stationary point.
- $c^\top d = 0$ for every $d$ with $Sd = 0$.
- $S S^{+} c = c$.
- $\operatorname{rank}(S) = \operatorname{rank}([S \mid c])$.
- In an eigenbasis of $S$, the component $v_i^\top c$ is zero whenever $\lambda_i = 0$.

## 4. The two conditions are sufficient

**One-breath answer:** The range condition gives a stationary point, and the PSD condition makes every step away from it cost at least zero.

**Math:** Choose $x_0$ with $2Sx_0 = -c$. For any $h$,

$$f(x_0 + h) = f(x_0) + h^\top(2Sx_0 + c) + h^\top S h = f(x_0) + h^\top S h \ge f(x_0).$$

So $x_0$ is a global minimizer.

**Intuition:** This is completing the square. Moving the origin to $x_0$ removes the linear term, and only a nonnegative square remains.

**Next follow-up:** Can you show the whole result in one line with eigenvalues?

**Answer:** Let $S = V\Lambda V^\top$, $y = V^\top x$ and $b = V^\top c$. The problem splits into $n$ separate parabolas.

$$f = \sum_{i=1}^{n} \left(\lambda_i y_i^2 + b_i y_i\right).$$

Each term is bounded below exactly when $\lambda_i > 0$, or when $\lambda_i = 0$ and $b_i = 0$. The minimum of a term with $\lambda_i > 0$ is $-b_i^2/(4\lambda_i)$.

## 5. The minimum value and the set of minimizers

**One-breath answer:** The minimizers form the point $-\tfrac12 S^{+}c$ plus the null space of $S$, and the value is $-\tfrac14 c^\top S^{+} c$.

**Math:** The stationary points solve $2Sx = -c$, so

$$\arg\min f = -\tfrac12 S^{+} c + \operatorname{null}(S).$$

At any minimizer $x_0^\top S x_0 = -\tfrac12 c^\top x_0$, so

$$f^\star = \tfrac12 c^\top x_0 = -\tfrac14\, c^\top S^{+} c .$$

**Intuition:** The bottom of the bowl is a point when every direction curves up. It is a line or a flat subspace when some directions are flat. The pseudoinverse picks the minimizer with the smallest norm.

**Worked check:** Case A gives $x^\star = (1, -1)$ and $f^\star = -\tfrac14\left(\tfrac{16}{2} + \tfrac{4}{1}\right) = -3$. Case B equals $(x_1 + x_2)^2 + 2(x_1 + x_2)$, so its minimum is $-1$ on the whole line $x_1 + x_2 = -1$.

**Next follow-up:** How do the formulas change for $\tfrac12 x^\top Q x + c^\top x$?

**Answer:** The conditions stay the same. The minimizer becomes $-S^{+}c$, and the value becomes $-\tfrac12 c^\top S^{+} c$.

## 6. Bounded below and attained are the same here

**One-breath answer:** A quadratic on $\mathbb{R}^n$ that is bounded below always attains its minimum.

**Math:** Sections 2 and 3 show that if either condition fails, the infimum is $-\infty$. Section 4 shows that if both hold, a minimizer exists. No third case is left.

**Intuition:** A quadratic cannot flatten out toward a level that it never reaches. A function such as $e^{x}$ can, because it has infimum 0 and never equals 0.

**Next follow-up:** Does this hold for polynomials of higher degree?

**Answer:** No. The function $g(x, y) = x^2 + (xy - 1)^2$ has infimum 0. Take $x = 1/k$ and $y = k$, and the value is $1/k^2$. The value 0 would need both $x = 0$ and $xy = 1$, which is impossible.

## 7. Convexity is necessary but not enough

**One-breath answer:** $f$ is convex exactly when $S \succeq 0$, but a convex function can still slide down forever.

**Math:** The Hessian is $2S$, so convexity is the same as $S \succeq 0$. Strict convexity is the same as $S \succ 0$, and for a quadratic that also gives strong convexity with constant $2\lambda_{\min}(S)$. The function $f(x) = x_1^2 + x_2$ is convex and unbounded below.

**Intuition:** Convexity rules out downward curvature. It does not rule out a constant slope.

**Next follow-up:** Is PD necessary for a finite minimum?

**Answer:** No. PD is sufficient for every $c$, because then the range is all of $\mathbb{R}^n$. Many candidates state PD as the full condition. Case B is singular and still has a minimum.

## 8. Testing the conditions on a computer

**One-breath answer:** Symmetrize, take an eigendecomposition, and check that no eigenvalue is below $-\tau$ and that $c$ has no component on the near-zero eigenvectors.

**Math:** Compute $S = V\Lambda V^\top$ and $b = V^\top c$. Use a tolerance such as $\tau = n\,\epsilon\,\max_i|\lambda_i|$, where $\epsilon$ is machine precision. Report unbounded if some $\lambda_i < -\tau$. Also report unbounded if some $|\lambda_i| \le \tau$ has $|b_i|$ above its own tolerance. The cost is $O(n^3)$.

**Intuition:** The exact answer jumps when an eigenvalue crosses zero, so floating point cannot settle borderline cases. For $S = \operatorname{diag}(1, 10^{-6})$ and $c = (0, 1)$ the minimum is $-250{,}000$. The minimum does not exist when $10^{-6}$ becomes 0.

**Next follow-up:** Would Cholesky be enough?

**Answer:** Plain Cholesky succeeds when $S$ is safely PD, and then a finite minimum exists for every $c$. It costs about $n^3/3$ operations. A failure does not separate the singular PSD case from the indefinite case. Use an eigendecomposition or a pivoted $LDL^\top$ factorization there.

## 9. Checking PSD by hand

**One-breath answer:** For a small symmetric matrix, check that every principal minor is nonnegative, or check the signs of the eigenvalues.

**Math:** For $S = \begin{pmatrix} a & b\\ b & d\end{pmatrix}$, PSD means $a \ge 0$, $d \ge 0$ and $ad - b^2 \ge 0$. PD needs only the leading minors to be positive, so $a > 0$ and $ad - b^2 > 0$.

**Intuition:** The principal minors test the function on every subset of coordinates. The leading minors test only some subsets, which is enough for PD and too weak for PSD.

**Next follow-up:** Show that nonnegative leading minors do not prove PSD.

**Answer:** Take $\operatorname{diag}(0, -1)$. Its leading minors are 0 and 0, but the matrix has eigenvalue $-1$.

## 10. The matrix certificate for a lower bound

**One-breath answer:** The bound $f(x) \ge -t$ for all $x$ is the same as one larger matrix being PSD.

**Math:**

$$f(x) + t \ge 0 \;\; \forall x \iff M(t) = \begin{pmatrix} S & c/2 \\ c^\top/2 & t \end{pmatrix} \succeq 0 .$$

The generalized Schur complement says that $M(t) \succeq 0$ exactly when $S \succeq 0$, $c \in \operatorname{range}(S)$ and $t \ge \tfrac14 c^\top S^{+} c$. The first two are our conditions, and the smallest $t$ is $-f^\star$.

**Intuition:** Append a 1 to $x$. Then $f(x) + t$ becomes a pure quadratic form in the longer vector, and the linear term sits in the off-diagonal block.

**Next follow-up:** Why must the matrix be PSD for every last coordinate, when we only need the last coordinate to be 1?

**Answer:** Scaling covers every nonzero last coordinate $s$, because $(z, s)$ gives $s^2\,(f(z/s) + t)$. Continuity then covers $s = 0$.

## 11. The portfolio reading

**One-breath answer:** Mean-variance optimization is finite exactly when every portfolio with zero modeled risk also has zero modeled expected return.

**Math:** Maximize $\mu^\top w - \tfrac{\gamma}{2} w^\top \Sigma w$ with $\gamma > 0$. This matches our problem with $S = \tfrac{\gamma}{2}\Sigma$ and $c = -\mu$. The conditions are $\Sigma \succeq 0$ and $\mu \in \operatorname{range}(\Sigma)$. Then

$$w^\star = \tfrac1\gamma \Sigma^{+}\mu, \qquad \text{best value} = \tfrac{1}{2\gamma}\,\mu^\top \Sigma^{+} \mu .$$

**Intuition:** If $\Sigma w = 0$ and $\mu^\top w > 0$, the model sees a return with no risk. It scales that position without limit. Here $w$ has no budget constraint, so $\mu$ should be read as excess return.

**Next follow-up:** What happens when the covariance comes from fewer days than assets?

**Answer:** With $T$ days and $n \ge T$ assets, the sample covariance has rank at most $T - 1$, so it is singular. The estimated $\mu$ usually has a component in its null space, and the problem is then unbounded. A shrinkage estimate or a ridge term $\delta I$ makes the matrix PD, and position limits also bound the problem. A covariance built from pairwise data can even be indefinite, so it should be repaired to PSD first.

## 12. Least squares always has a minimizer

**One-breath answer:** In least squares the linear term is built from the same matrix as the quadratic term, so the range condition holds automatically.

**Math:** Expand $\lVert X\beta - y\rVert^2 = \beta^\top X^\top X \beta - 2 y^\top X \beta + y^\top y$. So $S = X^\top X \succeq 0$ and $c = -2X^\top y$. Also $\operatorname{range}(X^\top X) = \operatorname{range}(X^\top)$, so $c \in \operatorname{range}(S)$.

**Intuition:** The loss is a squared distance, so it can never go below 0. Bounded below means attained for a quadratic.

**Next follow-up:** What does ridge regression change?

**Answer:** It replaces $X^\top X$ with $X^\top X + \lambda I$, which is PD for $\lambda > 0$. Existence was never the problem. Ridge adds uniqueness and better conditioning.

## 13. What gradient descent does in each case

**One-breath answer:** It converges when both conditions hold and the step is small. It drifts at constant speed when only the slope condition fails, and it blows up exponentially when curvature is negative.

**Math:** The update $x_{k+1} = x_k - \eta(2Sx_k + c)$ splits by eigenvector.

$$y_i^{(k+1)} = (1 - 2\eta\lambda_i)\, y_i^{(k)} - \eta b_i .$$

- **When $\lambda_i > 0$:** The coordinate converges if $0 < \eta < 1/\lambda_i$, so the safe range is $0 < \eta < 1/\lambda_{\max}(S)$.
- **When $\lambda_i = 0$:** The coordinate moves by $-\eta b_i$ on every step, so it stays fixed only if $b_i = 0$.
- **When $\lambda_i < 0$:** The factor $1 - 2\eta\lambda_i$ exceeds 1, so the coordinate grows exponentially unless it starts exactly at its stationary value.

**Intuition:** The two conditions are exactly what rules out the last two kinds of divergence.

**Next follow-up:** Which minimizer does it find when there are many?

**Answer:** The null-space part of the start never changes. From $x_0 = 0$ it finds the minimum-norm minimizer $-\tfrac12 S^{+}c$.

## 14. Equality constraints

**One-breath answer:** Apply the same two conditions after restricting the problem to the feasible directions.

**Math:** Assume that $Ax = b$ is feasible. Let $Ax_0 = b$, and let the columns of $Z$ form a basis of $\operatorname{null}(A)$. Put $x = x_0 + Zy$. A finite minimum exists exactly when

$$Z^\top S Z \succeq 0 \qquad \text{and} \qquad Z^\top(c + 2Sx_0) \in \operatorname{range}(Z^\top S Z).$$

The KKT (Karush-Kuhn-Tucker) conditions say the same thing as one linear system in $x$ and the multiplier $\nu$.

$$\begin{pmatrix} 2S & A^\top \\ A & 0 \end{pmatrix} \begin{pmatrix} x \\ \nu \end{pmatrix} = \begin{pmatrix} -c \\ b \end{pmatrix}.$$

When $S$ is PSD on $\operatorname{null}(A)$, every solution of this system gives a global minimizer. No solution then means that the objective is unbounded below, given that the constraints are feasible. A solution alone is not enough, because it can be a saddle point or a maximum on the feasible set.

**Intuition:** Only directions that stay feasible can cause trouble, so $S$ may be indefinite on the full space.

**Next follow-up:** Give an example where the constraint rescues an indefinite matrix.

**Answer:** Take $f = x_1^2 - x_2^2$ with the constraint $x_2 = 1$. The function becomes $x_1^2 - 1$, and its minimum is $-1$.

## 15. Inequality constraints

**One-breath answer:** On a nonempty polyhedron, a quadratic that is bounded below still attains its minimum. This is the Frank-Wolfe theorem, and it holds even when $S$ is not PSD.

**Math:** For a nonempty $P = \{x : Ax \le b\}$ and $S \succeq 0$, the function is bounded below on $P$ exactly when

$$c^\top d \ge 0 \quad \text{for every } d \text{ with } Ad \le 0 \text{ and } Sd = 0 .$$

**Intuition:** A flat direction hurts only if we can travel along it forever and it slopes down. The equality in the unconstrained condition becomes an inequality, because we may be able to move one way and not the other.

**Next follow-up:** Does attainment survive for any closed convex set?

**Answer:** No. Minimize the linear function $x$ over $\{x > 0,\ xy \ge 1\}$, which is closed and convex. The infimum is 0, and no feasible point reaches it. On a compact set the minimum is always attained, because $f$ is continuous.

## 16. The 90-second proof with eigenvalues

**One-breath answer:** Rotate to the eigenvectors of $Q$, and the problem becomes $n$ separate one-variable problems.

**Math:** Write $Q = V\Lambda V^\top$ with $V$ orthogonal. Set $y = V^\top x$ and $d = V^\top c$. The map from $x$ to $y$ is one to one and onto $\mathbb{R}^n$, so

$$\min_x \; x^\top Q x + c^\top x = \min_y \sum_{i=1}^{n} \left(\lambda_i y_i^2 + d_i y_i\right).$$

| Sign of $\lambda_i$ | $d_i$ | Smallest value of the term |
|---|---|---|
| positive | any | $-d_i^2/(4\lambda_i)$ |
| zero | zero | $0$ |
| zero | nonzero | $-\infty$ |
| negative | any | $-\infty$ |

The sum is finite exactly when every term is finite. So no $\lambda_i$ is negative, and $d_i = 0$ wherever $\lambda_i = 0$. These are $Q \succeq 0$ and $c \in \operatorname{range}(Q)$.

**Intuition:** An orthogonal change of variables only rotates or reflects the picture. It cannot create or remove a lower bound.

**Next follow-up:** Why can you minimize each coordinate on its own?

**Answer:** Each term uses one $y_i$, and no constraint links the coordinates. The minimum of the sum is then the sum of the minima.

## 17. The geometric picture

**One-breath answer:** A PSD matrix gives a bowl that may be flat in some directions, and a negative eigenvalue gives a direction that curves down forever.

**Math:** Along a unit eigenvector $v_i$, the function is $f(tv_i) = \lambda_i t^2 + (c^\top v_i)\, t$.

- **When $Q \succ 0$:** The graph is a bowl (a paraboloid) with one lowest point.
- **When $Q \succeq 0$ is singular and $c \in \operatorname{range}(Q)$:** The graph is a level trough, and the minimizers form a flat subspace.
- **When $Q \succeq 0$ and $c \notin \operatorname{range}(Q)$:** The trough is tilted along its length, so it descends forever.
- **When $Q$ has eigenvalues of both signs:** The graph is a saddle.
- **When $Q \preceq 0$ and $Q \neq 0$:** The graph is a dome, or a ridge when some directions are flat.

**Intuition:** The matrix sets the curvature, and $c$ sets the tilt. A tilt moves the bottom of a bowl but cannot stop a downward curve.

**Next follow-up:** What do the level sets look like when $Q \succ 0$?

**Answer:** They are ellipsoids centered at $x^\star$. The half-length of each axis is proportional to $1/\sqrt{\lambda_i}$, so a large condition number gives long thin ellipsoids.

## Common mistakes

- **Stating only PSD:** This misses $f(x) = x_1^2 + x_2$, which has no lower bound.
- **Stating PD as necessary:** This wrongly rejects flat directions with no slope, as in case B.
- **Writing $x^\star = -\tfrac12 Q^{-1}c$:** This assumes that $Q$ is invertible, and the problem does not give that.
- **Testing the eigenvalues of a nonsymmetric $Q$:** Case E shows that this fails.
- **Stopping at a zero gradient:** A stationary point of an indefinite quadratic is a saddle point.

## Rapid-fire

1. **What are the two conditions?** They are $S \succeq 0$ and $c \in \operatorname{range}(S)$, where $S$ is the symmetric part of $Q$.
2. **What is the gradient for a general $Q$?** It is $(Q + Q^\top)x + c$.
3. **What is the Hessian?** It is $Q + Q^\top = 2S$.
4. **When is the minimizer unique?** It is unique exactly when $S \succ 0$.
5. **What happens when $Q = 0$?** The minimum is finite only if $c = 0$, and then every $x$ is a minimizer.
6. **What happens when $c = 0$?** The minimum is 0 if $S \succeq 0$, and otherwise $f$ is unbounded below.
7. **What if $Q$ is skew-symmetric?** Then $S = 0$ and $f(x) = c^\top x$, so we need $c = 0$.
8. **What is the condition in one dimension?** For $qx^2 + cx$ we need $q > 0$, or $q = 0$ and $c = 0$.
9. **What is the minimum value?** It is $-\tfrac14 c^\top S^{+} c$.
10. **Can the minimum value be positive?** No, because $f(0) = 0$.
11. **When is the minimum exactly 0?** It is 0 when $S \succeq 0$ and $c = 0$, because $c^\top S^{+}c > 0$ for any nonzero $c$ in the range.
12. **Does adding a constant to $f$ matter?** No. It shifts the value and leaves the conditions and minimizers unchanged.
13. **For which $S$ is the minimum finite for every $c$?** This holds exactly when $S \succ 0$.
14. **If $S$ is PSD with rank $r$, what is the dimension of the set of good $c$?** It is $r$, because the good $c$ form $\operatorname{range}(S)$.
15. **If $S$ is singular PSD and $c$ is drawn from a continuous density, is the minimum finite?** No, with probability 1, because $\operatorname{range}(S)$ has measure zero.
16. **Is $B^\top B$ always PSD?** Yes, because $x^\top B^\top B x = \lVert Bx \rVert^2$.
17. **When does $f$ have a finite maximum?** It does when $-S \succeq 0$ and $c \in \operatorname{range}(S)$.
18. **Can $f$ have both a finite minimum and a finite maximum?** Only if $S = 0$ and $c = 0$, so $f$ is constant.
19. **Can a quadratic have a local minimum that is not global?** No. A local minimum forces a zero gradient and $S \succeq 0$, and then it is global.
20. **What does adding $\delta \lVert x \rVert^2$ do?** It shifts every eigenvalue up by $\delta$, so any $\delta > -\lambda_{\min}(S)$ makes the matrix PD.
21. **How does the minimum behave as a flat eigenvalue goes to 0 from above?** It goes to $-\infty$ like $-b_i^2/(4\lambda_i)$ when $b_i \neq 0$.
22. **How do you solve for the minimizer when $S \succ 0$?** Solve $2Sx = -c$ with Cholesky, or use conjugate gradient when $S$ is large and sparse.
23. **What is the KKT system with $Ax = b$?** It is $2Qx + A^\top\nu = -c$ together with $Ax = b$, for a symmetric $Q$.
24. **Can an indefinite $Q$ give a finite constrained minimum?** Yes, if $Q$ is PSD on $\operatorname{null}(A)$ and the linear term meets the range condition there.
25. **What is the problem in the rotated coordinates?** It is $\min_y \sum_i (\lambda_i y_i^2 + d_i y_i)$ with $y = V^\top x$ and $d = V^\top c$.
26. **Does the KKT matrix need to be PSD?** No. It is indefinite whenever $A \neq 0$, and the test uses $Z^\top Q Z$.

## A 45-second spoken answer

"Only the symmetric part of Q matters, so I call it S. The minimum is finite exactly when S is positive semidefinite and c lies in the range of S. If S has a negative direction, the squared term sends the function to minus infinity. If c has a component in the null space of S, the function is linear along that component and also goes to minus infinity. If both hold, I can solve two S x equals minus c. Moving away from that point by h adds h transpose S h, which is never negative, so the point is a global minimizer. It is unique when S is positive definite. Otherwise the minimizers form that point plus the null space, and the value is minus one quarter c transpose S-pseudoinverse c."
