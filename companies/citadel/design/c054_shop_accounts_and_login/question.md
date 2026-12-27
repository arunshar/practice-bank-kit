# c054: Online shop with a focus on user login

**Kind:** system-design (topic ML system design). **Roles:** SWE intern. **Level:** intern with a Bachelor's tag. **Round:** commodities engineering, interview round 2, a design talk with no coding. **Reported month:** Aug 2026 (the interview was in Apr to Jun 2025). **Mentions:** 1. **Difficulty:** not stated. **Source:** a reported Citadel interview (Aug 2026).

## Problem

Design an online shop on paper. Spend most of the time on how people sign up, log in and stay logged in. The interviewer wants a database schema, a set of APIs and reasons for each choice. You do not write a program.

The shop has users, products, carts, orders and a payment status on each order. Some resources are protected, so the server must know who is asking before it answers.

Your design should cover six parts.

1. **Identity data model:** Give the tables for accounts, password credentials, sessions or refresh tokens, and roles or permissions. Include the fields that security work and audits need.
2. **API contracts:** Give the request, the response, the login mechanism and the errors for each of these actions:
   - register an account
   - log in
   - log out
   - refresh the login state
   - read the current user's profile
   - manage a cart
   - create an order and view one's own orders
3. **Login safety:** Explain how passwords are stored. Explain how the login endpoint resists password guessing, how it hides which accounts exist, and how it prevents session fixation. Session fixation is an attack where the victim logs in on a session ID that the attacker already knows.
4. **Session choice:** Compare cookie sessions with JWT access tokens plus refresh tokens. A JWT is a signed token that a service can check without a database lookup. Choose one design and defend it.
5. **Access control:** Show how a user reaches only their own cart and orders, while an administrator manages products.
6. **Operations:** Discuss token revocation, logout, login on several devices, the response to a stolen credential, and how the login service scales.

You may state reasonable assumptions.

## Examples

The report gives no example requests or data.

## Constraints

- The answer is a design, so no code is required.
- The entities are at least users, products, carts, orders and payment status.
- The report gives no traffic, latency or storage numbers. Ask for them, or state your own.
- The report describes this round as similar in format to round 1, where the candidate typed the whole design into CoderPad. Practice in a plain text editor.
- The same round also included some behavioral questions. Leave time for them.

## Variants

The report shows no variants. Two other questions in this bank are close to it:

- c053 is the round 1 design from the same interview loop. It covers course registration, with a focus on schema and APIs.
- c055 is a different shop question about stock and ordering.

## Follow-ups

The report lists no follow-ups beyond the six parts above. The questions below were written for this bank as practice probes. They are not reported questions.

1. A user logs in at the same moment that they reset their password on another device. Can the old password still produce a live session?
2. Two browser tabs refresh the login state at the same time. What happens to each tab?
3. The session cache goes down during a sale. Do users stay logged in, and can a revoked session come back?
4. How would the design change for a native mobile app and for many independent services?
5. How do you add guest carts without opening a session fixation hole?
6. How do you move ten million accounts to a stronger password hash without asking anyone to reset?
7. A support agent needs to see one customer's order. How do you allow it safely?
8. How do you add a second login factor?

## Assumptions

The detailed requirements above come from the question page. The candidate's own report confirms only a shop design with a focus on login, schema and APIs. Each open point below has a stated choice.

- **Scale:** The shop has 10 million registered users and 1 million daily active users. These numbers were chosen for practice.
- **Clients:** The main client is a web browser on the shop's own domain. A mobile app is a follow-up.
- **Shape of the system:** The shop starts as one deployable application with a separate login module and one relational database.
- **Login method:** Users log in with an email and a password. Social login is out of scope.
- **Roles:** There are two roles, customer and administrator. An administrator manages products and does not get customer orders or payment details by default.
- **Carts:** Each user has one active cart, and a cart needs a login. Guest carts are a follow-up.
- **Payment:** An outside payment provider collects the card. The shop stores only a payment status and a provider reference.
- **Stock:** Stock reservation belongs to c055, so this design only marks where it fits.
- **Revocation target:** A revoked session normally stops at once. The worst case is 60 seconds on ordinary reads and zero on sensitive actions.
- **Region:** The shop runs in one region with several availability zones.
