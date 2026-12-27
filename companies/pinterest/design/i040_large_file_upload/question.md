# i040: Design a large-file upload service with offline notification

**Metadata:** kind system-design | topic ML system design | roles SWE | level IC14 | round virtual onsite system design, 45 minutes, diagram drawn in CoderPad | difficulty untagged | reported Aug 2026 (the trend listing says Sep 2026) | mentions 1

**Source:** a reported Pinterest interview (Aug 2026). The report itself names only five things: large files, batched requests, file validation, a synchronous API and an offline notification. The finer requirements below come from an expanded version of the question that nobody confirmed. Parts of the answer are reused from the bytedance bank (b101).

## Problem

Users need to send very large files to your service. Sending one takes a long time, and checking it afterward takes more time. Design the service so that a user can start an upload, send the file in pieces, close the app, and still learn how it ended.

The service must do the following:

- **Start quickly:** One synchronous call opens an upload. It answers right away with an upload ID and what the client needs to send the data, such as signed addresses or a way to ask for them.
- **Accept pieces:** The client splits the file into chunks and spreads them over several requests.
- **Validate at three points:** The service checks the file's details (name, declared size and type). It checks each chunk (index, size and checksum). It then checks the finished file (total size and whole-file checksum).
- **Process in the background:** When every chunk has arrived, the service joins them, scans the content for malware or banned material, and confirms the format. The client does not wait for this work.
- **Notify an absent user:** The service tells the user whether the upload succeeded or failed, even if the client is no longer connected.
- **Report status:** The client can ask at any time how far an upload has come.

Your answer should cover the API, the main components, the data model and the main workflows. Draw a diagram that shows how data moves. The candidate was told that the interviewer would use the drawing in the hiring debrief, so label it well enough to be read without you.

## Examples

The sources give no examples. These cases were written for this bank to show the expected behavior.

| Case | Events | Expected result |
|---|---|---|
| Normal upload | A client opens an upload for a 1,000,000,000-byte video with 16 MiB chunks. | The file has 60 chunks. The first 59 hold 16,777,216 bytes each, and the last holds 10,144,256 bytes. The finalize call returns at once, and a success notice arrives after the checks. |
| Lost response | The client sends the create request, the network drops the answer, and the client repeats the request with the same key. | Both requests give the same upload ID. Only one upload exists. |
| Failed chunk | Chunk 17 fails its checksum, and the other 59 chunks are stored. | The client resends chunk 17 only. |
| Closed app | The user closes the app right after finalize, and the scan finds malware. | The upload ends as failed. The user gets one visible notice with a reason, and the file is never served. |
| Early finalize | The client finalizes while chunks 8 and 9 are missing. | The call is refused, and the answer lists 8 and 9. The upload stays open. |

## Constraints

- The service handles large files and many uploads at the same time. The sources give no file size, traffic or latency numbers.
- Repeating a create request or a chunk request must not make a second file or damage the state.
- A failed chunk can be sent again alone.
- The design must say where the bytes live, which data must stay consistent, and how the service recovers from failures. It must also cover login, access rights, rate limits and cost.
- The round lasts 45 minutes, and the diagram has to be drawn inside CoderPad.

The expanded version puts the most weight on four points:

1. How does the synchronous API hand work to the asynchronous part?
2. How do chunk uploads stay idempotent and recoverable?
3. Where does each validation happen?
4. How is the offline notice delivered reliably?

## Variants

1. **Notification version:** This is the version above, and it comes from the detailed report.
2. **Short version:** The trend listing asks only for a service that uploads large files, with the keywords upload and storage. The notification part may be missing.
3. **Other readings of "sync API":** A later reader asked if it means sync between devices or after a shared edit. Nobody answered. The answer file shows how the design changes for device sync.
4. **Other reading of the notice:** The same reader asked if the notice follows an upload or a delete. Nobody answered that either.

## Follow-ups

The report names no follow-up from the interviewer. The two questions in variants 3 and 4 came from a reader. The probes below were written for this bank.

1. What does "synchronous API" mean here, and what if it means sync between devices?
2. Does the notice also cover deletes?
3. The server saves the finalize state and then crashes before it queues the work. What happens?
4. A worker dies after it joins the chunks but before it records the result. What happens?
5. Can a user ever receive the same notice twice? Can a notice be lost?
6. Why not send the chunks through your own API servers?
7. How do you check the whole-file checksum of a 50 GB file?
8. One user or partner opens thousands of uploads. How do you protect everyone else?
9. How much do abandoned uploads cost, and how do you limit that cost?
10. The scanner is down for two hours. What do users see?
11. "Batched requests" could also mean many files in one request. How would you support that?

## Assumptions

| Open point | Choice |
|---|---|
| Meaning of "synchronous API" | The create, status and finalize calls answer immediately. Only the processing is asynchronous. |
| Meaning of "offline notification" | It is a notice about the final result that reaches a user who is not connected. |
| Trigger of the notice | It follows a finished or failed upload. Deletes can use the same path later. |
| Meaning of "batched requests" | One file is sent as many chunks, and one API call can sign or report several chunks. |
| Largest and average file | They are 50 GB and 200 MB. |
| Traffic | It is 5 million uploads per day, and the peak is 5 times the average. |
| Client upload speed | It is 2 MB/s on average. |
| Chunk size | It is 16 MiB, and only the last chunk may be smaller. |
| Units | MB, GB, TB and PB are decimal. MiB is binary and is used only for chunks. |
| Session life | An upload expires 3 days after its last activity, and 7 days after its creation at the latest. |
| Notice channels | They are an in-app inbox and mobile push by default. Email is optional, and partners can use a webhook. |
| Delivery promise | Sending is at least once, and the inbox shows exactly one entry. |
| Latency target | The create, status and finalize calls take under 200 ms at p99. For files under 1 GB, 95% of notices are sent within 5 minutes of finalize. |
| Visibility | Nobody can read a file before it passes every check. |
| Object store features | It offers multipart upload, signed URLs, a checksum for each part, and strong read-after-write consistency. |
| Out of scope | The design leaves out download delivery, transcoding, file versions and shared editing. |
