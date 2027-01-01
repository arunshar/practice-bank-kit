# u008: Minimize a convex function by probing it

**Clarifying questions:**

- Does `eps` bound the error in $x$ or the error in $F(x)$? I assume $x$.
- Can I call the derivative, or only $F$?
- Can the minimum be flat, and is any minimizer acceptable then?
- Is the domain real or integer? For integers, how do we break ties?
- Is `F` noisy? A noisy `F` breaks every method that compares two values.

**Brute force:** Evaluate a grid with spacing `eps` and return the best point. A minimizer lies somewhere between the two neighbors of the best grid point, so the error is at most `eps`. This costs about $(b-a)/\text{eps}$ calls, which is 1,000,000 calls for width 1 and `eps = 1e-6`.

**Optimal approach:** Take two interior points $x_1 < x_2$.

- If $F(x_1) < F(x_2)$, no minimizer lies to the right of $x_2$. A convex function that has started to rise keeps rising. Keep $[a, x_2]$.
- If $F(x_1) > F(x_2)$, keep $[x_1, b]$ for the same reason.
- If they are equal, a minimizer lies in $[x_1, x_2]$. Both choices keep that part, so either is safe.

Plain ternary search puts the points at one third and two thirds. It pays two calls to keep $2/3$ of the interval. Golden-section search places the points so that the surviving one is already in the right position for the next round. The kept share $r$ must satisfy $r^2 = 1 - r$, so $r = (\sqrt5 - 1)/2 \approx 0.618$. Each round after the first then costs one call.

Stop when the interval is no wider than $2\,\text{eps}$ and return its midpoint. Every point of the interval, including a minimizer, is then within `eps`.

| Method (width 1, `eps = 1e-6`) | Calls | Kept share per call |
|---|---|---|
| Ternary search | 66 | $\sqrt{2/3} \approx 0.816$ |
| Golden section | 29 | $0.618$ |
| Bisection on the sign of $F'$ | 19 calls to $F'$ | $0.5$ |

I measured these counts by running the methods.

**Why it is optimal:** The bound covers methods that only compare function values. Let $L_n$ be the longest interval that $n$ calls can always shrink to length 1, with $L_0 = L_1 = 1$.

1. Let $x_1 < x_2$ be the first two probes. An adversary may put the minimizer left of $x_1$. No probe lies strictly inside that part yet, so $x_1 - a \le L_{n-2}$.
2. It may also put the minimizer right of $x_1$. That part already holds the probe $x_2$, so $b - x_1 \le L_{n-1}$.
3. Adding the two gives $L_n \le L_{n-1} + L_{n-2}$. So $L_n \le F_{n+1}$, a Fibonacci number.
4. Convexity does not weaken the adversary. For any ranking of the probes that falls and then rises, we can assign values from the lowest rank outward and make each new one large enough for the slopes to keep growing. The result is convex.

Golden section shrinks the interval by $\varphi^{\,n-1}$ with $n$ calls, where $\varphi \approx 1.618$. The best possible factor is $F_{n+1} \approx \varphi^{\,n+1}/\sqrt5$, which is only about 17% larger. That gap is worth at most one call.

A method that uses the actual values can beat this on smooth functions. Brent's method fits a parabola through three points and falls back to golden section when the fit is poor. I would mention it, and I would not code it unless asked.

**Complexity:** Golden section makes about $\log_{1.618}\frac{b-a}{2\,\text{eps}} + 1$ calls and uses $O(1)$ memory.

**Variants:**

- **Evaluation budget:** Run the same loop and stop after $n$ calls. The error is at most $\frac{b-a}{2} \cdot 0.618^{\,n-1}$, which is about $4.3 \cdot 10^{-7}(b-a)$ for 30 calls. Ternary search with 30 calls reaches only about $10^{-3}(b-a)$.
- **Derivative available:** Look at the sign of $F'(\text{mid})$. A positive slope means go left, a negative slope means go right, and zero means stop. This also works at a corner if the callable returns any subgradient.
- **Integer interval:** Compare $g(\text{mid})$ with $g(\text{mid}+1)$. If $g(\text{mid}) \le g(\text{mid}+1)$, set `hi = mid`, and otherwise set `lo = mid + 1`. A tie means that both are minimal, so this returns the smallest minimizer. It needs at most $2\lceil\log_2 n\rceil$ calls, which is 40 for a million integers.
- **Integer interval with fewer calls:** Fibonacci search is the integer form of golden section. It pads the range on the right to one less than a Fibonacci number, and padded positions count as infinity without a call. It needs 29 calls for a million integers.
- **Integer rectangle, any convex function:** Fix each value on the shorter side and search along the longer side. Every row and column of a convex function is convex, so each search is safe. The cost is $O(\min(W,H)\log\max(W,H))$ calls.
- **Integer rectangle, fast version:** Search over $x$, and find the best $y$ with an inner search for each probed $x$. The cost is $O(\log W \log H)$ calls, and I measured 1,680 calls for a million by a million. It needs the extra assumption in follow-up 2.
- **Quadratic, machine learning round:** For $f(x) = \frac12 x^\top A x - b^\top x$ with $A$ symmetric positive definite, use this order.
  1. Setting the gradient $Ax - b$ to zero gives $x^* = A^{-1}b$. Solve it with a Cholesky factorization, which costs $O(d^3)$. Do not form the inverse.
  2. Gradient descent multiplies the error by $I - \eta A$ each step. It converges for every start exactly when $0 < \eta < 2/L$, where $L$ is the largest eigenvalue and $\mu$ is the smallest.
  3. The best fixed step is $\eta = 2/(L+\mu)$, and the error then shrinks by $\frac{\kappa-1}{\kappa+1}$ per step with $\kappa = L/\mu$. Bad scaling makes $\kappa$ large, so feature scaling or preconditioning helps.
  4. Newton's method reaches $x^*$ in one step because the Hessian is constant, but that step is the same linear solve.
  5. Conjugate gradient needs only products $Av$ and ends in at most $d$ steps in exact arithmetic. It suits a large sparse $A$.
  6. If $A$ has a negative eigenvalue, there is no minimum without constraints.
  7. In one dimension on $[a,b]$ with $p > 0$, the answer is $-q/(2p)$ clipped to the interval. `minimize_quadratic` also covers $p = 0$.

**Follow-ups:**

1. **Value-only search or Newton's method:** Golden section needs only values and convexity, handles corners, and gains a fixed factor per call. Newton uses $x - F'(x)/F''(x)$ and roughly doubles the number of correct digits per step near a minimum where $F'' > 0$. It needs two derivatives, and it can diverge. For $F(x) = \sqrt{1+x^2}$ the step maps $x$ to $-x^3$, which diverges when $|x| > 1$. The robust choice keeps a bracket and falls back to bisection when a step leaves it or does not halve the previous step. For $e^x - 3x$ on $[0,5]$ with `eps = 1e-10`, my version took 8 slope calls and plain bisection took 35. Newton also pays for curvature calls.

2. **From the interval to the rectangle:** Define $h(x) = \min_y f(x,y)$. If $y$ ranges over the reals, $h$ is convex. If $y$ must be an integer, $h$ can fail to be convex or even unimodal, although $f$ is strictly convex. Take $f = 100(x-2y)^2 + (x-6)^2$ on $0..10$ by $0..5$. Then $h$ is 36, 125, 16, 109, 4, 101, 0, 101, 4, 109, 16. The nested search returns $(8,4)$ with value 4, while the answer is $(6,3)$ with value 0. Checking the eight neighbors of $(8,4)$ does not reveal the error, because $(6,3)$ is two columns away.

   The fast version is safe when $f$ is separable. It is also safe for a quadratic part $\alpha x^2 + 2\beta xy + \gamma y^2$ with $|\beta| \le \min(\alpha, \gamma)$. The proof compares the best points in columns $x$ and $x+2$, whose $y$ values differ by $d$.
   - If $d$ is even, their midpoint is an integer point in column $x+1$, and ordinary convexity gives $2h(x+1) \le h(x) + h(x+2)$.
   - If $d$ is odd, use the two integer points half a unit above and below the midpoint. The same inequality needs $\alpha + \beta d + \gamma\frac{d^2-1}{4} \ge 0$. For $|d| = 1$ this is $\alpha \ge |\beta|$. For $|d| \ge 3$ it follows from $\frac{d^2-1}{4} \ge |d|-1$ and $|\beta||d| \le \alpha + \gamma(|d|-1)$.

   Without such a promise, I use the version that scans the shorter side.

3. **SGD on a bounded domain:** Take the stochastic step and then project back onto the domain. For a box, the projection clips each coordinate, as `descend_in_box` shows with exact gradients. With noisy gradients, a constant step leaves the iterate moving around in a region near the optimum. A step that decays like $1/\sqrt t$, together with averaging the iterates, gives an expected gap of $O(1/\sqrt T)$ for a convex function with bounded gradients. Clip after the step. Clipping the gradient is a different operation.

4. **Line search inside an optimizer:** Given a descent direction $d$, minimize $\phi(t) = f(x + td)$, which is convex in $t$ when $f$ is convex. First find an upper bound for $t$ by doubling it until $\phi$ stops falling, and then run golden section. An exact search is usually a waste because the next direction changes anyway. Backtracking is the common choice. It starts from $t = 1$ and halves $t$ until $\phi(t) \le \phi(0) + c\,t\,\nabla f(x)^\top d$ with a small $c$ such as $10^{-4}$. With minibatches, $\phi$ is noisy, so deep learning mostly uses step-size schedules.

5. **Two equal probes:** For a convex function, equal values at $x_1 < x_2$ place a minimizer inside $[x_1, x_2]$, so either choice is correct. This fails for a function that is only unimodal and has a flat stretch away from its minimum. Two equal probes on that stretch say nothing about the direction, and finding the minimum may then require a scan.

**Pitfalls:**

- **Float limits:** Values near a smooth minimum differ by about $\frac12F''\cdot(x-x^*)^2$. Once that drops below the rounding error of $F$, comparisons are random. For $(x-0.3)^2 + 1$ with `eps = 1e-13`, the run missed by about $10^{-8}$. Asking for much less than $10^{-8}$ relative accuracy needs a derivative.
- **Reused probe:** Swapping the wrong pair of saved values after a cut is the usual golden-section bug. Update the end, then the kept probe, then its value, and only then compute the new probe.
- **Very small eps:** An `eps` below the float spacing causes an endless loop unless you stop when the probes no longer sit strictly inside the interval.
- **Integer ternary search:** When `hi - lo < 3`, the step `(hi - lo) // 3` is 0, so the left probe sits on `lo`. Setting `lo` to that probe then removes nothing, and the loop can run forever. Stop at that size and finish with a short scan. The neighbor comparison avoids this problem.
- **NaN:** Every comparison with NaN is false, so the search silently goes one way. The code raises `ValueError`.
- **Uniqueness claim:** Strict convexity does not make the integer minimizer unique, so state a tie rule.

**How to say it in the interview:**

1. "I will confirm that the error is measured in $x$, that calls are the cost, and that I cannot use a derivative."
2. "Two interior probes let me drop one end of the interval, because a convex function that starts rising never falls again."
3. "Ternary search works with two calls per round. Golden section reuses one probe, so it needs about 29 calls where ternary needs 66."
4. "I stop at width $2\,\text{eps}$ and return the midpoint. Ties are safe because of convexity." Then I code it and trace $|x - 0.3|$.
5. "For integers I compare neighbors. For the rectangle I search each line of the shorter side, and I nest the searches only if you promise that the column minima are convex." Then I show the diagonal valley.
6. "With derivatives I would use Newton inside a bracket, and for a quadratic I would solve the linear system."
