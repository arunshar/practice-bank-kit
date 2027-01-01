# w077: Solution

Below, $n$ is the number of digits.

**Clarifying questions:**

- Do you mean printed digits, or the real segments of an LED display? The two sets differ for 1, 2 and 5.
- On segments, does a 1 that moved to the other side of its cell still count as a 1?
- Do I get integers or characters?
- Are zeros at the front allowed?
- What is the answer for an empty display?

**Brute force:** Build the turned display as a new list. Replace every digit with its turned form, reverse the order, and compare the result with the input. This takes $O(n)$ time and $O(n)$ extra memory. The tests use this method for the printed shapes. For the segments, they rotate the coordinates of every lit point.

**Optimal approach:** A half turn does two things at once. It reverses the order of the digits, and it turns each digit in place. So the digit at position $i$ must turn into the digit at position $n - 1 - i$.

1. Store the turned form of each digit in a small map. A digit without a turned form is not in the map.
2. Put one pointer at each end. Check that the turned form of the left digit equals the right digit.
3. Move both pointers inward. Stop with `False` at the first pair that does not match.
4. Let the loop also run when the pointers meet. The middle digit is then compared with itself, so it must keep its shape. For printed digits, that leaves 0, 1 and 8.

One check per pair is enough, because a second half turn restores every digit. If the left digit turns into the right one, then the right digit also turns into the left one.

**Why it is optimal:** Take a display where every digit is 8. The answer is `True`. If a method never reads one digit, change that digit to 3. The correct answer becomes `False`, but the method cannot see the change. So every correct method reads all $n$ digits in the worst case, which gives $\Omega(n)$ time.

**Complexity:** The time is $O(n)$. The pointer walk needs $O(1)$ extra memory. My code first copies the input into a checked list of integers, which uses $O(n)$ memory. This copy makes sure that a bad item raises an error even when an earlier pair already fails. You can drop it when the input is known to be valid.

**Variants:**

1. **Real LED segments:** Build the map from the geometry. A half turn swaps the top and bottom bars ($a$ and $d$). It swaps the upper right and lower left bars ($b$ and $e$), and the lower right and upper left bars ($c$ and $f$). The middle bar $g$ stays. Turn the segment set of each digit and look up the result among all digits. The standard drawing gives this table:

   | Digit | Lit segments | After the turn | Result |
   |---|---|---|---|
   | 0 | `abcdef` | `abcdef` | 0 |
   | 1 | `bc` | `ef` | no digit |
   | 2 | `abdeg` | `abdeg` | 2 |
   | 3 | `abcdg` | `adefg` | no digit |
   | 4 | `bcfg` | `cefg` | no digit |
   | 5 | `acdfg` | `acdfg` | 5 |
   | 6 | `acdefg` | `abcdfg` | 9 |
   | 7 | `abc` | `def` | no digit |
   | 8 | `abcdefg` | `abcdefg` | 8 |
   | 9 | `abcdfg` | `acdefg` | 6 |

   The check itself does not change. Some displays draw 6 without the top bar and 9 without the bottom bar. The function takes the drawing as an argument for this reason. The map costs constant time for ten digits.
2. **List the numbers:** Start from the middle. For an odd length, the middle is 0, 1 or 8. For an even length, it is empty. Then put one matching pair around every string, and repeat until the length is $n$. The pairs are `0..0`, `1..1`, `6..9`, `8..8` and `9..6`. Skip the pair of zeros in the last round, because a number may not start with 0. If the outer digits go in increasing order around a sorted list, the result is sorted. The source describes this as a recursion, and the loop does the same work without a recursion limit.
3. **Count the numbers:** The first half of a number decides the rest, so count the possible first halves. For every length below the length of `limit`, multiply the number of choices per position. For the same length, walk along the first half of `limit`. At each position, count the allowed digits that are smaller than the digit of `limit`, times the choices for the positions after it. At the end, one candidate can share the whole first half with `limit`, so compare it with `limit`. For a limit with $m$ digits, the code does $O(m^2)$ steps, because it multiplies the choices again for each length and position.

**Follow-ups:**

1. *The question about shapes.* Ask whether the digits are printed or drawn with segments. The printed map accepts 1 and rejects 2 and 5. The strict segment map does the opposite. The title speaks of an LED display, but the source says that the printed map is the usual meaning. A short question avoids a wrong solution.
2. *Integers or characters.* The character `"6"` is not equal to the integer 6, so a map with integer keys finds nothing. Convert the characters once at the start. In Python, `str.isdigit` also accepts digits of other scripts and characters such as `²`, so compare with the ten characters directly.
3. *Size of the list.* The outer pair has 4 choices, each inner pair has 5, and a middle digit has 3. For even $n$ there are $4 \cdot 5^{n/2 - 1}$ numbers. For odd $n \ge 3$ there are $12 \cdot 5^{(n-3)/2}$. For $n = 1$ there are 3. Writing the list costs $O(n)$ per number, which is $O(n \cdot 5^{n/2})$ in total. The output itself has this size, so no method that writes all numbers can be faster by more than a constant factor.
4. *A clock.* The colon keeps its shape and sits in the middle, so it turns into itself. Check the four digits as before. If the task asks for all such times, also check that hours and minutes are valid. For example, 09:60 reads the same after a half turn, but it is not a time.
5. *A mirror.* A mirror with a vertical axis also reverses the order, but each digit is flipped and not turned. On segments, it swaps $b$ with $f$ and $c$ with $e$. With the standard drawing, 0 and 8 keep their shape, and 2 and 5 change into each other. Only the segment table changes.

**Preparation notes from the source:**

- Learn the map of turned digits by heart, and draw each turned digit on paper once.
- Practice the check and the listing in one sitting. The source says that interviewers often ask for both, one after the other.

**Pitfalls:**

- Checking only that the digits form a palindrome accepts 66 and rejects 69. Both answers are wrong.
- Stopping when the pointers meet skips the middle digit, so 9 or 191 would pass.
- A map lookup for 2, 3, 4, 5 or 7 must fail without an exception. Use a lookup that returns "no value".
- Listing numbers without the zero rule returns strings such as `00` and `010`. Banning zeros in every round loses numbers such as `1001`.
- Turning each digit without reversing the order accepts 88 but rejects 69.

**How to say it in the interview:**

1. "Are these printed digits or real LED segments? I will start with the printed map and keep the map separate from the check."
2. "A half turn reverses the order and turns each digit. So the left digit must turn into the right digit."
3. "I use two pointers from the ends, and the middle digit must turn into itself."
4. "This reads each digit once, so it takes linear time and constant extra memory."
5. "For real segments, I would compute the map from the segment geometry, and the check stays the same."
6. "To list all numbers of length n, I start with the middle and wrap one pair around it in each round. Zeros are not allowed in the outer pair."
