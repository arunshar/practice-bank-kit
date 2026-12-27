# s133: Object-oriented concepts: abstract classes, polymorphism, vtables and idempotency

**Kind:** ml-fundamentals | **Topic:** arrays, hashing and prefix sums | **Roles:** Software Engineer | **Level:** Azure IC4 for this verbal version | **Round:** the family is listed for onsite coding and phone screen (45 min) | **Reported month:** Nov 2026 | **Difficulty:** medium | **Frequency:** medium for the family, with 6 related discussions and a trend count of 2 | **Mentions:** 1

**Source:** a reported Microsoft interview (Nov 2026). This is the spoken version of the object-oriented design round. The source names only the topics, so the question wording below was written for practice.

## Problem

The interviewer asks spoken questions about object-oriented programming. Answer each one in about two sentences, and then defend the answer when the interviewer goes deeper.

1. How does an abstract class differ from an interface, and when do you choose each one?
2. How does polymorphism work, from the source code down to the running program?
3. What do virtual functions cost in object memory layout and in call time?
4. What does it mean to guarantee that an operation is idempotent, and how do you provide that guarantee?

## Examples

The source shows no examples. These practice prompts show the expected size of an answer.

| Prompt | Shape of a good answer |
|---|---|
| Abstract class or interface? | Two sentences: one definition of each, then the rule for choosing |
| What is a vtable? | Two sentences: what it holds, then how a call uses it |
| Is `x = 5` idempotent? Is `x += 5`? | Yes and no, with one reason for each |

## Constraints

- Each first answer should take about two sentences, or 15 to 20 seconds of speech.
- This version tests spoken definitions more than implementation. The wider round expects working code, and diagrams alone are not enough there.
- The wider round also judges the boundaries between classes, interfaces and abstract classes, and the choice between inheritance and composition.
- It judges single responsibility, open-closed and dependency inversion in the design itself. The candidate should apply them without reciting their names.
- It judges how a state machine is written, either as state objects or as an enum with a switch.
- The source warns about three design faults: deep inheritance trees, shared mutable state with no clear owner, and concrete classes with no interface in front of them.
- The class model should stay simple, because the round can move on to a function that uses those classes.

## Variants

- **Azure IC4 verbal version:** This is the version above. It covers abstract classes, polymorphism, memory layout and virtual table cost, and idempotency.
- **Code versions of the same round:** The interviewer names a small system, and the candidate designs and partly writes its classes. The bank covers these as s023 (attack path), s089 (parking lot), s090 (library catalog), s091 (vending machine), s092 (online shopping) and s093 (chess pieces).
- **Senior and Principal loops:** These loops can still include the coding version. The interviewer may sound positive even when the code has small bugs, so the candidate should state the design, the invariants and the test plan aloud.

## Follow-ups

1. The interviewer adds a new requirement in the middle of the round. How does the design absorb it?
2. The prompt turns into a system design question. Which class boundaries become service boundaries?
3. When is composition better than inheritance?
4. Who owns shared mutable state, and how do you protect it?
5. When do you use state objects, and when is an enum with a switch enough?

The source reports the first two as things that happen in the round. The other three are practice questions built from its grading criteria and its list of pitfalls.

## Assumptions

- **Question wording:** The source gives topics only. This file uses the four questions above as the practice wording.
- **Language:** The source names no language for this version. The answers use C++ for memory layout, because the layout is visible there, and they note how C#, Java, Rust and Python differ. The source says that Java, Kotlin, C# and TypeScript make these rounds easier than Python or Go.
- **Platform:** All sizes assume a 64-bit machine with 8-byte pointers and the common Itanium C++ layout. The C++ standard does not require vtables.
- **Idempotency scope:** The source does not say whether it means a function, an HTTP method or a message handler. The answer starts with the general definition and then covers a retried service request.
- **Missing steps:** The source mentions a 6-step framework, but its steps were not available. This bank does not guess them.
- **Reported month:** The date of Nov 2026 belongs to the whole object-oriented design family. The verbal version has no date of its own.
