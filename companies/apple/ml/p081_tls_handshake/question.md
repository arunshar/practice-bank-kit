# p081: How TLS 1.3 sets up a secure connection

**Kind:** ml-fundamentals (this one is computer science fundamentals) | **Topic:** ML system design | **Roles:** Software Engineer, distributed systems and compute infrastructure | **Level:** not reported | **Round:** fourth of six rounds, which was the first virtual onsite round | **Reported month:** Oct 2026 | **Mentions:** 1

**Source:** a reported Apple interview (Oct 2026).

## Problem

Two machines want to talk over a network that an attacker can read and change. Explain how TLS gives them a secure channel, and say exactly what that channel promises.

Cover these six points:

1. Walk through the handshake messages in order, from ClientHello to the first application data.
2. Explain how the client knows it is talking to the right server. Separate the job of checking the certificate from the job of proving that the peer holds the matching private key.
3. Explain where the session keys come from. Then explain how those keys keep application data secret and protect it from changes.
4. Define forward secrecy, and explain how it relates to the private key behind the server certificate.
5. A common summary says that the client picks a session key and encrypts it with the server's public key. Explain what is wrong or missing in that summary.
6. Explain the security limits of 0-RTT data in TLS 1.3.

## Examples

The source shows no examples. The expected output is a spoken explanation, and a message diagram on the whiteboard helps.

## Constraints

- **Scope:** Use a full TLS 1.3 handshake in which the server authenticates with a certificate.
- **Format:** This is a verbal question with no code.
- **Round context:** The same round first asked for a lock built without library locks, and then tested fundamentals. Time for this topic was therefore probably short.
- **Numeric limits:** The source gives none.

## Variants

The source shows no variants. The interview report says only that details of the TLS protocol came up, and that the candidate had forgotten some of them. The six points above are the source's reconstruction of the question.

## Follow-ups

The source shows no follow-ups. The bank adds these for practice, and nobody reported them:

1. How many round trips pass before the client gets its first response byte, for TLS 1.2, TLS 1.3 and 0-RTT?
2. What changes when the server must also authenticate the client (mutual TLS)?
3. What happens when the client's key share uses a group that the server does not support?
4. An attacker steals the server's signing key today. Which past, present and future sessions are at risk?
5. How does a fleet of servers behind a load balancer defend against replayed 0-RTT data?
6. Which parts of a TLS 1.3 connection can a passive observer still see?
7. How does TLS 1.3 stop an attacker from forcing an older version?

## Assumptions

1. **Version:** The report does not name a version. This entry uses TLS 1.3 and mentions TLS 1.2 only for contrast.
2. **Handshake type:** The main answer uses a full handshake with a server certificate and ephemeral Diffie-Hellman. Resumption appears only where 0-RTT needs it.
3. **Client identity:** The client has no certificate by default. Mutual TLS is treated as a follow-up.
4. **Transport:** TLS runs over TCP. Round-trip counts include the TCP handshake and exclude DNS.
5. **Attacker:** The attacker controls the network fully. The attacker cannot break the cryptographic primitives and has not taken over either endpoint at the time of the session.
6. **Trust:** The client's root store is honest, and certificate authorities check domain control correctly.
7. **Depth:** The answer names the messages, the key schedule and the nonce rule. It does not derive elliptic curve arithmetic.
8. **Date:** The report was posted in Oct 2026, and its header places the interviews between Jul and Sep 2026. The bank uses the posting month.
