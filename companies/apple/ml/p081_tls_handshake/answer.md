# p081 answer bank: How TLS 1.3 sets up a secure connection

This answer was written from knowledge of the TLS 1.3 standard and checked against the points in the source. The source's own answer is unverified.

## The 90-second answer

TLS gives three promises about data in transit: it stays secret, it cannot be changed without detection, and the server is who its certificate says it is. In TLS 1.3 the client sends a ClientHello with its supported versions, its cipher suites and an ephemeral Diffie-Hellman key share. The server answers with a ServerHello that holds its choices and its own key share. Both sides can now compute the same secret, so everything after ServerHello is encrypted.

The server then sends EncryptedExtensions, Certificate, CertificateVerify and Finished. The certificate binds a hostname to a public key. CertificateVerify is a signature over this handshake, so it proves that the peer holds the private key now. Finished is a MAC over the transcript, so it proves that both sides saw the same messages and share the same keys. The client checks all of this and sends its own Finished with its first request.

Application data uses an AEAD cipher with a separate key for each direction. The certificate key only signs and never encrypts a session key. If it leaks next year, recorded traffic stays safe because the ephemeral keys are gone. 0-RTT saves a round trip, but an attacker can replay that data and it lacks full forward secrecy, so I would allow it only for replay-safe requests.

## The picture to draw

Braces mark messages under handshake keys, and brackets mark messages under application keys.

```text
Client                                                   Server
ClientHello
  versions, cipher suites, random,
  key_share, SNI                      -------->
                                                    ServerHello
                                              choices, key_share
                                           {EncryptedExtensions}
                                                   {Certificate}
                                             {CertificateVerify}
                                                      {Finished}
                                      <--------  [early server data, optional]
{Finished}
[Application data]                    -------->
                                      <--------  [Application data]
```

## Concept 1: What TLS guarantees

**One-breath answer:** TLS gives confidentiality, integrity and server authentication between two endpoints. It does not hide who is talking to whom, and it does not prove that the server is honest or free of bugs.

**Math:** Let $\mathcal{A}$ be a network attacker who sees ciphertext $C$ and may inject $C'$. The two channel goals are

$$
\Pr[\mathcal{A} \text{ tells apart } C(m_0), C(m_1)] \approx \tfrac{1}{2}, \qquad \Pr[\text{receiver accepts a forged } C'] \approx 0
$$

for messages $m_0$ and $m_1$ of equal length. The equal-length condition matters because TLS does not hide length by default.

**Intuition:** TLS is an opaque, tamper-evident pipe to a named party. A phishing site can have a perfectly valid pipe under its own name.

**Next follow-up:** What can a passive observer still see?

**Answer:** The observer sees IP addresses, ports, timing and record sizes. The observer also sees the ClientHello, which normally includes the hostname in the SNI extension. Encrypted Client Hello hides that name when both sides support it. The server certificate is encrypted in TLS 1.3, although it was visible in TLS 1.2.

## Concept 2: The handshake, message by message

**One-breath answer:** One round trip agrees on parameters and keys, authenticates the server and confirms the transcript. The client can then send its first request together with its Finished message.

| Message | Protection | Purpose |
|---|---|---|
| ClientHello | none | It offers versions, suites, groups, signature algorithms and key shares. |
| ServerHello | none | It picks the version and suite, and returns the server key share. |
| EncryptedExtensions | handshake keys | It carries other settings, such as the ALPN protocol choice. |
| Certificate | handshake keys | It carries the server's certificate chain. |
| CertificateVerify | handshake keys | It signs the transcript to prove key possession. |
| Finished (server) | handshake keys | It is a MAC over the transcript so far. |
| Finished (client) | handshake keys | It confirms the client's view of the transcript. |

**Math:** Let $R$ be one round-trip time over TCP, and ignore server compute time. The time until the first response byte is

$$
T_{1.2} = (1 + 2 + 1)R = 4R, \qquad T_{1.3} = (1 + 1 + 1)R = 3R, \qquad T_{\text{0-RTT}} = (1 + 0 + 1)R = 2R
$$

The three terms are the TCP handshake, the TLS handshake and the request itself.

**Intuition:** TLS 1.2 first asked which method to use and then exchanged keys. The TLS 1.3 client guesses a popular method and sends its key share at once.

**Next follow-up:** How does TLS 1.3 stop an attacker from forcing an older version?

**Answer:** The whole ClientHello is covered by the CertificateVerify signature and the Finished MAC, so edits to the offer are detected. A TLS 1.3 server that negotiates TLS 1.2 or lower also puts a fixed marker in the last eight bytes of its random value. A TLS 1.3 client that sees the marker aborts. Operators should still disable TLS 1.0 and 1.1.

## Concept 3: HelloRetryRequest

**One-breath answer:** The client may send a key share for a group that the server does not accept. The server then names a group the client also supports, and the client sends a second ClientHello with a share for it.

**Math:** If the first guess fails with probability $p$, the expected TLS handshake cost is

$$
\mathbb{E}[\text{TLS round trips}] = 1 + p
$$

**Intuition:** The client brought the wrong plug, so the server says which plug fits and the client returns once.

**Next follow-up:** Why not send a share for every group?

**Answer:** Each share costs bytes and CPU time. Post-quantum shares are large, at 1,184 bytes for an ML-KEM-768 public key against 32 bytes for X25519. Clients therefore send one or two likely shares. If no common group exists at all, the handshake fails with an alert.

## Concept 4: Ephemeral Diffie-Hellman key agreement

**One-breath answer:** Each side makes a fresh key pair for this connection and sends only the public half. Both sides compute the same shared secret, and an observer who sees both public halves cannot.

**Math:** With generator $G$, client secret $x$ and server secret $y$:

$$
X = xG, \qquad Y = yG, \qquad Z = xY = yX = xyG
$$

Computing $Z$ from $X$ and $Y$ alone is the computational Diffie-Hellman problem, which is believed to be hard for classical computers on good curves.

**Intuition:** Each side adds a private ingredient to a public base. The mix can be combined further but not separated.

**Next follow-up:** Is Diffie-Hellman enough by itself?

**Answer:** No. It gives a secret shared with somebody, but it does not say with whom. An attacker in the middle can run one exchange with each side and relay the data. The signature in CertificateVerify covers both key shares, and this closes the gap.

## Concept 5: Certificate validation

**One-breath answer:** The client checks that a trusted authority vouches for the binding between this hostname and this public key. This check says nothing yet about who is on the other end of the connection.

The client checks these items:

- **Chain:** Each certificate is signed by the next, and the chain ends at a root in the local trust store. Each issuer must be allowed to act as an authority.
- **Hostname:** The requested name matches an entry in the Subject Alternative Name field.
- **Time:** The current time is inside the validity window of each certificate.
- **Usage:** The key usage fields allow signatures and server authentication.
- **Revocation:** The client applies its policy, such as a stapled OCSP response or a pushed revocation list. Many clients continue when revocation data is missing.

**Math:** For a chain $c_0$ (leaf) to $c_n$ (trusted root), with public key $pk_i$ in certificate $c_i$:

$$
\text{valid} = \Big(\bigwedge_{i=0}^{n-1} \text{Verify}(pk_{i+1}, c_i.\text{body}, c_i.\text{sig}) = 1\Big) \wedge \text{host} \in \text{SAN}(c_0) \wedge \text{time, usage and revocation pass}
$$

**Intuition:** A certificate is like a public notice that says "this key belongs to this name". Anyone can copy the notice.

**Next follow-up:** What breaks if code skips the hostname check?

**Answer:** An attacker can get a valid certificate for a domain they own and present it for yours. The chain check passes, and the attacker also holds the matching private key, so CertificateVerify passes too. Only the hostname check catches this attack.

## Concept 6: CertificateVerify and proof of possession

**One-breath answer:** The server signs a hash of this handshake with the private key that matches its certificate. Only the key holder can do that, and fresh values from both sides stop reuse of an old signature.

**Math:** Let $H$ be the hash of the negotiated suite, and let $\text{ctx}$ be the fixed padding and label for server signatures.

$$
\sigma = \text{Sign}\big(sk_S,\; \text{ctx} \,\|\, H(\text{ClientHello} \ldots \text{Certificate})\big), \qquad \text{Verify}(pk_S, \cdot, \sigma) = 1
$$

The value $pk_S$ comes from the leaf certificate that passed Concept 5.

**Intuition:** Certificate validation checks the name on the badge. CertificateVerify checks that the person can sign with the badge owner's key, on a page dated today.

| Check | Question it answers | Attack it stops |
|---|---|---|
| Certificate validation | Does this key belong to this name? | An attacker presents their own key under your name. |
| CertificateVerify | Does this peer hold the key now? | An attacker copies your public certificate. |

**Next follow-up:** Why can an attacker not replay an old CertificateVerify?

**Answer:** The signature covers the client's new random value and new key share. An old signature covers a different transcript hash, so verification fails. The signature also covers the server's key share, so the attacker cannot swap in another share.

## Concept 7: The Finished message

**One-breath answer:** Finished is an HMAC over the transcript with a key derived from the handshake secret. It confirms that both sides computed the same keys and saw the same messages.

**Math:** Let $s$ be the sender's handshake traffic secret and $L$ the hash length.

$$
k_f = \text{HKDF-Expand-Label}(s, \texttt{"finished"}, \texttt{""}, L), \qquad \text{verify\_data} = \text{HMAC}\big(k_f, H(\text{transcript so far})\big)
$$

**Intuition:** Both sides read back a fingerprint of the whole conversation before they trust it.

**Next follow-up:** The signature already covers the transcript, so why is Finished needed?

**Answer:** The signature ties an identity to the transcript, and Finished shows knowledge of the derived keys. The server's Finished also covers the CertificateVerify message, which the signature cannot cover itself. A resumed handshake with a pre-shared key has no certificate, so the pre-shared key and Finished provide the authentication there. The client normally has no certificate either, so Finished is its only handshake proof.

## Concept 8: Session key derivation

**One-breath answer:** HKDF turns the Diffie-Hellman secret into a chain of secrets, and each traffic secret is bound to the transcript hash. Handshake keys and application keys are separate, and so are the two directions.

**Math:** HKDF has an extract step that concentrates randomness and an expand step that makes labeled outputs. With no pre-shared key, $\text{PSK}$ is a string of zeros.

$$
ES = \text{Extract}(0, \text{PSK})
$$

$$
HS = \text{Extract}\big(\text{Derive}(ES, \texttt{"derived"}), Z\big), \qquad MS = \text{Extract}\big(\text{Derive}(HS, \texttt{"derived"}), 0\big)
$$

The traffic secrets then use labels and transcripts. The letters $c$ and $s$ stand for client and server.

$$
hs_{c}, hs_{s} = \text{Derive}(HS, \text{label}_{c,s}, \text{ClientHello} \ldots \text{ServerHello})
$$

$$
ap_{c}, ap_{s} = \text{Derive}(MS, \text{label}_{c,s}, \text{ClientHello} \ldots \text{server Finished})
$$

Each traffic secret expands into one AEAD key and one initialization vector:

$$
k = \text{HKDF-Expand-Label}(\text{secret}, \texttt{"key"}, \texttt{""}, |k|), \qquad iv = \text{HKDF-Expand-Label}(\text{secret}, \texttt{"iv"}, \texttt{""}, |iv|)
$$

**Intuition:** One root secret grows into a tree, and every branch has its own label. A leaked branch does not reveal its siblings.

**Next follow-up:** Why not use $Z$ directly as the AES key?

**Answer:** The value $Z$ is a curve coordinate and is not a uniform bit string. Direct use would also give one key for every purpose. HKDF gives uniform keys, separates their purposes and binds them to the transcript.

## Concept 9: Record protection with AEAD

**One-breath answer:** Each record is encrypted with an AEAD cipher such as AES-GCM or ChaCha20-Poly1305. One operation gives secrecy and an authentication tag, and the nonce comes from a record counter.

**Math:** For record number $n$, with $n$ left-padded to the length of $iv$:

$$
\text{nonce}_n = iv \oplus n, \qquad C_n = \text{AEAD-Enc}(k, \text{nonce}_n, \text{header}, \text{plaintext} \,\|\, \text{type} \,\|\, \text{padding})
$$

The receiver keeps its own counter, so $n$ is never sent. A dropped, repeated or reordered record gives the wrong nonce, and the tag check fails. The connection then closes.

**Intuition:** Each record goes in a numbered, sealed envelope. The receiver knows which number comes next.

**Next follow-up:** What happens if a nonce repeats under the same key?

**Answer:** In AES-GCM the two records share a keystream $S$, so

$$
C_1 \oplus C_2 = (P_1 \oplus S) \oplus (P_2 \oplus S) = P_1 \oplus P_2
$$

The attacker learns the XOR of the plaintexts. The attacker can also recover the authentication subkey and forge records. Counters prevent repeats within a direction, and separate keys prevent collisions between directions. AES-GCM also has a limit of about $2^{24.5}$ full-size records per key, and KeyUpdate moves to a new key before that.

## Concept 10: Forward secrecy

**One-breath answer:** Forward secrecy means that a later leak of a long-term key does not expose past sessions. TLS 1.3 gets it because the certificate key only signs, while the session secret comes from ephemeral keys that both sides erase.

**Math:** The recorded transcript holds $X = xG$, $Y = yG$ and the encrypted records. The session secret depends on

$$
Z = xyG, \qquad \text{and } sk_S \text{ does not appear in } Z
$$

An attacker who later learns $sk_S$ still has to find $xyG$ from $xG$ and $yG$.

**Intuition:** The certificate key is a pen that signs the meeting notes. A thief who steals the pen can forge future signatures, but cannot open old locked boxes.

**Next follow-up:** The signing key leaks today. Which sessions are at risk?

**Answer:** Past full-handshake sessions stay secret if the ephemeral secrets were erased. Sessions that are already open also stay safe, because their traffic keys do not depend on the signing key. The attacker can impersonate the server in new sessions if they also control the network path. The operator should replace the key, revoke the certificate and rely on short certificate lifetimes to limit the damage.

**Limits to state:** Forward secrecy fails if the server reuses its Diffie-Hellman key for a long time or logs session secrets. It also does not protect today's recordings from a future quantum computer that solves Diffie-Hellman. Hybrid key exchange, such as X25519 combined with ML-KEM-768, addresses that second risk.

## Concept 11: Why "the client encrypts a session key" is not enough

**One-breath answer:** That sentence describes RSA key transport from TLS 1.2 and earlier, and TLS 1.3 removed it. It also leaves out identity, transcript integrity, forward secrecy and record protection.

**Math:** The old method sent a premaster secret $p$ under the server's long-term key:

$$
c = \text{Enc}(pk_S, p) \quad \Rightarrow \quad p = \text{Dec}(sk_S, c)
$$

Anyone who recorded $c$ and later gets $sk_S$ recovers $p$. The two hello random values were sent in the clear, so the attacker can then rebuild all the session keys.

The summary has these faults:

- **It is wrong for TLS 1.3:** Both sides contribute to the key, and nobody sends it. An RSA certificate is used only for signatures.
- **It skips identity:** Encrypting to a public key is pointless if the client never checked whose key it is.
- **It skips forward secrecy:** One leaked key opens every recorded session.
- **It skips the transcript:** It does not say how the two sides detect changes to the negotiation.
- **It skips the data phase:** A shared key alone does not give integrity, nonces or separate directions.

**Intuition:** Under the old method, one master key opened every box ever sent.

**Next follow-up:** Did RSA key transport have other problems?

**Answer:** Yes. It used PKCS #1 v1.5 padding, and servers that revealed padding errors through messages or timing allowed Bleichenbacher attacks. An attacker could decrypt a recorded secret with many probe queries. TLS 1.3 has no RSA decryption step for an attacker to probe. An operator should still turn off RSA key transport on older versions, because a server that shares the same key there can put that key at risk.

## Concept 12: 0-RTT early data

**One-breath answer:** A returning client can encrypt data under a pre-shared key and send it with its ClientHello. The server has contributed nothing fresh at that point, so the data can be replayed and it lacks full forward secrecy.

**Math:** Early data keys depend only on the pre-shared key and the ClientHello:

$$
k_{\text{early}} = f(\text{PSK}, H(\text{ClientHello}))
$$

There is no server random value and no $Z$ in this formula. A copied first flight is therefore valid again. Suppose $N$ server sites each keep a separate single-use list. One captured flight may then be accepted once at each site, so up to $N$ times.

**Intuition:** 0-RTT is like a signed order slip pushed under the door. If someone photocopies the slip, the shop may fill the order twice.

The limits are:

- **Replay:** An attacker can resend the flight without being able to read it. "Transfer 100 dollars" is dangerous, and a static page fetch is usually safe.
- **Forward secrecy:** A leaked pre-shared key, or a leaked key that encrypts session tickets, exposes the early data. Data sent after the handshake is still protected when the resumption also uses Diffie-Hellman.
- **Late confirmation:** The server may process the request before it receives the client's Finished message.

**Next follow-up:** How would you run 0-RTT safely behind a load balancer?

**Answer:** I would leave it off by default. If latency matters, I would allow it only for requests that are safe to repeat. The method name alone is not proof, because some GET handlers change state. I would add single-use tickets or a shared record of recent ClientHello values, and a short freshness window. The proxy should mark early requests with the `Early-Data: 1` header, so a backend can answer 425 (Too Early) and make the client retry after the handshake. Ticket keys should rotate often.

## Concept 13: Mutual TLS

**One-breath answer:** The server sends a CertificateRequest, and the client answers with its own Certificate and CertificateVerify before Finished. The server then runs the same two checks on the client.

**Math:** The client signs a longer transcript, which includes the server's Finished message:

$$
\sigma_C = \text{Sign}\big(sk_C,\; \text{ctx}_C \,\|\, H(\text{ClientHello} \ldots \text{client Certificate})\big)
$$

**Intuition:** Both sides show a badge and both sides sign the page.

**Next follow-up:** What is hard about mutual TLS inside a compute cluster?

**Answer:** The hard part is the certificate lifecycle. Each workload needs an identity, a short-lived certificate, automatic rotation and a distributed trust root. If a proxy terminates TLS, the backend sees the proxy's connection, so the client identity must be passed on over a trusted link. Authentication also does not grant permission, so an authorization policy is still needed.

## Rapid-fire questions

1. **What does TLS 1.3 remove?** It removes RSA key transport, static Diffie-Hellman, CBC and RC4 suites, compression and renegotiation.
2. **What does a TLS 1.3 cipher suite name contain?** It names an AEAD cipher and a hash, such as `TLS_AES_128_GCM_SHA256`. Key exchange and signatures are negotiated separately.
3. **Which message is the first encrypted one?** It is EncryptedExtensions, in a full handshake.
4. **Is the server certificate secret in TLS 1.3?** It is encrypted against passive observers, but anyone who connects can get it.
5. **Does the certificate's key encrypt traffic?** No. It only signs the handshake.
6. **Which message proves possession of the private key?** CertificateVerify proves it.
7. **What does Finished add?** It confirms the keys and the full transcript.
8. **Why are there two keys, one per direction?** They prevent nonce collisions and stop an attacker from reflecting a record back to its sender.
9. **Is the record number sent?** No. Both sides count, and the count goes into the nonce.
10. **What happens when a tag check fails?** The receiver sends a fatal alert and closes the connection.
11. **Does TLS protect against replay of normal application data?** Yes, within a connection. The counter exposes repeats, and new connections use new keys.
12. **Does TLS hide message size?** Not by default. TLS 1.3 allows padding, but the application must choose it.
13. **What is a session ticket?** It is a server-issued value that lets the client resume later with a pre-shared key. TLS 1.3 limits its lifetime to seven days.
14. **Does resumption keep forward secrecy?** It does when it combines the pre-shared key with fresh Diffie-Hellman. The mode with only the pre-shared key does not.
15. **What is SNI for?** It tells the server which hostname the client wants, so that one address can serve many certificates.
16. **What is ALPN for?** It picks the application protocol, such as HTTP/2, without another round trip.
17. **Why use ChaCha20-Poly1305?** It is fast in software on devices that lack AES hardware support.
18. **What does KeyUpdate do?** It derives the next traffic secret from the current one in one direction. It adds no new Diffie-Hellman secret.
19. **Can a server send data before the client's Finished arrives?** Yes, but it has not yet confirmed the client or that the client is live.
20. **What does certificate pinning add?** It limits which keys the client accepts, and a mistake in key rotation can lock clients out.
21. **What does Certificate Transparency do?** It logs issued certificates in public, so that a domain owner can detect one issued by mistake.
22. **Does TLS end at the server process?** It ends wherever it is terminated, which is often a load balancer. The next hop needs its own protection.
23. **How does QUIC use TLS 1.3?** It carries the TLS 1.3 handshake messages and replaces the TLS record layer with its own packet protection.
24. **What does a wrong client clock cause?** Valid certificates can look expired or not yet valid, so the handshake fails.

## Mistakes that cost points

- Do not say that the client encrypts the session key with the server's public key in TLS 1.3.
- Do not say that a valid certificate alone proves the peer's identity.
- Do not claim that forward secrecy protects against a server that is already compromised.
- Do not call 0-RTT unencrypted. It is encrypted, and its weaknesses are replay and limited forward secrecy.
- Do not promise that TLS makes the application trustworthy.
