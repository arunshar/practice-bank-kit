# n028 answer: Design a prompt playground as a product

**Short version:** Traffic is below one request per second, so one Postgres database is enough and sharding is a waste of time. The hard parts are the 10 MB prompt and the sharing rules. A version never changes its content. Small bodies live in the row, and large bodies live in object storage as a full snapshot plus one small patch. A share link is a separate row that points to a version. Permission can change at any second and is checked on the server, while content never changes and can be cached anywhere.

**Suggested pace for 55 minutes:** Spend 5 minutes on scope and numbers, 7 on user flows, 10 on the schema and 10 on sharing. Spend 12 on large prompts, 5 on tabs and 6 on edge cases. Type each trade-off into the document yourself. If the interviewer keeps returning to one area, move the remaining time there. If the interviewer is silent, keep this order: schema, user flows, access and revocation, large bodies, viral traffic, then tabs and conflicts. Practice the five main tables (prompt, version, conversation, message and share link) until you can type them in 90 seconds.

**Clarify:**

- I would confirm that the three boxes are fixed, and I would say that a blob store sits beside the database behind the web server.
- I would ask whether running a prompt is in scope. I assume that a model API exists, and I store the results as conversations.
- I would ask whether two people can edit at once. I assume that several people may have edit rights, but there is no live cursor sharing at first.
- I would ask whether a link shows a fixed version or the newest one. I choose a fixed version by default, so an owner never publishes an edit by accident.
- I would ask whether 10 MB is a hard limit. I assume yes at launch.

**User flows:**

| Object | Meaning |
|---|---|
| Prompt | A named container with an owner. It has no text of its own. |
| Version | One saved state of the body and the model settings. Its content never changes. |
| Draft | One user's unsaved work on a prompt. It is private. |
| Conversation | One session of running a version. |
| Message | One turn in a conversation, by the user or the model. |
| Share link | Permission to view a version through a URL. |

1. **Create:** The user presses New. The browser makes the prompt ID and opens an empty editor at once. The server row appears with the first autosave.
2. **Edit:** The editor keeps text locally and autosaves a draft about two seconds after typing stops. The header shows "Draft saved", so the user knows that no version exists yet.
3. **Save:** The user presses Save. The draft becomes version N + 1, and the draft row is removed.
4. **Run:** The user presses Run. If the draft has unsaved changes, the server first stores them as an unnamed version. Every result then points to the exact text that produced it.
5. **Share:** The user picks a version and an audience, and then copies a link. The dialog shows what the viewer will see. It says that conversations are not included.
6. **Open a link:** The viewer sees a read-only page with the body and the settings. "Make a copy" creates a new prompt that the viewer owns, and the viewer pays for any run.

**Scale:**

| Quantity | Arithmetic | Result |
|---|---|---|
| Reads per day | 0.6 x 86,400 | about 52,000, or 5 per active user |
| Saves per day | 0.12 x 86,400 | about 10,400, or 1 per active user |
| Autosaves (my addition) | 10,000 users x 30 / 86,400 | about 3.5 per second, 17 at a 5x peak |
| Small prompt text | 1 M x 10 x 1 KB | 10 GB |
| New small versions per year | 10,400 x 365 x 1 KB | about 3.8 GB |
| Large prompts, if 1% are 10 MB | 10 M x 1% x 10 MB | 1 TB |
| Upload of 10 MB at 20 Mbps | 80 Mb / 20 Mbps | 4 s, or about 1.3 s if gzip gives 3x |
| 100 saves of a 10 MB prompt as full copies | 100 x 10 MB | 1 GB |
| The same saves as snapshots and patches | 2 x 10 MB + 98 x about 200 B | about 20 MB |

The 1% share of large prompts, the autosave count and the 3x compression are my guesses. I would check them against real data. They lead to three conclusions:

1. One Postgres primary with a standby handles the load. I would run two or more web servers for safety only.
2. A small share of large prompts can use 100 times more space than all the small ones. Large bodies should therefore leave the database.
3. Most of the round belongs to sharing and the 10 MB path.

**API:**

| Call | Purpose |
|---|---|
| `GET /prompts?cursor=` | List my prompts with title and preview, without bodies |
| `POST /prompts` | Create a prompt with a client-made ID |
| `GET /prompts/{id}/versions/{no}` | Return settings, and either the inline body or signed URLs |
| `PUT /prompts/{id}/draft` | Autosave one patch against a base version, with the expected draft revision |
| `POST /uploads`, then `POST /uploads/{id}/complete` | Get signed upload URLs, then check and register the blob |
| `POST /prompts/{id}/versions` | Save, using a base version and one of a body, a patch or an upload ID |
| `POST /prompts/{id}/shares` | Create a link with a version, an audience and an optional expiry |
| `PATCH /shares/{id}` | Revoke, restore or change the audience |
| `GET /s/{token}` | Open a shared page |
| `POST /s/{token}/copy` | Copy the shared version into my account |
| `DELETE /prompts/{id}` and `POST /prompts/{id}/restore` | Move to trash and bring back |
| `GET /prompts/{id}/versions/{no}/export?format=curl` | Build the API call |

A save of one added letter looks like this:

```text
POST /prompts/p_9/versions
{
  "versionId": "client-made-uuid",        // makes a retry safe
  "baseVersionNo": 7,
  "patch": [{"at": 4812377, "delete": 0, "insert": "s"}],
  "resultSha256": "…",                    // hash of the full new text
  "settings": {"model": "<model-id>", "max_tokens": 1024, "system": "..."}
}
```

- A 409 means that version 7 is no longer the latest, and the reply carries the latest version number.
- A 413 means that the body is over the limit.
- A 422 means that the rebuilt text does not match the hash. The client then sends the full body.
- Offsets count UTF-16 units, because browser strings use them. The server must use the same unit, and the hash catches any mistake.

**Data model:**

```text
app_user       (id, email, created_at)

prompt         (id, owner_id, title, preview, latest_version_no,
                copied_from_version_id NULL, created_at, updated_at, deleted_at NULL)

prompt_member  (prompt_id, user_id, role)            role is editor or viewer
               primary key (prompt_id, user_id)

prompt_version (id, prompt_id, version_no, parent_version_no, created_by, label NULL,
                settings JSONB, body_inline TEXT NULL,
                base_blob_id NULL, delta BYTEA NULL, preview_blob_id NULL,
                byte_len, sha256, created_at)

draft          (prompt_id, user_id, base_version_no NULL, revision, patch, body_blob_id NULL,
                settings, updated_at)
               primary key (prompt_id, user_id)

blob           (id, storage_key, sha256, byte_len, stored_len, codec, state, created_at)

share_link     (id, prompt_id, version_no NULL, audience, token_hash, token_encrypted,
                created_by, created_at, expires_at NULL, revoked_at NULL, revoke_reason NULL)
               audience is public, link or accounts
               version_no NULL means "follow the latest saved version"

share_account  (share_id, user_id)  primary key (share_id, user_id)

conversation   (id, user_id, prompt_id, version_id, title, created_at, last_message_at)

message        (id, conversation_id, seq, role, content NULL, content_blob_id NULL,
                status, input_tokens, output_tokens, created_at)
```

A version body has one of three storage forms:

- **Inline:** `body_inline` holds bodies up to 64 KB. This covers the 1 KB average with one row read.
- **Snapshot:** `base_blob_id` points to the full text, and `delta` is empty.
- **Patch:** `base_blob_id` points to a snapshot, and `delta` holds the change from that snapshot.

| Query | Index |
|---|---|
| My prompts, newest first | `prompt (owner_id, updated_at DESC) WHERE deleted_at IS NULL` |
| My trash, and the purge job | `prompt (owner_id, deleted_at) WHERE deleted_at IS NOT NULL` |
| Prompts that others gave me | `prompt_member (user_id)` |
| Version history, or one version | unique `prompt_version (prompt_id, version_no)` |
| Open a link | unique `share_link (token_hash)` |
| Links of a prompt, for the dialog and for delete | `share_link (prompt_id)` |
| Links that were sent to my account | `share_account (user_id)` |
| My recent conversations | `conversation (user_id, last_message_at DESC)` |
| Runs of one prompt | `conversation (prompt_id, last_message_at DESC)` |
| Messages in order | unique `message (conversation_id, seq)` |
| Is a blob still used? | partial indexes on each blob ID column |

I store some values twice, and each copy has a reason:

- **`latest_version_no`, `preview` and `updated_at` on the prompt:** The list page then reads no versions and no blobs. The save transaction updates them, so they cannot drift.
- **`last_message_at` on the conversation:** The history list sorts without touching messages. The cost is one more update per message.
- **`prompt_id` on the conversation:** It could come from the version, but the copy saves a join. A version never moves to another prompt, so the copy stays correct.
- **Owner name:** I do not copy it onto share links. Names change, and one join is cheap here.

Settings use JSONB because models accept different settings. The server checks them against a schema for the chosen model.

**Architecture:**

The interviewer fixed the picture, so I would not draw this in the round. I would type one line that says where the bytes go. This diagram is for study only.

```text
client  <------->  web server  <------->  Postgres   (rows, small bodies, patches)
   |                    |
   |                    +-- signs URLs -->  object storage  (snapshots, previews)
   |                                              |
   +------------ signed upload and download ------+-- CDN (downloads only)
```

- **Small path:** The body travels inside the normal JSON request and lands in the version row.
- **Large first save:** The browser compresses the text and uploads it straight to object storage. The web server only checks and registers it.
- **Large later save:** The browser sends a patch to the web server. Usually nothing goes to object storage.
- **Shared read:** The web server checks permission. The CDN delivers large bodies.

**Deep dives:**

**1. Upload and storage of a 10 MB prompt:**

1. A Web Worker computes the hash and compresses the text as a stream, so typing does not freeze.
2. The client asks for an upload and receives signed URLs. Files above 5 MB after compression use several parts, and a failed part is sent again alone.
3. The client reports completion. The server reads the object as a stream, stops if the decompressed size passes the limit, and compares the hash. That limit also blocks a small file that expands to a huge one.
4. The server marks the blob ready, and the save request then refers to it. A daily job removes uploads that no version ever used.

I choose 64 KB as the inline limit. Postgres can hold a 10 MB value, and I would say so, because it is a fair first release at this traffic. The reason to move is the possible 1 TB in the estimate. That much text would slow backups and replicas, and the database would also have to deliver every shared download.

Opening a large prompt must also feel fast. The server stores a separate object with the first 64 KB. The page shows that preview first and loads the rest in the background. The text stays read-only until the full body has arrived, because an edit to a partial body could be lost.

**2. Tiny edits to a huge prompt:**

- **While typing:** The editor uses a piece table or a rope, so one inserted letter does not copy 10 MB. Autosave sends one combined patch against the base version, and the server replaces the draft's old patch. The draft is always one row. A new prompt without a version, or a paste above 64 KB, goes through the upload path, and the draft then points to that blob.
- **On save:** The server rebuilds version 7, applies the patch and checks the hash. Reading and hashing about 10 MB should take a few hundred milliseconds. That is fine at 0.12 saves per second, and it removes a whole class of silent corruption.
- **What is stored:** The server combines the old patch with the new one and stores a patch against the snapshot. Patches never form a chain, so any version needs at most one snapshot and one patch.
- **When to write a new snapshot:** I do this after 50 versions, or when the patch passes 5% of the body. The first rule limits slow growth, and the second handles a large paste.

The practice case from `question.md` then works like this. A patch of about 200 bytes travels, the server adds one row, and a link pinned to version 7 still shows version 7. Sending the full body would move about 50,000 times more data.

The main alternative splits the text into chunks of about 64 KB and stores a list of chunk hashes. The cut points must depend on the content, because fixed cut points all shift after one insert. A one-letter edit then uploads about 64 KB plus the list, compared with about 200 bytes. Chunks are better for edits spread over the whole file and for users without a known base version. I prefer patches here because small edits are the stated case.

**3. Sharing and access:**

One function answers every request, and it runs on the server:

```text
can_view(prompt, user)  = owner, or member with any role
can_edit(prompt, user)  = owner, or member with role editor
can_open(link, user)    = link not revoked and not expired
                          and its prompt not deleted
                          and (audience is public or link
                               or the user is signed in and in share_account)
```

- **Public:** Anyone can open it, and search engines may list it.
- **Link only:** Anyone who has the URL can open it. The page tells search engines not to list it, and it sends no referrer to other sites.
- **Accounts only:** The viewer signs in first. A user who is not on the list gets a 403 that does not reveal the title.

The token has 128 random bits, so nobody can guess it. Lookup uses the hash. An encrypted copy lets the owner press "Copy link" again next week. A leaked table alone then gives nobody a working link.

**4. Revocation in two layers:**

The web server decides who may read. A signed URL then lets the browser fetch a large body for 60 seconds. The two layers give a clear promise:

| Audience | Page stops within | New large downloads stop within |
|---|---|---|
| Accounts only | the next request, with no cache | 60 s |
| Link only | 5 s, from the server's cache of link rows | 65 s |
| Public | 35 s, from a 30 s CDN page cache plus 5 s, and sooner after a purge | 65 s |

This delay is a choice. A shorter URL life means more signing and more failed slow downloads, because a download must start before the URL ends. A download that has already started can still finish. A viewer who asks for the full body after 60 seconds needs a new URL, so the page requests one and the server checks permission again. If a customer needs an instant cut, the web server can stream the body itself for account-only links. The UI should also say plainly that revoking cannot erase what a person has already read or copied.

**5. A viral link:**

Suppose one link gets 1 million views in an hour. That is 278 views per second on average and about 1,390 at a 5x peak.

- **Database:** Each web server caches the link row for 5 seconds and lets only one request refresh it. Four servers then send at most 0.8 queries per second for that link.
- **Bandwidth:** A 10 MB body is about 3.3 MB compressed, so 1,390 per second would be about 37 Gbps. The first view therefore sends only the 64 KB preview, which is about 0.7 Gbps before compression, and the CDN serves it. The full body loads when the viewer scrolls or asks for it.
- **Cache keys:** The key is the blob ID. The content never changes, so the CDN never holds an old body. The CDN checks the signature before it serves a cached copy.
- **One object per body:** When an owner shares a version in patch form, the server writes its full text as a new snapshot. The CDN then serves one file, and viewers do not apply patches.
- **View counts:** The servers add counts in memory and write a total every 10 seconds. One update per view would make every request wait for the same row.
- **Cost:** A viewer must copy the prompt before a run. A viral link can never spend the owner's money.

**6. Many tabs with large prompts:**

Browser text can take two bytes per character. Twenty tabs with 10 MB each then hold up to 400 MB before the editor adds its own data. The rules are:

- **Draw only what is visible:** The editor renders the lines on screen and a small margin. A 10 MB JSON file may be one single line, so long lines are also split into display segments.
- **Release hidden tabs:** After one minute in the background, a tab confirms that its draft is stored on disk in IndexedDB. It then drops the text and keeps only the cursor and the scroll position. If the disk write fails, it keeps the text.
- **Move heavy work away:** Hashing, compression, search and diffs run in a worker. Tabs use one shared worker where the browser supports it.
- **Turn off costly extras:** Syntax colors and live token counts stop above 1 MB. The page shows an estimate of one token per 4 bytes with a "Count exactly" button.
- **Same prompt in two tabs:** A browser lock gives one tab the right to edit. The other tab shows a read-only view with a "Take over" button.

My target is that 95% of key presses appear within 50 ms on a 10 MB prompt with 20 tabs open.

**7. Conflicts, undo and delete:**

A save runs in one short transaction, after the body has been rebuilt and checked:

```sql
BEGIN;
SELECT latest_version_no FROM prompt
 WHERE id = :p AND deleted_at IS NULL FOR UPDATE;
-- if it differs from :base, roll back and return 409
INSERT INTO prompt_version (...) VALUES (..., :base + 1, ...);
UPDATE prompt SET latest_version_no = :base + 1, preview = :pv, updated_at = now()
 WHERE id = :p;
DELETE FROM draft WHERE prompt_id = :p AND user_id = :u AND revision = :rev;
COMMIT;
```

- **Retry:** The server first looks for `versionId`. If it exists with the same hash, the server returns that version and writes nothing.
- **Version conflict:** The client loads the common base and the newer version, and then tries a three-way merge. Changes in different places merge, and the user reviews the result before saving. Changes in the same place appear side by side. The user picks one, edits by hand or saves a separate copy. Prompt wording is sensitive, so I never merge silently.
- **Undo while editing:** The editor keeps a local list of changes. It is stored with the draft in the browser, so undo survives a reload on the same device.
- **Undo after a save:** If version 8 is the latest, "Restore version 5" creates version 9 with the old content. History only grows, so a restore can also be undone.
- **Delete a prompt:** One transaction sets `deleted_at` and revokes the active links with the reason `prompt_deleted`. Shared pages then show a neutral "no longer available" page. Copies that others made are their own prompts, and they stay. The delete dialog says so.
- **Restore a prompt:** The prompt returns from trash within 30 days. Its links stay off, and the page offers to turn those specific links back on. An owner may have forgotten who has them.
- **Restore a share:** Turning a link back on clears `revoked_at`, so the old URL works again. If a link leaked, the owner should make a new one with a new token.
- **Final purge:** After 30 days a job deletes the rows. A blob is deleted only when no version, draft or message refers to it, because a copied prompt may share its snapshot.

**8. From a version to an API call:**

The server turns the settings and the body into one Messages API request. The settings give the model, the output limit and the system prompt, and the body becomes the user message. The user can copy JSON, a curl command or an SDK snippet.

```bash
curl "$ANTHROPIC_BASE_URL/v1/messages" \
  -H "x-api-key: $ANTHROPIC_API_KEY" \
  -H "anthropic-version: 2023-06-01" \
  -H "content-type: application/json" \
  --data @request.json
```

```json
{
  "model": "<model-id>",
  "max_tokens": 1024,
  "system": "You are a careful editor.",
  "messages": [{"role": "user", "content": "<version body>"}]
}
```

- One request builder serves Run and Export, so the exported call matches what the playground ran.
- The snippet uses a placeholder for the key. The page never prints a real key.
- The body goes into a file, because quotes inside a prompt would break a shell command. A JSON library writes the file.
- Template fields such as `{{name}}` are filled before the JSON is written. A missing value stops the export with a clear message.
- The builder leaves out any setting that the chosen model does not accept.
- A 10 MB body is about 2.5 million tokens. Run and Export warn that the call will not fit, and they never cut text silently. The user can run a selected part, or build a retrieval step that picks the useful sections.

**Trade-offs:**

| Decision | Gain | Cost |
|---|---|---|
| Versions never change their content | Links, runs and caches stay correct | More rows, and a restore adds a version |
| Inline up to 64 KB, blob above that | Most prompts need one row read | Two code paths to test |
| Patch against a snapshot | Tiny saves, and at most two reads per version | The server combines patches and rewrites snapshots |
| Rebuild and hash on every save | Damage is found at once | A few hundred milliseconds on large saves |
| Links pinned to a version by default | No accidental publishing | Owners must share again after an edit |
| Signed URLs that last 60 s | The CDN carries the traffic | Revocation has a known delay |
| Links stay off after a prompt restore | No surprise exposure | One extra click |
| Conflict check and no live editing | Simple and easy to explain | Two editors sometimes have to merge |

For a first release in two weeks, I would keep versions, the conflict check, pinned links and revocation. I would store every body in Postgres with a lower size limit. The storage columns make the later move to blobs invisible to users.

**Failure modes and monitoring:**

| Failure | Handling | What the user sees |
|---|---|---|
| Upload stops halfway | Send only the missing parts again | A progress bar that continues |
| The blob exists but the save fails | Retry with the same `versionId`, and clean unused blobs later | "Not saved yet", with the draft kept |
| Rebuilt text does not match the hash | Reject the save, ask for the full body and raise an alert | A slower save |
| The server is unreachable | Keep the draft on the device and retry with growing waits | "Offline, saved on this device" |
| Browser storage is full | Keep the text in memory and do not release the tab | A warning to save now |
| CDN purge fails | The short cache and URL lifetimes still end access | No visible change |
| A viral link hits a cold cache | One refresh per server, and stale page data for a few seconds | A normal page |

- **Speed:** I would track key press delay by prompt size, time to first text, time to a full body, and save time by storage form.
- **Correctness:** I would track hash mismatches, 409 rate, failed merges and drafts that were never recovered. The target for hash mismatches is zero.
- **Sharing:** I would track the time from revoke to the last successful read. A test link that is revoked every few minutes measures it. I would alert above 65 seconds.
- **Storage:** I would track the average patch size, the snapshot count and the size of unused blobs.
- **Product:** I would track the share of new prompts that get a second version, the share that are run, copies per shared link, and exports. Exports matter most, because they show that a prompt left the playground for real use.

**Tests:** Random edits go through the patch code, and each rebuilt version must equal the editor text, with emoji included. A table test covers every audience, role and link state. Two saves from the same base must give one success and one 409. A browser test types into a 10 MB file that has only one line.

**Follow-ups:**

1. **One or two characters each time:** The client sends a small patch, the draft stays one row, and a save adds one row with a patch against the snapshot. The key trade-off is server work at save time against network and storage. Deep dive 2 has the details.
2. **Sharing and viral traffic:** A link is a row that points to a version. The server checks permission with a 5-second cache, and the CDN serves content that never changes. Deep dives 3 to 5 have the details.
3. **Large uploads:** The browser compresses in a worker and uploads parts to object storage with signed URLs. The server checks the size and the hash before any version can point to the blob.
4. **A real API call:** One builder turns the settings and the body into a Messages API request, and Run uses the same builder.
5. **Revoke speed:** The page stops within 0 to 35 seconds, depending on the audience, and new large downloads stop within 65 seconds. The second number comes from the 60-second URL.
6. **Live editing:** I would add a WebSocket and one owner process per open prompt that puts changes in order. A CRDT or operational transforms would merge them, and versions would remain the saved points. I would first check the 409 rate, because a low rate means that few people need this.
7. **1,000 times the traffic:** The rates become about 600 reads and 120 saves per second, plus about 3,500 autosaves. Read replicas serve lists. Autosave is now the main write load, so I would send it less often or move drafts to a key-value store. If one database is still too small, `prompt_id` is the split key for versions and drafts, and a small table finds links by token.
8. **Secrets in shared prompts:** The share dialog scans for text that looks like an API key and warns before it creates the link. Public pages have a report button and a takedown path. Shared text is always shown as plain text, so a prompt cannot run code in the viewer's browser.

**What a strong answer shows at each level:**

The source gives no level for this question, so these bands are this bank's own view.

- **Mid level:** The candidate defines the objects, writes a working schema with sensible indexes and gives clear save and share flows. They accept the hint that the traffic is small, and they move large bodies to object storage.
- **Senior:** The candidate says within five minutes that scale is not the problem. They separate changing permission from fixed content and give a number for revocation delay. They handle tiny edits with patches and snapshots, and they answer conflicts and deletes with clear product choices.
- **Staff:** The candidate also explains what they would leave out of the first release and which measure would change their mind. They notice hidden issues, such as shared snapshots at purge time, links after a restore, one-line 10 MB files and secrets in public links. They lead the round, and they still follow the interviewer's interest.

A weak answer spends ten minutes on sharding, draws boxes after being told not to, or says "use a CRDT" with no user need.
