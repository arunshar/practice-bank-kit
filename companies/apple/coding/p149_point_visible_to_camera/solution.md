# p149: solution

The statement, the two rules, the first example and the limits come from the source. The variants and follow-ups are practice additions. Nothing was reused from another bank.

**Clarifying questions:**

- Do `R` and `t` map world to camera, or camera to world?
- Does the camera look along the positive $z$ axis?
- Is the pixel range half open, so that $u = W$ is outside?
- Is the last row of `K` equal to `[0,0,1]`?
- Should I ignore lens distortion and other objects?

**Brute force:** There is no slow method to improve here. One point needs two matrix products and a few comparisons. The direct version divides to get $u$ and $v$ and then compares. It works, but it must test $z$ and $w$ before the division.

**Optimal approach:**

1. Compute $X_c = R X + t$.
2. Return `False` if $z \le 0$.
3. Compute $[u', v', w]^T = K X_c$.
4. Return `False` if $w = 0$. If $w < 0$, flip the sign of all three numbers, which does not change $u$ or $v$.
5. Return whether $0 \le u' < W w$ and $0 \le v' < H w$.

Step 5 is the same test as $0 \le u'/w < W$, because multiplying by a positive $w$ keeps the order. It avoids the division. With integers or fractions, every step is exact.

For the source example, $X_c = (0,0,5)$ and $K X_c = (1600, 1200, 5)$. The tests are $0 \le 1600 < 3200$ and $0 \le 1200 < 2400$, so the answer is `True`.

**Why the front test comes first:** The point $(0,0,-5)$ gives $K X_c = (-1600, -1200, -5)$, and the division gives the pixel (320, 240). The formula alone cannot see that the point is behind the camera. The signs cancel.

**Why it is optimal:** The work is constant, and no method can do better than constant work.

**Complexity:** One point costs 9 multiplications for $R X$, 9 for $K X_c$ and 2 for the border tests. So the time and the extra memory are $O(1)$, when one arithmetic step counts as constant. Exact fractions cost more per step, and that cost grows with the number of digits in the input.

**Variants:**

1. **Many points:** Multiply the matrices once: $K X_c = (K R) X + K t$. Each point then needs 9 multiplications for the pixel and 3 for $z$, plus the 2 border tests. When the last row of `K` is `[0,0,1]`, $w$ equals $z$ and the extra 3 are not needed. The time is $O(m)$ for $m$ points. With floats, the answer can differ from the single version for a point on the border, because the rounding happens in another order.
2. **The other pose convention:** From $X = Q X_c + c$ we get $X_c = Q^T (X - c)$, because the inverse of a rotation is its transpose. The code subtracts the center first and passes the transposed matrix to the base function. In the convention of the main problem this means $R = Q^T$ and $t = -Q^T c$.
3. **Blocked view:** After the base test, round $u$ and $v$ down to get the pixel. The point is visible if its $z$ is at most the stored depth plus the tolerance. The tolerance matters because depth maps are noisy and coarse, so a point on a surface could otherwise hide itself. The test needs $O(1)$ time per point after a check of the row lengths, which costs $O(H)$.

**Follow-ups:**

1. **Floats on the border:** No, not exactly on the border. In example 6 the true value is $u = 0$, but $-4.9 + 0.1$ in floats is slightly below $-4.8$. The float version therefore returns `False`. `check_from_text` uses fractions and returns `True`. In a real system the camera parameters have errors far larger than this rounding. I would then treat points near the border as uncertain and shrink the image by a small margin if a wrong `True` is costly.
2. **A million points:** Use one matrix product on an array, and combine the tests into one mask. I ran this NumPy function against `visible_points` on 200 random cameras with 200 points each, and all answers matched. It is not part of `solution.py`.

```python
def visible_mask(width, height, K, R, t, points):   # points has shape (m, 3)
    camera = points @ R.T + t
    u_w, v_w, w = (camera @ K.T).T
    return ((camera[:, 2] > 0) & (w > 0) & (u_w >= 0) & (u_w < width * w)
            & (v_w >= 0) & (v_w < height * w))
```

   It assumes that the last row of `K` is `[0,0,1]`. If most points are out of view, first group them in a spatial structure such as an octree and reject whole groups.
3. **Lens distortion:** Divide by $z$ first to get $x = X_c/z$ and $y = Y_c/z$. Apply the lens model to $(x, y)$, and then apply `K`. A common model scales both by $1 + k_1 r^2 + k_2 r^4$ with $r^2 = x^2 + y^2$. This polynomial is fitted only inside the image. Far outside, it can bend a point back into the image and give a false `True`. So reject points whose $r$ is larger than the largest radius used in calibration.
4. **A box:** Testing the 8 corners is not enough, because a large box can cover the view while all corners are outside. For $w > 0$, each of the tests is a plane: $z > 0$, $u' \ge 0$, $W w - u' > 0$, $v' \ge 0$ and $H w - v' > 0$. If all 8 corners fail the same test, the box is not visible. Otherwise it may be visible, and this quick test accepts a few boxes that are not. An exact answer clips the box against the five planes and checks whether anything is left.
5. **Camera along negative z:** Graphics libraries often use this convention, with $y$ pointing up. Multiply the camera coordinates by the diagonal matrix $(1, -1, -1)$, and then use the same rules. I would check one known point before I trust any pose file.

**Pitfalls:**

- Testing only the pixel range accepts points behind the camera.
- Computing $R (X + t)$ in place of $R X + t$ gives a wrong camera position.
- Using the pose of the camera as if it were world to camera is the most common mix-up with real data.
- Comparing $u$ with `H` or $v$ with `W` works on square images only. The value $u$ is a column, and $v$ is a row.
- Accepting $u = W$ leads to an index error when the pixel is read later.
- Some libraries put the center of the first pixel at (0, 0). The image then runs from $-0.5$ to $W - 0.5$, so ask which rule holds.

**How to say it in the interview:**

1. "I will first confirm the convention: $X_c = R X + t$, and the camera looks along positive $z$."
2. "Then there are two tests: the point is in front, and its pixel is inside the image."
3. "I check $z > 0$ before anything else, because a point behind the camera can still project into the image."
4. "I compare $u'$ with $W w$, so I do not divide and I keep the border exact."
5. "It is constant work per point. For many points I multiply the matrices once."
6. "I will test a point behind the camera, a point on each border and a camera that is turned around."
