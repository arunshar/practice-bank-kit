# j024: Solution

**Clarifying questions:**

- Where do the transaction ID and the timestamp come from? The sample records have neither, so I read optional keys and otherwise generate them.
- What are the exact field widths, the padding side and the line ending? Does the last line end with a newline?
- What does the login call look like, and how long does a key live?
- What does the submit endpoint do when it receives the same file twice?
- Do bank records carry my transaction ID, or do I match on amount and time? How large can the time difference be?
- Can one payment have several bank records or several disputes? Can a dispute cover part of a payment?
- What exactly goes into the settled total, and what does the report look like with disputes?

**Brute force:** For each of the $N$ clearing entries, scan all $M$ bank records for the same ID, and then scan all $D$ disputes. This takes $O(N(M + D))$ time. It is correct, and the tests use the same idea as a check. With $10^5$ entries and $10^5$ records it needs about $10^{10}$ comparisons, which is too slow in Python.

**Optimal approach:** The key insight is that this is a join. Group the bank records by transaction ID in a dictionary, and then look up each entry once.

1. **Read:** Turn the JSON into typed `Payment` records and check every field at this border. Later code can then trust its input.
2. **Write the file:** One function formats all lines and one function parses them back. The round trip catches padding errors before the server does.
3. **Call the API:** `ClearingClient` takes a `send` function. One helper handles retries, one adds the key and handles a 401, and one decodes the JSON. The endpoint methods stay short.
4. **Match by ID:** Walk through the entries in file order. The group for an ID is empty (missing), has a record that agrees (matched), or has only records that disagree (mismatched). Bank records that no entry used are unexpected.
5. **Apply disputes:** Group the disputes by transaction ID. Look at each group as a whole, because the sum of several partial disputes decides whether they fit the payment. Subtract the applied amounts from the matched totals.

In the source sample, the file has two lines. If the bank confirms both and the second payment is fully disputed, then the settled total is $168943 - 77855 = 91088$.

**Why it is optimal:** Suppose a correct program never looks at some clearing entry, bank record or dispute. Changing that item can change the report, but the program would give the same answer as before. So every correct program must read all the input, which takes $\Omega(N + M + D)$ time. The ID join meets this bound in expected time.

**Complexity:** Let $L$ be the total number of characters in the merchant names, the bank IDs, the dispute IDs, the statuses and the transaction IDs that the service sends. None of these strings has a length limit. Reading and matching by ID take $O(N + M + L)$ expected time, and the disputes add $O(D)$. Each line of the clearing file has a fixed width, so writing and parsing the file take $O(N)$ expected time. The function `format_payments` pads every merchant name to the longest one. If that name has $w$ characters, the printed table takes $O(N(w + 1))$ time and space, which can be far more than the size of the input. The rest of the program takes $O(N + M + D + L)$ space. The time variant takes $O(N \log N + M \log M + L)$ expected time because of sorting. The network time will usually be larger than all of this.

**Variants:**

1. **No shared ID (`reconcile_by_time`):** Group both lists by currency and amount. Sort each group by time and walk through both lists with two pointers. If the oldest entry and the oldest record are within the tolerance, pair them. Otherwise the older one of the two is too old for everything that remains on the other side, so skip it.

   This gives the largest number of pairs. Skipping is safe, because later items on the other side are even further away. Now suppose the two oldest items $e$ and $r$ are within the tolerance $t$. Take any best pairing of the remaining items.

   - If it uses neither $e$ nor $r$, then adding their pair would make it larger, so this case cannot occur.
   - If it uses only one of them, replace that pair with $(e, r)$. The count stays the same.
   - If it has $(e, r')$ and $(e', r)$, replace them with $(e, r)$ and $(e', r')$. We know that $e \le e'$ and $r \le r'$. Then $r' - e' \le r' - e \le t$ and $e' - r' \le e' - r \le t$, so the new pair is also valid.

   So some best pairing contains $(e, r)$, and the same argument applies to the rest. Taking the closest record first can lose a pair. With entries at 100 and 160, records at 150 and 210, and a tolerance of 50, the closest pair is 160 with 150, and then nothing else fits. The two-pointer walk finds both pairs.

   This variant cannot prove which of two equal payments a bank record belongs to. I would mark such matches as probable in the report, because a dispute names one exact transaction.

**Follow-ups:**

1. **Upload timeout:** After a timeout, the client cannot know whether the server stored the file. I send an `Idempotency-Key` that is a hash of the file content, so every attempt carries the same key and the server stores one file. This works only if the server supports such a key, and in this entry that is my assumption. If it does not, I would ask for a way to look up a file before I send it again.
2. **Status 400:** I print the response body first. Then I print the `repr` of the first line, because it shows spaces and line endings. I compare its length and its fields with the example from the instructions. Sending a file with one line also separates format errors from data errors. I do not retry a 400, because the same bytes would fail again.
3. **Expired key:** The client logs in again after a 401 and repeats the call once. A second 401 means that the credentials or permissions are wrong, so the client raises an error and does not loop. The upload keeps its idempotency key, so this repeat is safe too.
4. **Pages:** Only `_fetch` changes. It asks for the next page with the cursor from the last answer until there is no cursor. The records may shift between pages, so I would drop exact repeats of a bank ID and raise an error for conflicting ones. I would also stop when a cursor repeats.
5. **Later runs:** I would store each run with its file ID, inputs and report, and never edit an old report. A new bank record or dispute creates an adjustment that points to the old transaction. A payment that is missing today can be only late, so it gets a status such as pending and an age limit before a person is alerted.
6. **Several bank records per payment:** With a shared ID, compare the entry with the sum of its group and add a partly settled state. The dictionary already holds the whole group, so the change is local. Without an ID, finding records that add up to an amount is the subset sum problem, which is NP-hard in general. I would limit the time window and the group size there, and send unclear cases to a person.
7. **Files larger than memory:** Split both sides into partitions by a hash of the transaction ID and reconcile one partition at a time. Equal IDs land in the same partition, so the result is the same apart from the order. Two externally sorted files and a merge also work. A database join is the simplest choice when the data is already in one.
8. **Twenty minutes left:** I finish a correct upload before I start matching, because each part depends on the one before it. In a September 2026 report, small bugs cost a candidate most of the round. Part 2 was done with about ten minutes left, the interviewer stopped there, and the feedback placed integration below the expected level. I would test one line against the real server early, and keep the retry logic to one short function.

**Pitfalls:**

- Python treats `True` as an integer, so `isinstance(x, int)` accepts a JSON `true` as an amount of 1. The test `True == 1` also holds, so the record count needs a type check too.
- `json.loads` raises `RecursionError` for very deep nesting, and that is not a `ValueError`. The code turns it into the documented error.
- `str.isdigit` accepts digits from other scripts. The parser compares with the ten ASCII digits.
- `zfill` and `ljust` do not shorten a long value. A long value shifts the line, and cutting it changes money. The code raises an error in that case.
- Adding USD cents to EUR cents gives a number without a meaning. Dividing by 100 for display is wrong for currencies such as JPY, so the program prints the smallest unit.
- Local time in the timestamp field moves payments by hours. The code uses UTC everywhere.
- Generated IDs depend on the file order and start at 1 in every run. A real system needs IDs that stay the same and are unique across runs.
- A 200 status alone does not prove that the upload worked. The code also checks the status text and the record count.
- Never print the API key or the secret while you share your screen.

**How to say it in the interview:**

1. "I will read the instructions first and write down the exact line format and the shape of each answer. The sample has no ID and no timestamp, so I want to confirm where they come from."
2. "I will start with typed records and checks at the border. I will print the totals per currency and compare them with the file by eye."
3. "For the clearing file, I will write one formatter and check one line against your example. Then I will log in, send it and check the record count."
4. "All calls go through one small client. It retries network failures and temporary server errors such as 503, but it does not retry a 400. The upload has a stable key, so a repeat does not store a second file."
5. "Comparing the lists is a join on the transaction ID. I build a dictionary of the bank records, so the work is linear. Each item ends in exactly one group: matched, mismatched, missing or unexpected."
6. "Disputes reduce the settled total only for matched payments. I list the ones I cannot place, so no money disappears from the report without a trace."
