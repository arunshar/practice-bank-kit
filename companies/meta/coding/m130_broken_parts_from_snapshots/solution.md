# m130: solution

**Clarifying questions:**

- Is a device with an empty set different from a device that is missing? The source says yes.
- Are day numbers consecutive? They need not be, so `K` uses subtraction.
- Do the snapshots arrive sorted? The code does not rely on it.
- Can one serial appear on two devices on the same day? I treat this as bad data.
- Is this a one-time batch job or a service that runs every day?
- Which error costs more, returning a good part or missing a bad one?

**Brute force:** For each serial, scan every snapshot to find the latest day and device that hold it. Then scan again for a later day on which that device has data. Let $N$ be the number of records, $E$ the number of (day, device) entries and $M$ the number of serials. The cost is $O(M (N + E))$. With $M = N = 10^5$ this is at least $10^{10}$ steps in the worst case.

**Optimal approach:** Keep two maps during one pass over the data.

1. For each serial, keep the latest day it appeared and the device that held it then.
2. For each device, keep the latest day on which it sent any data, including an empty set.

A serial is broken when its device's latest day is greater than the serial's latest day, and `last - d >= K`.

**The key insight:** The rule asks for a later day on which the last device has data without the part. The part appears nowhere after its latest day, so every later report from that device lacks it. One number per device is therefore enough. You do not need to store the report days or search them.

The rule "present on the final day means healthy" needs no extra code, because no device has data after the final day.

**Why it is optimal:** A correct program must read the whole input in the worst case. An unread record could be a later appearance of a reported part, which would remove it from the answer. An unread device entry could be the later report that adds a part to the answer. So the time is at least proportional to $N + E$. The output must be sorted, and comparison sorting of $B$ serials in arbitrary order needs $\Omega(B \log B)$ comparisons.

**Complexity:** The expected time is $O(D + N + E + B \log B)$, where $D$ is the number of days, $B$ is the number of broken parts and serials have bounded length. The extra space is $O(M + V + D)$, where $V$ is the number of devices.

**Variants:**

- **Threshold `K`:** It is one extra condition on the final filter. With whole day numbers, `K = 0` and `K = 1` give the same answer, because a reported part already has `d < last`.
- **Data up to one day:** Drop the snapshots after that day and run the same logic. The final day becomes the latest day that is left.

**Follow-ups:**

*1. What does a service report if it wakes up on a random day?*

It applies the same rules to the data it has, so it reports what looks broken so far. That answer can be wrong later. In the source example, on day 3 the service reports `S2` and `S4`. On day 5 `S2` reappears on `dev-B`, and `S3` is now missing. A serial can therefore enter the report and later leave it.

I would call these parts suspects and not send them back at once. For a service that runs every day, I would keep the two maps as stored state. A new day then costs time proportional to that day's snapshot. Producing the current list costs a scan of the serials.

*2. How would you reduce false positives?*

- **Wait longer:** Raise `K`. I would choose it from history, for example the gap that covers 99% of the parts that came back. That history leaves out gaps that are still open, so the estimate is likely to be low.
- **Ask for more evidence:** Require the last device to report without the part several times. One bad collection then cannot condemn a part.
- **Check other records:** Compare the suspect with maintenance tickets, the list of test parts and the spare shelf inventory.
- **Use two stages:** Mark a part as suspect first, and confirm it after a test or a technician's check. Let a part that reappears cancel its suspect mark.
- **Measure:** Track how many returned parts the vendor finds healthy. Set the threshold from the cost of a wrong return against the cost of a late one, including any warranty window.

The second idea needs, for each part, a count of the reports from its last device since the part was last seen. Reset the count whenever the part appears again.

**Pitfalls:**

- Sorting the string keys as text puts `"10"` before `"9"`.
- Reporting a part because its device is missing from a snapshot is wrong.
- Skipping devices with empty sets loses real evidence.
- Looking only at the next day misses a device that reports again after a gap.
- Flagging a part when it leaves a device, without looking at other devices, condemns test parts.
- Using list positions for `K` gives wrong answers when days are missing.
- A serial list given as a bare string would be read character by character. The code rejects it.

**How to say it in the interview:**

1. "A part is broken only if I never see it again, and its last device reported later without it."
2. "Missing data is not evidence, so a silent device never triggers a report. An empty set does."
3. "The simple way rescans all snapshots for each serial, which is too slow at $10^5$."
4. "I keep each serial's latest sighting and each device's latest report day. Those two maps decide every part."
5. "The pass is linear, and sorting the output adds $B \log B$. I will trace the example, then test a silent device, a move and the `K` boundary."
6. "In production the answer is provisional, so I would report suspects first and confirm them later."
