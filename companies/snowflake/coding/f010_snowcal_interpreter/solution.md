# f010 solution: SnowCal mini language interpreter

**Clarifying questions:**

- Is the input one complete list, or do lines arrive one at a time? The source says that it is a complete list, and it advises you to confirm this before you choose the parser state and the interface.
- May a call appear before the definition? I allow it, because I have the whole list.
- May a function body call other functions? I allow it. This choice decides whether plain simulation is fast enough.
- Can `X` grow without a limit, or does it wrap at 64 bits? I use exact integers by default.
- Is the input always valid? The source says yes. I still raise a clear error for broken structure.

**Brute force:** Parse the list into main lines and one body per function. Then run the main lines, and run a body from start to end each time it is called. This is a correct answer to the base question, so say it and be ready to write it first.

```python
def simulate(program):
    main, bodies = [], {}
    target = main
    for line in program:
        word, _, argument = line.partition(" ")
        if word == "FUN":
            target = bodies[argument] = []
        elif word == "END":
            target = main
        else:
            target.append((word, argument))
    x, stack = 0, [iter(main)]
    while stack:
        step = next(stack[-1], None)
        if step is None:
            stack.pop()
        elif step[0] == "INV":
            stack.append(iter(bodies[step[1]]))
        elif step[0] == "ADD":
            x += int(step[1])
        else:
            x *= int(step[1])
    return x
```

Let $n$ be the number of lines and $T$ the number of executed steps. The time is $O(n + T)$ arithmetic operations.

- If bodies hold only `ADD` and `MUL`, then $T$ is $O(n^2)$. A body of 4,999 lines called 4,999 times gives about 25 million steps at $n = 10{,}000$.
- If bodies may call functions, $T$ can be exponential. Let each function call the previous one twice. Every level costs four lines and doubles the work, so $k$ levels need about $2^k$ steps.

**Optimal approach:** Any sequence of `ADD` and `MUL` commands turns $x$ into $a x + b$ for two fixed integers $a$ and $b$. The key insight is that a function body, however long, shrinks to one pair $(a, b)$.

- `ADD Y` is the pair $(1, Y)$, and `MUL Y` is the pair $(Y, 0)$. An empty body is $(1, 0)$.
- Running $(a, b)$ first and $(c, d)$ second gives $c(ax + b) + d$, which is the pair $(ca,\; cb + d)$. The order matters.
- A call inside a body uses the pair of the called function, exactly like one more command.

The program runs in three stages:

1. Parse every line, and put it into the main list or into the open function body. Check the structure here.
2. When the main program first calls a function, compute its pair. If its body calls a function without a pair, compute that one first. An explicit stack holds the unfinished functions, so a long call chain cannot hit Python's recursion limit. A call to an unfinished function is a cycle.
3. Apply each main line to $x$. A call costs one multiplication and one addition.

**Why it is optimal:** Every line is composed at most once, so the method uses $O(n)$ arithmetic operations. Any correct algorithm must read every line of some inputs. Take a program of $n$ `ADD` lines. If an algorithm skips one line, changing the operand on that line changes the answer but not the output of the algorithm. So $\Omega(n)$ line reads are needed in the worst case, and $O(n)$ matches that count.

**Complexity:** Parsing takes time linear in the total text length. Execution takes $O(n)$ arithmetic operations and $O(n)$ stored items. These counts treat one arithmetic operation as one unit, which holds for the modulo and 64-bit variants with a fixed-size modulus. With exact integers, the numbers themselves can be long. When functions call functions, an exact answer such as $3^{2^{2000}}$ has far too many digits for any memory, so ask for a modulus or a fixed width in that case.

**A limit of the exact version:** The pair of a function can be huge even when the answer is small. Let `F0` hold `MUL 3`, and let each of 2,000 further functions call the previous one twice. `X` stays 0, but the pair of the last function holds $3^{2^{2000}}$, so `run_program` runs out of memory. Plain simulation does not help here, because it needs $2^{2000}$ steps. The modulo and 64-bit versions handle this program. Even when bodies hold only `ADD` and `MUL`, `X` can gain about 30 bits per executed `MUL`. A body of 4,999 such lines called 4,999 times could reach about 750 million bits, so the size of `X` is worth asking about in the base problem too.

**Variants:**

- **Remainder answer:** Reduce both parts of every pair, and $x$, after each operation. This is valid because remainders respect addition and multiplication. All numbers stay below the modulus, so the doubling program above becomes easy even with `MUL`.
- **Fixed-width memory:** Signed 64-bit wraparound is arithmetic modulo $2^{64}$. Compute the remainder, and subtract $2^{64}$ when it is at least $2^{63}$.
- **One line at a time:** Keep $x$, the pairs of the closed functions, and the pair of the function that is open. Each line costs $O(1)$ arithmetic operations. A body can call only closed functions here, so a cycle cannot be written.

**Follow-ups:**

1. **Functions that call functions:** Simulation can take exponential time, because each level can double the number of steps. One pair per function brings the work back to $O(n)$ arithmetic operations, since each body is processed once.
2. **Size of X:** One `MUL` can add about 30 bits. Main lines alone can reach about $30n$ bits, and calls can push the size much further. In Java or C++ I would ask about the rule for overflow. For wraparound in C++ I would use `uint64_t`, because signed overflow is undefined behavior there. In Java, `long` already wraps. For exact values I would use `BigInteger` in Java and a big-integer library in C++. For a modulus near $2^{63}$, the product needs a 128-bit intermediate value.
3. **Recursion:** The language has no condition, so a call cycle never ends. I mark functions as unfinished while I compute their pairs, and a call to an unfinished function raises an error. A cycle that the main program never reaches does no harm.
4. **Streaming input:** The parser state must survive between lines, so I move it into an object. It stores the open function name and its pair. The caller can no longer use a function before its definition, unless we also agree to delay such calls.
5. **Conditional command:** The effect of a body then depends on the sign of $x$, so one pair is not enough. The parser, the function table and the cycle check on the call graph survive. A reachable cycle may now finish, so it is no longer an error by itself. I would return to step-by-step execution with an explicit call stack and a step limit. A body with a few conditions could also be stored as a list of ranges of $x$ with one pair each, but the number of ranges can grow quickly.

**Pitfalls:**

- Running the lines of a body while reading them. They must wait for a call.
- Composing the pairs in the wrong order. `ADD 3, MUL 5` is $5x + 15$, and `MUL 5, ADD 3` is $5x + 3$.
- Starting an empty function at $(0, 0)$. It must start at $(1, 0)$, or the function erases `X`.
- Treating every repeated call as a cycle. Two functions may share a callee. Only a function that is still unfinished shows a cycle.
- Using native recursion for calls. A chain of more than 3,000 functions fits in 10,000 lines, and Python's default limit is 1,000.
- Checking operands with `str.isdigit`. It accepts some characters that are not ASCII digits.
- Printing a very large result. Recent Python versions refuse by default to convert an integer with more than 4,300 digits to text, although the arithmetic itself works.

All three source examples agree with the rules, and the tests include them.

**How to say it in the interview:**

1. "I will confirm the input first. I get the full list, `X` starts at 0, and a body runs only when it is called. May a body call another function, and may a call come before its definition?"
2. "The direct solution separates main lines from function bodies and then simulates. It is correct, and it costs one step per executed command."
3. "That is quadratic for flat functions, and it can be exponential when functions call functions."
4. "Every body is equal to $ax + b$. I can combine two such steps into one, so I store one pair per function and each call costs constant arithmetic."
5. "I will compute a pair when the function is first needed, with an explicit stack. That also finds call cycles."
6. "I will test the samples, an unused function, an empty body, both orders of `ADD` and `MUL`, a shared callee and a cycle. Then I will talk about number size and streaming input."
