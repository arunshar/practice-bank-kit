# s133 answer bank: object-oriented concepts

**How to use it:** Say the one-breath answer first and then stop. Give the math, the layout or the code only when the interviewer goes deeper.

**Language plan:** Use C++ for layout questions, because object sizes are visible there. Name the C# rule as well, because many Microsoft teams use C#.

**Checked results:** The C++ sizes and the program outputs below came from runs on a 64-bit ARM Mac with clang. Cycle counts are typical ranges for modern processors, and they were not measured here.

## Part A: The four reported topics

### 1. Abstract class and interface

**One-breath answer:** An abstract class is a partly finished class that can hold fields, constructors and shared code, and nobody can create an instance of it directly. An interface is a contract that lists what a type can do and holds no instance state, so one class can implement many interfaces but, in C# and Java, extend only one class.

**Math:** Treat a type as the set of its valid objects. If $C$ extends $A$ and implements $I_1, \dots, I_k$, then

$$
C \subseteq A \cap I_1 \cap I_2 \cap \cdots \cap I_k
$$

C# and Java allow one $A$ and any number $k$ of interfaces.

**Intuition:** An abstract class is a half-built house that a family of builders completes. An interface is a wall socket, and any device with the right plug can use it.

**Choosing rule:** Use an interface when unrelated types share an ability, such as `IComparable`. Use an abstract class when closely related types share state or a fixed sequence of steps. Many good designs use both, with an interface for callers and an abstract base class for common code.

| Point | Abstract class | Interface |
|---|---|---|
| Instance fields | Yes | No |
| Constructor | Yes, called by subclasses | No instance constructor |
| Method bodies | Yes | Default and static methods, plus private helpers (Java 8 or 9 and later, C# 8 and later) |
| How many per class | One in C# and Java | Many |
| Relation | "is a kind of" | "can do" |

C++ has no `interface` keyword. A C++ interface is a class with only pure virtual functions and a virtual destructor. Python uses `abc.ABC` for abstract classes and `typing.Protocol` for structural interfaces.

```python
from abc import ABC, abstractmethod
from typing import Protocol

class Drawable(Protocol):          # interface: only a promise
    def draw(self) -> str: ...

class Shape(ABC):                  # abstract class: state and shared code
    def __init__(self, name: str) -> None:
        self.name = name

    @abstractmethod
    def area(self) -> float: ...

    def describe(self) -> str:     # shared code that calls the missing step
        return f"{self.name} has area {self.area():.1f}"

class Square(Shape):
    def __init__(self, side: float) -> None:
        super().__init__("square")
        self.side = side

    def area(self) -> float:
        return self.side ** 2

    def draw(self) -> str:         # Square also satisfies Drawable
        return "[]"

assert Square(3).describe() == "square has area 9.0"
```

**Next follow-up:** Interfaces can now have default methods, so why keep abstract classes?

**Answer:** A default method still cannot use instance fields, because an interface has none. Default methods exist mainly so that a library can add a method without breaking old implementers. An abstract class is still the right tool when the shared code needs shared state or a constructor that enforces an invariant.

### 2. Polymorphism

**One-breath answer:** Polymorphism lets the same call run different code for different types. With subtype polymorphism, the caller holds a base type and the object's actual type picks the override at run time, while overloads and generics are resolved from the static types.

**Math:** Let $\tau(o)$ be the actual type of object $o$. A virtual call $o.m()$ runs the nearest definition of $m$ on the path from $\tau(o)$ up to the root:

$$
\text{target}(o, m) = \text{impl}\big(\tau(o), m\big)
$$

A non-virtual call uses the declared type of the variable in place of $\tau(o)$.

**Intuition:** You press "play" on any remote control. The button is the same, and the device that receives the signal decides what happens.

**The three kinds:**

- **Subtype polymorphism:** An override is chosen at run time through the object.
- **Parametric polymorphism:** Generics and templates run one definition for many types. C++ templates and Rust generics produce a separate compiled copy for each type used.
- **Ad hoc polymorphism:** The compiler picks an overload from the declared argument types.

**Language defaults:** Methods are non-virtual by default in C++ and C#, so you write `virtual` and `override`. Instance methods are virtual by default in Java unless they are `final` or `private`, and static methods are never virtual. Python looks up every method at run time.

```cpp
struct Base {
    virtual void who() { puts("Base"); }
    void nv()          { puts("Base nv"); }
    virtual ~Base() = default;
};
struct Der : Base {
    void who() override { puts("Der"); }
    void nv()           { puts("Der nv"); }   // hides, does not override
};

Der d;
Base* b = &d;
b->who();       // prints Der: chosen by the object
b->nv();        // prints Base nv: chosen by the pointer type
Base s = d;     // slicing: s is a plain Base
s.who();        // prints Base
```

**Next follow-up:** What is the difference between overloading and overriding?

**Answer:** Overloading gives several methods one name with different parameters, and the compiler picks one from the static types. Overriding replaces an inherited virtual method with the same signature, and the program picks the version from the object at run time. Writing `override` makes the compiler reject a signature that does not match.

### 3. Memory layout of an object with virtual functions

**One-breath answer:** The compiler usually builds one table of function pointers per class, called the vtable, and stores one hidden pointer to it in each object. The first virtual function therefore adds 8 bytes plus any padding per object on a 64-bit machine, and more virtual functions in that class make only the table longer.

**Math:** For single inheritance, with $F$ bytes of fields, pointer size $p$ and alignment $a$, the object size is

$$
\text{size} = a \left\lceil \frac{p + F}{a} \right\rceil
$$

The total extra memory for $N$ objects and a class with $V$ virtual functions is about

$$
\text{extra} \approx pN + pV + c
$$

Here $c$ is a small constant for type information. The $pN$ term dominates when $N$ is large. With $p = 8$ and $N = 10^8$, the pointers alone take 800 MB.

**Intuition:** Each object carries a card with the address of its class handbook. The handbook is printed once per class, and every object pays only for the card.

**Layout sketch:**

```text
Object of class V                Vtable of class V (one per class)
+0   vptr  ------------------->  slot 0: &V::area
+8   double x                    slot 1: &V::~V (compilers may use two slots)
+16  double y
size 24 bytes                    shared by every V object
```

| Type | Checked size | Reason |
|---|---|---|
| Two doubles, no virtual functions | 16 bytes | Fields only |
| Two doubles, one or more virtual functions | 24 bytes | One vptr is added |
| One `char` and a virtual function | 16 bytes | 8 for the vptr, 1 for the field, 7 for padding |
| Two interface bases and one double | 24 bytes | Two vptrs, one for each base |

**Cache effect:** A 64-byte cache line holds 4 of the 16-byte objects and only about 2.7 of the 24-byte objects. This loss can matter more than the call itself in a tight loop over many small objects.

**Next follow-up:** What changes with multiple inheritance?

**Answer:** Each polymorphic base gets its own part of the object, and each part usually has its own vptr. Converting a pointer to the second base then changes the address, which was 8 bytes in my check. A call through that base uses a small piece of code, called a thunk, to adjust `this` back to the full object.

### 4. The cost of a virtual call

**One-breath answer:** A virtual call loads the vptr from the object, loads the function address from a fixed slot, and then makes an indirect call. Those loads are cheap when the data is in cache, so the larger costs are usually lost inlining and an occasional branch misprediction.

**Math:** The expected extra time per call is

$$
E[T] = t_{\text{load}} + p_{\text{miss}} \, t_{\text{miss}} + t_{\text{inline}}
$$

Here $t_{\text{load}}$ covers the two loads, $p_{\text{miss}}$ is the misprediction rate, $t_{\text{miss}}$ is often 10 to 20 cycles, and $t_{\text{inline}}$ is the optimization that was lost. If the overhead is $c$ and the real work is $w$, its share of the time is

$$
\text{share} = \frac{c}{c + w}
$$

For an example with $c = 2$ ns, the share is 67% when $w = 1$ ns and only 0.2% when $w = 1000$ ns.

**Intuition:** You look up a phone number before each call. The lookup is nothing next to a long conversation, but it is most of the cost when you only say one word.

**Ways to lower it:** Mark classes `final` in C++ or `sealed` in C#, so that the compiler can call the function directly. Group objects by type, so that the branch predictor sees a steady pattern. Use templates or generics when the type is known at compile time. Measure with a profiler before you change the design.

**Next follow-up:** How do other languages do this?

**Answer:** In C#, each object has a pointer to its method table, and interface calls use cached stubs. The Java virtual machine uses similar tables and can inline a hot call after it sees which types arrive. Rust stores the table pointer beside the data pointer in a two-word `dyn Trait` reference, so the object itself stays small. Python searches the class and its parents by name, with a cache, which costs more than one table slot.

### 5. Virtual destructors and calls inside constructors

**One-breath answer:** A base class needs a virtual destructor if anyone deletes a derived object through a base pointer, because the behavior is undefined without it. A virtual call inside a C++ constructor runs the version of the class being built, because the derived part does not exist yet.

**Math:** Construction runs from the root to the leaf, and destruction runs in the opposite order:

$$
\text{construct: } B \to D, \qquad \text{destroy: } D \to B
$$

While $B$ is being constructed, the actual type is $\tau(o) = B$.

**Intuition:** The first floor of a house cannot use a kitchen that will be built on the second floor.

**Next follow-up:** Do C# and Java behave the same way?

**Answer:** They do not. A virtual call in a C# or Java base constructor runs the derived override, and in Java that override can see fields that still hold default values. The safe rule in all three languages is to avoid virtual calls in constructors.

### 6. Idempotency

**One-breath answer:** An operation is idempotent if doing it many times has the same effect on state as doing it once. It matters because a client that times out cannot know whether the work happened, so it must be safe to retry.

**Math:** For a state change $f$,

$$
f(f(s)) = f(s) \quad \text{for every state } s
$$

By induction, $f^n(s) = f(s)$ for every $n \ge 1$. Setting $x = 5$ satisfies this rule. Adding 5 does not, because two calls add 10.

Suppose every request arrives, and each response is lost with probability $p$. A client that retries until it sees a response makes the server run the request this many times on average:

$$
E[\text{runs}] = \sum_{k=1}^{\infty} k \, p^{k-1}(1-p) = \frac{1}{1-p}
$$

With $p = 0.02$, one million payments cause about 20,400 extra runs. Every one of them is a double charge if the operation is not idempotent.

**Intuition:** An elevator button is idempotent, because five presses still bring one elevator. A vending machine button is not, because five presses can sell five drinks.

**HTTP rule:** By definition, `GET`, `PUT` and `DELETE` are idempotent, and `POST` and `PATCH` do not promise it. The response may differ between calls. A second `DELETE` may return 404, and the effect on state is still the same.

**Next follow-up:** How do you make a payment request idempotent?

**Answer:** The client creates one unique key per intended payment and sends the same key on every retry. The server stores the key and the result in the same transaction as the charge, and it returns the stored result when the key appears again. Topic 7 shows the details.

### 7. Building an idempotency guarantee

**One-breath answer:** Make the operation naturally idempotent if you can, for example by setting a value. If you cannot, record a unique request key atomically with the effect, so that a repeated key returns the saved result and changes nothing.

**Math:** Let $K$ be the set of keys already processed. The handler for key $k$ is

$$
h_k(s, K) =
\begin{cases}
(s, K) & k \in K \\
(f(s), K \cup \{k\}) & k \notin K
\end{cases}
$$

After one call $k \in K$, so $h_k(h_k(s, K)) = h_k(s, K)$ even when $f$ is not idempotent. This holds only if the check, the effect and the insert happen as one atomic step.

**Intuition:** A coat check gives you one numbered ticket. Showing the same ticket twice does not create a second coat.

```python
import threading

class KeyReused(Exception):
    """The same key arrived with a different request."""

class Payments:
    def __init__(self, balance: int) -> None:
        self.balance = balance
        self._done: dict[str, tuple[int, dict]] = {}
        self._lock = threading.Lock()

    def charge(self, key: str, amount: int) -> dict:
        with self._lock:                       # check, effect and insert together
            if key in self._done:
                old_amount, result = self._done[key]
                if old_amount != amount:
                    raise KeyReused(key)
                return dict(result)            # a copy, so callers cannot edit the record
            if not 0 < amount <= self.balance:
                raise ValueError("invalid amount or insufficient funds")
            self.balance -= amount
            result = {"charged": amount, "balance": self.balance}
            self._done[key] = (amount, result)
            return dict(result)

bank = Payments(100)
threads = [threading.Thread(target=bank.charge, args=("k1", 30)) for _ in range(50)]
for t in threads:
    t.start()
for t in threads:
    t.join()
assert bank.balance == 70                      # 50 calls, one charge
```

The lock works inside one process only. In a real service, a database transaction with a unique constraint on the key does the same job across many servers.

**Next follow-up:** What if the server crashes halfway, or the charge happens in another company's system?

**Answer:** If the key and the effect share one database transaction, a crash rolls back both, and the retry starts cleanly. An outside system cannot join that transaction. In that case, save the key as "pending" first, pass the same key to the outside system, and use a recovery job to ask it for the final status.

**Second follow-up:** How long do you keep the keys?

**Answer:** Keep them longer than the longest possible retry, and state that limit in the API contract. Storage is rate times time times record size. At 1,000 requests per second, one day and 200 bytes per record, that is $1000 \times 86400 \times 200 \approx 17.3$ GB. A retry after the keys expire can run the operation again.

### 8. Idempotency and exactly-once delivery

**One-breath answer:** At-least-once delivery means that a message may arrive more than once, and at-most-once delivery means that it may be lost. When messages can be lost, systems reach an exactly-once effect by combining at-least-once delivery with an idempotent consumer.

**Math:**

$$
\text{at-least-once delivery} + \text{idempotent handler} \Rightarrow \text{one effect per message}
$$

**Intuition:** You mail the same signed form until the office confirms it. The office files it under your form number, so extra copies change nothing.

**Next follow-up:** Does idempotency also protect the order of messages?

**Answer:** It does not. If "set to 5" and "set to 7" are both retried, a late copy of the first can overwrite the second. Add a version number and accept a write only when its version is newer than the stored one.

## Part B: Design ideas that the round also judges

### 9. Inheritance and composition

**One-breath answer:** Inheritance says that one type is a kind of another, and it ties the subclass to the details of its parent. Composition gives an object other objects to work with, so behavior can be swapped without a deep class tree, and it is my default choice.

**Math:** Suppose a design has $m$ choices on one axis and $n$ on another. Inheritance needs up to one class per pair, and composition needs one class per choice:

$$
m \times n \quad \text{compared with} \quad m + n
$$

With 4 vehicle types and 5 pricing rules, that is 20 classes compared with 9.

**Intuition:** A camera with changeable lenses covers more cases than a separate camera for each lens.

**Next follow-up:** When is inheritance the right choice?

**Answer:** Use it when every subclass can replace the parent in all callers, and the tree stays shallow. A subclass must accept every input that the parent accepts and must keep every promise that the parent makes. A `Square` that extends a mutable `Rectangle` fails this test, because setting its width also changes its height.

### 10. Design principles, shown without their names

**One-breath answer:** I give each class one reason to change, add new behavior by adding a class, and let the main logic depend on interfaces. In the interview I say these reasons in plain words and point to the place in the code.

**Math:** Suppose $k$ behaviors are handled by a type switch that is repeated in $r$ places. The number of existing places to edit for one new behavior is

$$
\text{edits}_{\text{switch}} = r, \qquad \text{edits}_{\text{interface}} = 1
$$

The one remaining edit is the line that registers the new class.

**Intuition:** A power strip lets you add a lamp without opening the wall.

**What to say:**

- **One reason to change:** "Pricing rules change often, so they live outside the parking lot class."
- **Add without editing:** "A holiday price is a new class, and the existing code stays the same."
- **Depend on contracts:** "Checkout receives a payment interface, so the tests can pass in a fake one."

**Next follow-up:** Can this go too far?

**Answer:** It can. An interface with one implementation and no test need adds reading work and gives nothing back. I add the interface when a second implementation, a test fake or a likely change exists.

### 11. State machines: state objects or an enum with a switch

**One-breath answer:** An enum with a transition table is best when there are few states and the behavior per state is small. State objects are better when each state has its own behavior or data, because each class then holds the rules for one state.

**Math:** A state machine is a partial function from a state and an event to the next state:

$$
\delta : S \times E \rightharpoonup S
$$

There are $|S| \cdot |E|$ pairs to consider. With 4 states and 3 events, that is 12 pairs, and every pair without a rule must be rejected clearly.

**Intuition:** A board game has squares and dice. The rule book says which moves are legal from each square, and any other move is refused.

```python
from __future__ import annotations

class IllegalTransition(Exception):
    pass

class State:
    def transition(self, event: str) -> State:
        raise IllegalTransition(f"{type(self).__name__} cannot handle {event}")

class Created(State):
    def transition(self, event: str) -> State:
        if event == "pay":
            return Paid()
        if event == "cancel":
            return Cancelled()
        return super().transition(event)

class Paid(State):
    def transition(self, event: str) -> State:
        return Shipped() if event == "ship" else super().transition(event)

class Shipped(State):
    pass

class Cancelled(State):
    pass

class Order:
    def __init__(self) -> None:
        self.state: State = Created()

    def handle(self, event: str) -> None:
        self.state = self.state.transition(event)   # unchanged if it raises

order = Order()
order.handle("pay")
order.handle("ship")
assert isinstance(order.state, Shipped)
```

**Next follow-up:** How do you handle the same event twice, such as a repeated "pay" message?

**Answer:** Decide the rule for each event and write it down. For retried messages, I check the message key first and return the earlier result. A "pay" event with a new key on a paid order is a real error, so the state machine rejects it.

### 12. Shared mutable state and ownership

**One-breath answer:** Each piece of mutable state should have one owner, and all changes should go through that owner's methods. The owner keeps the invariant true and holds the lock, so callers never touch the fields directly.

**Math:** An invariant $I$ must hold after construction, and every public method $m$ must preserve it:

$$
I(s_0) \quad \text{and} \quad I(s) \Rightarrow I(m(s))
$$

It then holds in every state that callers can see. For a parking lot, $I$ is $0 \le \text{free} \le \text{capacity}$.

**Intuition:** A shared bank account is safe when one teller updates the book. It is not safe when every customer writes in it.

**Next follow-up:** A getter returns the internal list. Is that a problem?

**Answer:** It is, because the caller can then change the list without the owner knowing. Return a copy, a read-only view or an immutable value. The bank covers locks and deadlock in s132.

### 13. A new requirement in the middle of the round

**One-breath answer:** I restate the requirement, find the one class that should change, and say which parts stay the same. If the change touches many classes, I say that a boundary was wrong and move it before I write more code.

**Math:** A simple score for a design is the share of existing classes that a change must edit:

$$
\text{impact} = \frac{\text{existing classes edited}}{\text{existing classes}}
$$

A low value means that the boundary was in the right place.

**Intuition:** A good bookshelf has movable shelves. A taller book moves one shelf, and the frame stays where it is.

**Next follow-up:** Show this with a parking lot that now needs electric charging.

**Answer:** Charging is something that some spots can do, so I add a charger object to those spots. The spot search takes one more condition, and pricing gains one new rule class. Vehicles and tickets keep their code. An `ElectricSpot` subclass for each size would multiply the classes, as topic 9 shows.

### 14. The turn into system design

**One-breath answer:** I move a class behind a network call only when it has its own data, its own scaling need or its own team. Each interface can become an API, but the calls become slower, can fail, and need retries with idempotency keys.

**Math:** If a request needs $n$ services in a row and their failures are independent, its availability is

$$
A = \prod_{i=1}^{n} A_i
$$

Three services at 99.9% each give $0.999^3 \approx 99.7\%$.

**Intuition:** Asking a person at your desk is quick. Asking by mail takes longer, and a letter can get lost, so you number your letters.

**Next follow-up:** An order now spans payment and inventory services. What replaces the single database transaction?

**Answer:** Use a saga, which is a series of local transactions with an undo step for each one. Reserve the stock, charge the card and confirm the order. If the charge fails, release the reservation. Every step and every undo must be idempotent, because each one may be retried.

### 15. Invariants and a test plan

**One-breath answer:** I state what must always be true, and then I test the normal path, each boundary, each illegal action and repeated calls. I say this aloud even if the interviewer sounds happy, because positive feedback does not prove that the code is correct.

**Math:** For an idempotent handler $h$ and a state $s$, two useful test properties are

$$
h(h(s)) = h(s) \qquad \text{and} \qquad I(h(s)) = \text{true}
$$

**Intuition:** A pilot reads the checklist even when the weather is good.

**Next follow-up:** How do you test code that depends on a clock or a payment service?

**Answer:** Pass both in through interfaces. The test then uses a fake clock that it can move and a fake payment service that can fail on demand. This also gives a concrete reason for having the interface.

## Rapid fire

1. **Can an abstract class have a constructor?** Yes. Subclasses call it to set up the shared fields.
2. **Can you create an object of an abstract class?** No. You can only create an object of a concrete subclass.
3. **Must an abstract class have an abstract method?** C# and Java do not require one. C++ does, because a pure virtual function is what makes the class abstract.
4. **Where does the vtable live?** There is usually one per class in read-only data. Each object holds only a pointer to it.
5. **When is the vptr set?** Each constructor sets it, so it points to the base table first and to the derived table later.
6. **Does a second virtual function make the object bigger?** No. It adds one slot to the class table.
7. **Can a virtual call be inlined?** Yes, if the compiler can prove the actual type, for example when the class is `final`.
8. **Can a static method be virtual?** It cannot in C++ and Java, because there is no object to choose by. C# 11 does allow static abstract members in interfaces, and generics resolve them.
9. **Can a constructor be virtual?** It cannot in C++, because the object has no actual type before it is built. Use a factory function.
10. **What is object slicing?** Copying a derived object into a base variable keeps only the base part. Use a reference or a pointer to avoid it.
11. **What does `new` do on a C# method compared with `override`?** `override` replaces the virtual method for all callers. `new` hides it, so a call through the base type still runs the base version.
12. **What is the diamond problem?** Two parents share one grandparent, so the object may hold two copies of it. C++ solves this with virtual inheritance.
13. **What is duck typing?** The program checks only that the needed method exists at the time of the call. Python works this way.
14. **What is double dispatch?** The code that runs depends on the types of two objects. The visitor pattern does this with two virtual calls.
15. **What is the difference between encapsulation and abstraction?** Encapsulation keeps state behind methods. Abstraction shows callers only the ideas that they need.
16. **Is a pure function always idempotent?** It has no side effects, so repeated calls are safe. The equation $f(f(x)) = f(x)$ can still fail, as it does for $f(x) = x + 1$.
17. **Is `DELETE` idempotent if the second call returns 404?** Yes. The state after both calls is the same, and only the response differs.
18. **What is the difference between safe and idempotent in HTTP?** A safe method does not ask for any state change. Every safe method is idempotent, but `PUT` is idempotent and not safe.
19. **Who creates the idempotency key?** The client does, once per intended action. A key made by the server on each request would differ on every retry.
20. **Is "check whether the key exists, then insert it" enough?** No. Two requests can both pass the check, so use a unique constraint or a transaction.
21. **Can you make "add 5" idempotent?** Yes. Attach a unique operation ID and ignore repeats, or write the final value with a version check.
22. **Do interfaces cost more to call than classes?** They can cost slightly more in C# and Java, because the method's slot is not at one fixed place. Runtime caching removes most of the difference.

## Practice plan

The source suggests this preparation, restated here.

1. Write class skeletons for three or four small systems, and allow 20 minutes for each. Its examples are a parking lot, a vending machine, a snake game and a library.
2. Model the attack-path classes in 10 minutes. Then write the function that checks whether the nodes and edges join the source to the target (see s023).
3. Say the difference between an abstract class and an interface aloud in the language that you will use.
4. Keep a state-object pattern with a `transition()` method ready, as in topic 11.

## Common mistakes

- Some candidates say that interfaces can never contain code. Default methods made that false in Java 8 and C# 8.
- Some say that each object stores the whole vtable. Each object stores only a pointer.
- Some say that virtual calls are slow and stop there. A good answer names lost inlining and compares the overhead with the work done.
- Some say that idempotent means "returns the same response". The definition is about the effect on state.
- Some answer for five minutes. This version rewards two clear sentences and then a pause.
