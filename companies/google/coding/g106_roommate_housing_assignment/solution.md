# g106: Solution

**Clarifying questions:**

- Does one room hold exactly one person? (I assume yes.)
- Is a person alone in a four-room apartment "living alone"? (I assume yes.)
- Does a person who wants housemates need only one of them? (The source says yes.)
- May apartments and rooms stay empty? (I assume yes.)
- If several assignments tie, is any of them fine? (I assume yes.)

**Brute force:** Try every apartment for every person, drop the assignments that overfill an apartment, and keep the best count. With $A$ apartments and $P$ people this costs $O(A^P \cdot P)$.

**Optimal approach:**

1. Sort the apartments by room count.
2. Give people who want to live alone one whole apartment each, starting with the smallest. Stop before the remaining people would no longer fit in the remaining apartments.
3. Let $m$ be the number of people left. Pick $t = \min(\text{multi-room apartments left}, \lfloor m/2 \rfloor)$ shared apartments, taking the largest ones.
4. Put two people in each shared apartment, then fill their extra rooms. Seat the people who want housemates first.
5. Anyone still unplaced takes one of the other apartments alone.

The key insight is that a private apartment should cost as few rooms as possible, so the smallest ones go to the loners. The stop rule in step 2 matters. The source suggests placing loners first and does not mention a stop. Take two apartments of 2 rooms, two loners and two social people. Placing both loners privately leaves no room for the other two.

The source's example output puts Mary and Tim in apartment 101. This code puts them in 103, because it shares the largest apartment. Both answers make all three people happy.

**Why it is optimal:** Suppose exactly $a$ loners live alone. They can use the $a$ smallest apartments, because moving one of them into a smaller apartment only frees rooms for everyone else. Let $m = P - a$ people remain.

*Seating for a fixed $a$.* With $t$ shared apartments, at most $\min(\text{their rooms}, m)$ people can have company. A larger $t$ never lowers this number. $t$ cannot exceed the multi-room count or $\lfloor m/2 \rfloor$, so step 3 takes the largest legal $t$. The people left over always fit one per apartment:

- If $t$ equals the multi-room count, the other apartments are single rooms. The leftover people fit because the total room count is at least $m$.
- If $t = \lfloor m/2 \rfloor$ and more multi-room apartments exist, at most one person is left over and a free apartment exists for that person.

*Choosing $a$.* Raising $a$ by one adds one happy loner. I show that it loses at most one happy social person, so the largest feasible $a$ is best. Here $a$ is below the number of loners, so the social people number at most $m - 1$. After the change, $m - 1$ people remain.

- If at least $\lfloor (m-1)/2 \rfloor$ multi-room apartments remain, at least $m - 2$ people can have company. The loss is at most one.
- If fewer remain and a single room also remains, then the apartment just removed was a single room too. The multi-room apartments are unchanged, and one person fewer competes for them. The loss is at most one.
- If fewer remain and all of them are multi-room, they can hold all $m - 1$ people with at least two in each. The loss is at most one.

The feasible values of $a$ form an unbroken range from 0. Each step removes an apartment with $c \ge 1$ rooms and one person, so the number of spare rooms never rises.

**Complexity:** The time is $O(P + A \log A)$ and the space is $O(P + A)$. Any method must read the input, which costs $\Omega(P + A)$. A counting sort can replace the sort after capping each room count at $P + 1$, which gives $O(P + A)$.

**Variants:**

- *Student dorm rooms.* Here a preference is about the room's capacity, so students do not affect each other's happiness. Give each student a bed of the preferred size while one exists. Then place the others in any free bed. The happy count is $\min(d_2, s_2) + \min(d_4, s_4)$, where $d$ is demand and $s$ is seats. No assignment can beat that, because each size has only $s$ seats. The time is linear in students plus beds.
- *Object design.* `Student` and `DormRoom` are plain data. The allocation rule lives in one function, so it can change without touching the data classes. In a larger design I would add an allocator class that holds the free beds and supports move-out.
- *If the preference means actual occupants.* A student who prefers four would then be happy only with three others in the room. That is a different problem, and I would ask before coding it. The code here does not solve it.

**Follow-ups:**

1. *A social person alone.* The source says this person is not happy. The score counts them as zero.
2. *One person in a large apartment.* I count them as living alone. Under the other rule, only a loner in a one-room apartment is happy. The number of happy loners could then not exceed the number of single rooms.
3. *Empty apartments and rooms.* Both are allowed here. If every apartment had to be used, the choice of private apartments would be constrained, and I would redo the proof.
4. *Defending the method.* I give the 2 and 2 counterexample to the version without a stop rule. Then I give the two-part proof above.
5. *At least $k$ housemates.* A shared apartment needs at least $k + 1$ rooms and at least $k + 1$ people. Smaller apartments cannot make a social person happy. I would start with a dynamic program over the apartments. The exchange argument above must be checked again, and I have not coded this case.
6. *Online arrivals.* No online rule matches the offline best on every input when the number of arrivals is unknown. Take one apartment with 2 rooms and one with 3 rooms, and let a social person arrive first.
   - Suppose the rule picks the 2-room apartment. Then three loners follow. The offline best makes two people happy, with one loner in the 2-room apartment and the rest together. The online rule ends with at most one happy person.
   - Suppose the rule picks the 3-room apartment. Then a second social person arrives. That person must join, because otherwise nobody is happy if the arrivals stop. A third social person must join for the same reason. A fourth is then forced to live alone, while the offline best splits the four into two pairs.

**Pitfalls:**

- Giving every loner a private apartment without checking that the others still fit.
- Using large apartments for loners, which wastes rooms.
- Leaving one social person alone when a third room could have taken them.
- Opening more shared apartments than $\lfloor m/2 \rfloor$.
- Forgetting that a lone leftover needs an apartment of their own.

**How to say it in the interview:**

1. Restate the two kinds of people and what makes each one happy. Ask about rooms, empty apartments and ties.
2. Say that brute force is exponential, and use it to define the target.
3. Say that loners should get the smallest apartments, and give the stop rule with the 2 and 2 example.
4. Explain the seating of the others: pairs first in the largest apartments, then fill.
5. Prove that one more private loner costs at most one social person.
6. Code the classes and the function, then test a lone social person, an odd count and a full building.
