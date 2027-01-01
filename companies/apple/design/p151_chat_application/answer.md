# p151: Design answer

**Short version:** Accounts live in a small store that is replicated by majority vote across three regions, because a wrong answer there is a security problem. A password is kept only as a salted, memory-hard hash that is also encrypted with a key outside the database. Messages are far larger, so each chat has one home region that gives every message the next number and stores it in three zones. Live delivery over WebSocket is a fast hint on top of that stored row. A device that was away asks for everything after the last number it holds.

**A 45-minute plan:** Use 5 minutes for questions, 4 for scale, 8 for sign-up and sign-in, 8 for the message path, 10 for regions and failures, 5 for scaling and 5 for follow-ups. The interviewer was a security engineer, so reach the password section early.

**Clarify:**

| Question | Assumption |
|---|---|
| How many people use it, and how much do they write? | 50 million a day, with 40 messages each |
| How large can a group be? | 250 members |
| Does offline support cover writing as well as receiving? | Yes, both |
| Must the service survive the loss of a region? | Yes, with a short pause |
| May a confirmed message ever be lost? | Never for a zone failure. A region failure needs its own discussion. |
| Can the server read messages? | In version 1, yes. I keep the body opaque so that end-to-end encryption can follow. |
| How do people register? | With an email address or a phone number, then a password or a passkey |

I would say one sentence about priorities. Account data must be correct in every region, while message delivery must be fast and must never lose a confirmed message. The two needs lead to two different replication choices.

**Scale:**

All inputs are assumptions from `question.md`.

| Quantity | Arithmetic | Result |
|---|---|---|
| Messages per day | 50M x 40 | 2.0 billion |
| Average rate | 2.0B / 86,400 s | about 23,000 per second |
| Peak rate | 23,148 x 4 | about 93,000 per second |
| Message bytes per day | 2.0B x 500 B | 1 TB |
| One year, 3 copies in each of 2 regions | 365 TB x 6 | about 2.2 PB |
| Recipients per message | 0.8 x 1 + 0.2 x 9 | 2.6 |
| Chat-list updates at peak | 92,593 x (2.6 recipients + 1 sender) | about 333,000 per second before merging |
| Device deliveries at peak, all devices online | 92,593 x (2.6 x 2 + 1 other sender device) | about 574,000 per second |
| Gateways per region | 30M sockets / 2 surviving regions / 250,000 each | 60, so 180 in total |
| Heartbeats | 30M / 30 s | 1 million per second, handled in gateway memory |
| Password hashes at peak | (1M sign-ups + 5M sign-ins) / 86,400 x 10 | about 694 per second |
| Cores for hashing | 694 x 0.1 core-seconds | 69 busy cores, or about 140 at 50% use |

These numbers give three conclusions.

- The text itself is small. The chat-list updates and the open sockets decide the size of the fleet.
- Each region runs at two thirds of its socket capacity on a normal day. The spare third is the price of surviving a lost region.
- Password hashing is slow on purpose, so it needs its own machines. Without them, a flood of sign-ins could take CPU time away from messages.

**API:**

Accounts and history use HTTPS. Messages use one WebSocket per device over TLS.

```text
POST /v1/registrations            {login}                     -> 202 {registration_id}
POST /v1/registrations/{id}/code  {code}                      -> 200 {registration_token}
POST /v1/accounts                 {registration_token, handle, password | passkey,
                                   device_public_key}         -> 201 {user_id, device_id}
POST /v1/sessions                 {login, password | passkey_proof, device_public_key}
POST /v1/sessions/challenge       {device_id, signature}      -> {access_token, expires_in: 900}
DELETE /v1/devices/{device_id}                                sign out a lost phone

Client to server                                Server to client
  AUTH  {access_token}                            SENT     {client_msg_id, chat_id, epoch, seq}
  SEND  {client_msg_id, chat_id, body}            MESSAGE  {chat_id, epoch, seq, sender_id, body}
  ACK   {chat_id, epoch, delivered_seq}           RECEIPT  {chat_id, read_seq, reader_count}
  READ  {chat_id, read_seq}                       CHALLENGE {nonce}

POST /v1/chats                    {type, member_ids}
GET  /v1/chats/{id}/messages?after_seq=&limit=100
POST /v1/sync                     {cursors: {chat_id: {epoch, seq}}}
POST /v1/media                    -> {media_id, signed_upload_url}
```

- `SENT` means that the message is stored safely. It does not mean that anyone received it.
- The first call gives the same reply whether or not the login already has an account.
- The access token travels in the first frame. A token in the address would end up in proxy logs.
- The server takes the sender from the session and ignores any sender that the client names.

**Data model:**

| Table | Key | Main fields | Where it lives |
|---|---|---|---|
| `directory` | `login_mac` or `handle` | `user_id` | global store |
| `account` | `user_id` | encrypted login, home region, state | global store |
| `credential` | `user_id, type` | password record or passkey public key, changed_at | global store |
| `device` | `user_id, device_id` | public key, push token, revoked_at | global store |
| `registration` | `registration_id` | `login_mac`, code MAC, tries, expires_at | region where it began |
| `chat` | `chat_id` | home region, epoch, last_seq, member_count | chat's home region |
| `member` | `chat_id, user_id` | role, joined_seq, left_seq, read_seq | chat's home region |
| `message` | (`chat_id`, bucket), `seq` | epoch, sender, client_msg_id, body, media_id, created_at | chat's home region |
| `send_key` | `chat_id, sender_device, client_msg_id` | seq, body hash, expires after 30 days | chat's home region |
| `user_chat` | `user_id, chat_id` | latest_seq, read_seq, last_message_at, muted | user's home region |
| `device_cursor` | `user_id, device_id, chat_id` | epoch, delivered_seq | user's home region |
| `session` | `user_id, device_id` | gateway | memory of the region where the device is connected |

- `login_mac` is a keyed hash of the normalized email address or phone number. A plain hash is weak here, because an attacker can list all phone numbers.
- A bucket holds 100,000 messages, or about 50 MB, so a busy chat never becomes one huge partition.
- `user_chat` keeps one row per chat. A user who missed 500 messages in a chat still has one row to read.
- All identity rows fit in a small store. At 200 million accounts and an assumed 2 KB each, they take 400 GB.

**Architecture:**

```text
                 clients (local database, outbox, device private key)
                     |  nearest region by DNS or anycast
   +-----------------+------------------+---------------------------+
   v                                    v                           v
 REGION A                            REGION B                    REGION C
 [Load balancer]                      same parts                  same parts
   |            \
   v             v
 [Gateways]   [Identity API] --> [Hash workers: 140 cores, own pool]
   |                 |
   |                 v
   |        [Global store: directory, account, credential, device]
   |         one copy per region, a write needs 2 of 3 regions
   v
 [Message service] -- SEND goes to the chat's home region
   |
   v
 [Chat store: 3 zones] --- async copy ---> standby copy in another region
   |  change stream
   v
 [Fan-out workers] --> [user_chat rows in each member's home region]
   |        \--------> [Session map] --> gateway --> connected devices
   v
 [Push service] --> phones with no open socket

 [Key service, hardware-backed]: password wrapping key, login MAC key, code MAC key
```

**Deep dives:**

**1. Registration and passwords**

The report says that this part got the most attention, so I go step by step.

1. The user submits an email address or a phone number. The service always answers 202.
2. If the login is free, the service sends a 6-digit code. If the login already has an account, it sends a message that says so. Only the real owner sees which one happened. Both messages go through a queue, so the reply takes the same time in both cases.
3. The service stores a keyed hash of the code. A plain hash of 6 digits can be reversed by trying one million values. A code lives for 10 minutes and allows 5 tries.
4. The user picks a passkey or a password. I offer the passkey first, because the server then stores only a public key and there is no shared secret to steal.
5. A password needs at least 12 characters and must not appear in a list of leaked passwords. I add no rules about symbols, since they make passwords harder to remember and not much harder to guess.
6. One transaction in the global store claims the login and the handle and creates the account, the credential and the device.

**What the credential row holds:** The password arrives over TLS and is hashed at once. It is never logged, queued or stored.

- I use Argon2id with a random 16-byte salt for each user. I tune it to about 0.1 core-seconds and 64 MB, and I check the settings against current security guidance.
- The row stores the algorithm, its settings, the salt and the hash. The next successful sign-in can then upgrade an old record.
- The result is also encrypted with a key from the key service. A copy of the database alone is then useless for guessing. The key can change without asking users for anything.

Bcrypt is also acceptable, but it reads only the first 72 bytes of the input. SHA-256 is a poor choice even with a salt, because it is built to be fast.

**What an attacker gains:** Suppose the attacker also gets the wrapping key. One guess for one user then costs 0.1 core-seconds, so a list of one million common passwords costs about 28 core-hours for each user. At an assumed 10 billion guesses per second for a fast hash, the same list takes 0.1 milliseconds. The salt forces the attacker to repeat the work for every user.

This short model shows the record and the check. I ran it. The Python standard library has scrypt and not Argon2id, so the sketch uses scrypt.

```python
import hashlib
import hmac
import secrets

DEFAULT = {"n": 2**14, "r": 8, "p": 1}

def make_record(password: str, settings: dict[str, int] = DEFAULT) -> dict:
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(password.encode(), salt=salt, dklen=32, **settings)
    return {"algorithm": "scrypt", "settings": settings, "salt": salt, "hash": digest}

def check(password: str, record: dict) -> bool:
    digest = hashlib.scrypt(password.encode(), salt=record["salt"], dklen=32, **record["settings"])
    return hmac.compare_digest(digest, record["hash"])

DUMMY = make_record(secrets.token_hex(16))

def sign_in(password: str, record: dict | None) -> bool:
    """An unknown login does the same hashing work as a known one."""
    matches = check(password, record if record is not None else DUMMY)
    return matches and record is not None
```

**2. Sign-in, sessions and abuse**

- **Sessions without a stored secret:** Each device makes a key pair, and the private key stays in the phone's secure hardware. The server stores the public key. Every 15 minutes the server sends a random challenge, and the device signs it to get a new access token. A stolen database therefore holds no session secret.
- **Load:** 30 million connected devices / 900 s is about 33,000 checks per second. These are reads from the local copy of the global store, so they cause no traffic between regions.
- **Guessing attacks:** I limit failed sign-ins per account, per network and per device. I slow down and ask for a second step before I lock an account, because a hard lock lets a stranger lock out the real owner. I also watch for one password tried on many accounts, which per-account limits miss.
- **Hash floods:** Cheap limits run before the hash. The hash workers have a short queue and return 503 when it is full, and signed-in users are not affected.
- **Fake sign-ups:** Text messages cost money, so I cap codes per phone prefix and per network. On Apple devices, a device attestation service can show that the request comes from a real copy of the app.
- **Same answer, same time:** A wrong password and an unknown login return the same error after the same hashing work.

**3. The message path**

1. The phone writes the message to its local outbox with a random `client_msg_id` and shows it at once.
2. The gateway forwards `SEND` to the message service in the chat's home region.
3. The service checks membership and the expected epoch, and it picks `seq = last_seq + 1`.
4. One transaction inserts the message and the `send_key`, and it raises `last_seq`. The write commits after two of the three zones have it.
5. The service returns `SENT`. The phone then marks the outbox row as stored.
6. The service sends the message once to each region. The session map there finds the connected devices of the members, and their gateways deliver it. This is the fast path, and it may fail without harm.
7. Fan-out workers read the change stream and raise `latest_seq` in each member's `user_chat` row. They ask the push service to alert a member who has no open socket. This is the durable path.

A repeated `SEND` finds its `send_key` and returns the first number. A repeated key with a different body is an error, so a client bug cannot hide a message.

**Latency estimate:** I assume 30 ms from a device to its nearest gateway, 70 ms one way between regions, 15 ms to commit and 10 ms to look up and publish. Inside one region the total is 30 + 15 + 10 + 30 = 85 ms. If both people are far from the chat's home region, it is 30 + 70 + 15 + 10 + 70 + 30 = 225 ms. Both are below the 1 second target, and a load test must confirm them.

**4. Offline support**

Offline support has two halves.

- **Receiving later:** On reconnect, the device sends its cursors to `/sync`. The service returns every chat where `latest_seq` is above the cursor, and the device pulls the missing range in pages of 100. The gap in numbers tells the device exactly what it lacks.
- **Writing now:** The outbox keeps messages in order and retries with growing, random waits. The `send_key` lives 30 days. The app asks the user before it sends anything that has waited longer than 7 days, so a retry never falls outside the protected window.
- **The case that looks online:** A phone in a tunnel keeps its session until the heartbeat expires. The live publish then goes nowhere. This is why `user_chat` changes for every member, whether or not the member looks connected.
- **A lost last message:** A gap is invisible when the newest message is the missing one. An open app therefore compares its chat heads with the server every 60 seconds.
- **Push text:** The alert carries the chat ID and no message text, because it passes through another system. The app fetches the text itself.

**5. Several regions**

I use two kinds of data and two kinds of replication.

| Data | Size and rate | Replication | Reason |
|---|---|---|---|
| Accounts, credentials, devices | 400 GB and, apart from push-token changes, under 1,000 writes per second at peak | A write needs 2 of 3 regions | A login must be unique in the world, and a revoked phone must be revoked everywhere |
| Messages and chats | 1 TB a day and 93,000 writes per second | 2 of 3 zones at home, then an asynchronous copy to a second region | Waiting for another region would add about 140 ms to every send |

- **Home of a chat:** The creator's region becomes the home. One writer per chat gives one order without agreement between regions. A job can move a chat when most of its traffic comes from another region, and the move uses the same epoch step as a failover.
- **Home of a user:** The user's `user_chat` rows live in the region where the account was created, or in a later region if the user moves. They are copied to a second region in the same way as messages. After a region is lost, a job can also rebuild them from the chats and their members.
- **Connections:** A device connects to the nearest region. The gateway there forwards each request to the right home.
- **Sign-up cost:** A majority write crosses regions once, so it takes about 150 to 200 ms. A person who creates an account will not notice that.
- **Data location:** Some laws require data to stay in a region. The home region field supports this, but then the standby copy must also sit in an allowed place.

**6. Losing a region without two versions of the truth**

A failover has two risks. Two regions may both accept writes, and the newest messages may be missing.

- **One writer at a time:** Chats are grouped into 4,096 shards. Each database node holds one 10-second lease in the global store for all of its shards, and it renews the lease every 3 seconds. With 100 nodes, this is only about 33 small writes per second. A node that cannot renew stops accepting writes 1 second before its lease ends. The standby waits until the lease has ended and then takes the shards with a higher epoch.
- **The old region returns:** Every write carries the epoch, and the store refuses an old one. The old region then copies the new data and becomes the standby.
- **The missing tail:** The copy to the second region is asynchronous. I aim for a lag below 2 seconds at p99, so a sudden loss can drop that much. I do not hide this from the interviewer.
- **Repair by clients:** Each phone keeps its sent messages for 24 hours after `SENT`, with their numbers. The new epoch record says "epoch 5 starts after number 115". A phone that holds a sent message above 115 from epoch 4 submits it again with the same `client_msg_id`. A receiver that already showed it matches on that ID and only changes the number.
- **What can still be lost:** A message disappears only if the region is lost, the message was in the lag window, and every sender device that holds it is gone too. If that is not acceptable, the chat store must wait for a second region on each send, and every message takes about 140 ms longer.
- **Who decides:** A zone failover is automatic. For a region, two independent health signals must agree, and an operator confirms it during the first months. A false failover costs more than a minute of waiting.

**7. Growth**

| Part | First limit | What I do |
|---|---|---|
| Gateways | Sockets and memory | Add machines. They share nothing. |
| Chat store | Write rate per shard | Move logical shards to more machines |
| One hot chat | One writer and one partition | With 250 members, even 20 messages per second is only 4,980 member deliveries per second, so one owner is enough |
| `user_chat` updates | 333,000 per second at peak | Merge several updates to the same row within one second |
| Global store | One leader per range | The write rate is small. Reads use the local copy, and a miss asks the leader. |
| Hash workers | CPU | Add cores, and move users to passkeys |
| Reconnect storm | 10 million sockets move at once | Spread reconnects over 120 s. Each surviving region then accepts about 42,000 per second, or 700 per gateway. |

Traffic that is 10 times larger needs about 930,000 messages per second at peak. The message shards and gateways grow in a straight line. I would then look first at the fan-out updates and at the cost of keeping a year of history in six copies, and I would move old buckets to cheaper storage.

**8. End-to-end encryption**

The server already treats the body as opaque bytes, so the change is in the clients and in one new key directory.

- Each device publishes a public identity key and a set of one-time keys. A sender sets up a separate secret with each device of the other person.
- In a group, each sender shares a sender key over those secrets and then encrypts each message once. When someone leaves, the remaining members need new sender keys.
- The server can still see who talks to whom, when, and how large each message is.
- The product loses server-side search, content checks and easy history on a new phone. Abuse handling must rely on user reports and traffic patterns.
- The hard problem is trust in the key directory. A dishonest server could hand out its own key. Users need a way to compare keys, or a public log of key changes that clients can check.

**Trade-offs:**

| Choice | Gain | Cost | When I would change it |
|---|---|---|---|
| One home region per chat | One order, simple writes | Far users wait about 140 ms more | Chats with equal traffic on two continents might accept a merge rule |
| Asynchronous copies for messages | Fast sends | A lost region can drop about 2 seconds | A product for legal or medical records |
| Majority writes for accounts | No duplicate login, strong revocation | Sign-up needs two healthy regions | I would keep this |
| Memory-hard hashing | Stolen hashes are slow to attack | About 140 cores and its own pool | Passkeys reduce it over time |
| Sequence number per chat | Shows gaps and gives unread counts | One writer per chat | Very large channels |
| Device key sessions | No session secret in the database | More work in web clients | A short first version could use stored refresh tokens as hashes |
| Best-effort live publish | Low latency and a simple bus | Needs sync to repair losses | I would keep this |

**Failure modes and monitoring:**

| Failure | What the user sees | What the system does |
|---|---|---|
| A gateway dies | A pause of seconds | The device reconnects with a random delay and syncs |
| A zone dies | Almost nothing | Writes continue with the other two zones |
| A region dies | Sends wait for a minute or more, then work | Shards move with a new epoch, and devices connect elsewhere |
| Two regions cannot reach each other | Some chats are slow or paused | Only the lease holder writes, so no chat has two orders |
| Two regions are lost, so the global store has no majority | No new accounts, and sending stops as well, because nodes cannot renew their leases | Users can still read what the remaining region holds. This is beyond the stated goal, and people must step in. |
| The session map is lost | Messages arrive later | Gateways register again, and devices use sync until then |
| Push service is down | No alerts on a closed app | Messages are safe and appear when the app opens |
| Code delivery fails | New users cannot finish sign-up | I switch to a second provider and offer email |
| The key service is down | New password sign-ins fail | Existing sessions continue, because a challenge needs only public keys |
| A bad release | Errors in a small group | I release to one shard group in one region first, and roll back |

**Signals to watch:**

- **Delivery:** I track the time from commit to device `ACK` for connected users, at p50, p95 and p99. I split it by same-region and cross-region chats.
- **Safety of data:** I track the replication lag per shard, and I page someone when it passes 5 seconds.
- **Correctness:** I count gaps that clients repair, repeated sends and refused old epochs.
- **Security:** I track failed sign-ins by account and network, code requests by phone prefix, and the time from revocation to a closed socket.
- **Practice:** I run a region failover every quarter. A plan that nobody has tried is only a guess.

**Follow-ups:**

1. **What do you store for a password, and what does a stolen database give away?** I store the algorithm, its settings, a random salt and the hash, all encrypted with a key that is outside the database. The copy alone allows no guessing. With the key as well, each guess costs about 0.1 core-seconds.
2. **How do you hide who has an account, and how do you stop guessing?** Registration and sign-in give the same answer and do the same work in both cases. Limits per account, network and device slow guessing, and a passkey removes it.
3. **Two people register the same name at the same second:** Both writes go to the same row of the global store. The insert succeeds only if the row is absent, so one wins and the other is asked for another name.
4. **A region disappears:** Identity writes survive, because two regions had them. Messages from the last seconds may be missing until the senders' phones submit them again. Leases and epochs stop the old region from writing when it returns.
5. **What breaks first at 10 times the traffic?** The chat-list updates and the sockets reach their limits before the message text does. Deep dive 7 gives the order.
6. **A phone is stolen:** The user removes the device. The revocation is a majority write, and a message to the gateways closes the socket within seconds. If that message is lost, the next challenge fails within 15 minutes. Text that is already on the phone needs the phone's own lock or a remote wipe.
7. **How do you keep order across regions?** The chat's home region numbers every message. The gateway that a person uses does not matter.
8. **How do you add end-to-end encryption?** Deep dive 8 covers the keys, the group case and the loss of search and content checks.
9. **Push notifications fail:** An open app still works over its socket. A closed app shows no alert until push recovers, and the messages are there when the user opens it.
10. **A new phone:** It syncs the chat list first, then recent messages, then older ones on demand. With end-to-end encryption, the old phone must send the history over an encrypted link, or the user must restore an encrypted backup with a recovery key.

**What a strong answer shows at each level:**

The report names no level, so these bars are this bank's own judgment.

- **ICT3:** The candidate hashes passwords with a salt and a slow function, uses WebSockets, stores a message before confirming it, and syncs a returning device.
- **ICT4:** The candidate gives a number to each message, explains retries and gaps, sizes the fleet with arithmetic, and picks a home region for each chat. The sign-up flow hides existing accounts and limits guessing.
- **ICT5:** The candidate splits data by its consistency need, says what a region failure can lose, and prevents two writers with leases and epochs. The candidate finds that hashing needs its own capacity, that revocation has a worst case, and that end-to-end encryption moves the trust problem to the key directory.

**Mistakes to avoid:**

- Do not say that passwords are encrypted and stop there. Say that they are hashed, and explain the salt, the cost and the extra key.
- Do not store a 6-digit code as a plain hash.
- Do not claim that no message is ever lost while the copies between regions are asynchronous.
- Do not let two regions write to one chat and hope to merge by timestamp.
- Do not put message text in a push alert.
