# w045: Spoken questions on locks, threads and hash tables

**Kind:** ml-fundamentals | **Topic:** arrays, hashing and prefix sums | **Roles:** SWE | **Level:** new grad | **Round:** part of a 45 min phone screen | **Reported month:** Aug 2026 | **Mentions:** 1

**Source:** a reported Waymo interview (Aug 2026)

## Problem

This entry covers the spoken half of a C++ phone screen. The round began with a close look at old resume projects, including the tools used and the way results were measured. It then spent about 30 minutes on a pthread debugging task (w014) and the talk that grew from it. A counting task (w013) came last. Answer each prompt aloud, as you would to an interviewer.

1. **Threads:** Discuss multithreading. Say what threads share, what goes wrong when they share it, and how you prevent that.
2. **Lock design:** Explain how you would design a lock, and how you would analyze whether the design is good.
3. **Lock guard:** Explain the RAII lock guard pattern and the bugs that it prevents.
4. **Hash table weakness:** You have just counted frequencies with a hash table. Explain how the table is built, and then name the weakness that follows from that structure.
5. **Collisions:** The values come from a small, fixed range. Explain how you would avoid collisions completely.

## Examples

The source gives no example for the spoken questions. The counting task from the same round supplies this data, which you can use for prompts 4 and 5.

```text
n = 8
nums = 5 1 5 65535 1 0 5 65535

value count
0 1
1 2
5 3
65535 2
```

## Constraints

- The source states no constraints for the spoken questions.
- The counting task has 0 <= n <= 10^6 and 0 <= nums[i] < 65536.
- The round needs C++ knowledge. The interviewer passed pointers to arrays and did not pass `std::vector` objects.

## Variants

The source reports no other version of these questions.

## Follow-ups

These follow-ups were reported.

1. The lock bug led to a wider talk about multithreading and lock design. The candidate felt that knowing the RAII lock pattern was enough.
2. The interviewer asked for the downside of a hash table, with a focus on its implementation. The candidate answered that every key could land in one bucket.
3. The interviewer then proposed an array with 2^16 entries, so that keys can no longer share a bucket.

The bank adds these practice follow-ups, which were not reported.

4. When should a waiting thread spin, and when should it sleep?
5. How would you count the values with several threads?
6. What changes if the values are 32-bit or 64-bit?

## Assumptions

- **Depth of the lock discussion:** The source does not describe it. This entry prepares a spinlock, a sleeping mutex and a contention analysis, and it treats the RAII guard as the minimum answer.
- **Meaning of the lock guard:** The source only names the RAII lock pattern. This entry takes it to mean a guard that locks in its constructor and unlocks in its destructor.
- **What is bounded by 2^16:** The report says that the vector size is below 2^16, while the written task bounds the values. This entry uses the bound on the values, because that bound makes indexing by value safe.
- **Lock API:** The debugging task used pthreads. This entry shows a pthread guard and also names the matching `std::mutex` tools.
- **Language standard:** The source names none. This entry assumes C++17 for normal code and C++20 for `atomic::wait`.
- **Kind and topic:** The bank files all spoken fundamentals under ml-fundamentals. The listed topic is the nearest one, because no topic covers concurrency.
