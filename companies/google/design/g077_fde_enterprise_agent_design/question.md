# g077: FDE enterprise agent design (interviewer plays a small-company CEO)

**Metadata:** kind system-design | topic ML system design | roles Forward Deployed Engineer (Staff SWE), Applied AI | level Staff | round onsite design, one of two 60-minute rounds | reported Aug 2026 (interviews Jul to Sep 2026), with a second report dated Oct 2026 | mentions 2

**Source:** a reported Google interview (Aug 2026). A second report raised the count to 2, but it gave no scenario detail. The 2026 Q4 trends summary lists FDE agent design as a new round type that quarter.

## Problem

The report suggests the candidate could choose between two topics, one about AI agents and one about video generation, and the candidate picked the AI topic. The interviewer then role-plays the CEO of a small company that wants to "use AI agents" in its business. The CEO is not technical and speaks in business terms.

Your job is to act as the forward deployed engineer sent to this customer. You must discover what the business actually needs, propose a plan, and then walk through how you would build and ship it. The conversation is a live negotiation, so the CEO will push on scope, cost, risk and timeline.

The trends summary says this round type focuses on four themes:

1. Scoping, which means finding one valuable workflow and drawing a clear MVP (minimum viable product) boundary.
2. Permissions, which means deciding what data the agent can read and what actions it can take, and for whom.
3. Hallucination prevention, which means keeping the agent's answers and actions grounded and verifiable.
4. The MVP boundary itself, with explicit success criteria that the CEO can check.

The one piece of feedback in the report was that the MVP lacked depth and that the criteria were unclear. The report does not say whether this meant the MVP success criteria or the round's own grading criteria. A strong answer therefore names a concrete first workflow, the exact tools the agent gets, the numbers that define success, and the date the pilot ends.

## Example data (illustrative scenario, chosen for practice)

The report does not give the business. The bank uses this scenario so the numbers can be checked.

- The company is a 200-person B2B distributor of industrial parts.
- Its support team of 12 agents handles about 300 customer tickets per day by email and web form.
- About 60 percent of tickets are order status, returns, invoice copies and product spec questions.
- Systems in use: a ticketing tool, a CRM, an ERP that holds orders and invoices, and a shared drive with about 20,000 product documents.
- The CEO's opening line is roughly: "Everyone says agents will replace half my support team. I want that. Where do we start?"

## Variants

1. **Internal knowledge assistant:** Employees ask questions over company documents and systems. There are no external users and no write actions.
2. **Customer-facing support agent:** The agent drafts or sends replies to customers. The risk of a wrong answer reaching a customer is much higher.
3. **Action-taking agent:** The agent can update tickets, issue return labels or start refunds below a limit. Permissions and approvals become the core of the design.
4. **Multi-department rollout:** The CEO wants the same agent for sales, finance and HR. This tests whether you can say no and sequence the work.
5. **Alternate topic:** The candidate could instead have chosen a video-generation design. That topic is out of scope for this entry.

## Follow-ups

1. What exactly is in the MVP, and what is out? How do you know when the MVP succeeded?
2. How do you stop the agent from making things up, such as a wrong delivery date or an invented return policy?
3. What can the agent see and do? How do you enforce per-user and per-customer permissions?
4. How would you build the agent harness, and where does MCP (Model Context Protocol) fit?
5. How do you evaluate the agent before launch and monitor it after launch?
6. What does it cost per month, and how does that compare with the labor it saves?
7. The CEO says "just let it send replies directly from day one." How do you respond?
8. What happens when a system the agent depends on is down or returns bad data?
9. How do you handle customer data privacy and prompt injection from incoming emails?
10. What is the plan after the MVP, and how long until it reaches the CEO's goal?

## Assumptions

- **Scenario:** The bank uses the industrial-parts distributor above because the report gives no business detail.
- **Customer:** The CEO is the economic buyer. A support lead and one IT admin are available to the FDE as day-to-day contacts.
- **Model access:** The company uses a hosted frontier LLM through an enterprise API with no training on customer data. Self-hosting is out of scope for a 200-person firm.
- **Systems:** The ticketing tool, CRM and ERP each expose a REST API with service accounts. The shared drive supports export or an API.
- **First workflow:** The MVP targets the four high-volume ticket types (order status, returns, invoice copies, product specs).
- **Autonomy level:** The MVP drafts replies for a human agent to approve. Auto-send comes later and only for ticket types that pass a quality bar.
- **Actions:** The MVP has read-only tools plus two low-risk writes (attach a draft reply, add an internal note). Refunds stay human-only.
- **Timeline:** The pilot runs 6 weeks: 2 weeks to build, 2 weeks in shadow mode, 2 weeks of assisted drafting with live measurement.
- **Success criteria:** At least 70 percent of drafts on in-scope tickets are accepted with light or no edits, median handle time on those tickets falls by at least 30 percent, and grounded-fact errors stay under 1 percent on audited samples.
- **Prices:** Cost math uses an assumed $3 per million input tokens and $15 per million output tokens. These are planning numbers, not quotes.
- **Compliance:** There is no HIPAA or PCI data in scope. Customer names, emails and order data count as PII and need access control and log redaction.
