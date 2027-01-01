"""How much prompt text the GPU must read again under three history rules. Run: python3 context_sim.py

Each turn sends fixed rules, some history and a new message. The GPU keeps the work of the last prompt,
so it only has to read the part of the new prompt that differs from it. Sizes are in tokens, and
changing the start of the history invalidates everything after the fixed rules."""
from __future__ import annotations

RULES, QUESTION, ANSWER, SUMMARY = 500, 200, 300, 200


def next_start(sizes: list[int], start: int, high: int, low: int) -> int:
    """Return the index of the first message to send.

    `start` stays the same while the messages from it on fit in `high` tokens. Otherwise it moves
    forward until at most `low` tokens are left. The newest message is always sent."""
    if not 0 <= low <= high or not 0 <= start < len(sizes):
        raise ValueError("need 0 <= low <= high and a start inside the list")
    total = sum(sizes[start:])
    if total <= high:
        return start
    while total > low and start < len(sizes) - 1:
        total -= sizes[start]
        start += 1
    return start


def simulate(turns: int, high: float, low: float, summary: int = 0) -> tuple[float, float, int]:
    """Return (mean prompt size, mean tokens read again, largest read) per turn for one conversation.

    When messages are left out, `summary` tokens stand in for them."""
    sizes: list[int] = []
    start, prompts, reads = 0, [], []
    for turn in range(turns):
        sizes.append(QUESTION)
        new_start = next_start(sizes, start, high, low)
        prompt = RULES + (summary if new_start else 0) + sum(sizes[new_start:])
        if turn == 0:
            read = prompt
        elif new_start == start:
            read = QUESTION                      # The earlier prompt and answer are still held.
        else:
            read = prompt - RULES                # Only the fixed rules still match.
        start = new_start
        prompts.append(prompt)
        reads.append(read)
        sizes.append(ANSWER)
    return sum(prompts) / turns, sum(reads) / turns, max(reads[1:], default=0)


if __name__ == "__main__":
    print("turns  rule                     mean prompt  mean read  largest read after turn 1")
    for turns in (20, 100):
        for name, high, low, summary in (("send everything", 10**9, 10**9, 0),
                                         ("drop the oldest each turn", 6000, 6000, 0),
                                         ("cut in blocks + summary", 6000, 3000, SUMMARY)):
            prompt, read, largest = simulate(turns, high, low, summary)
            print(f"{turns:5d}  {name:26s} {prompt:10.0f} {read:10.0f} {largest:10d}")
