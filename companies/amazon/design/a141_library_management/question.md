# a141: Multi-branch library management system

- **Kind:** system-design, with a strong object-oriented design and data modeling focus
- **Topic:** ML system design
- **Roles:** Software Engineer, full time
- **Level:** The report does not state a level.
- **Round:** round 3 of a five-round virtual loop, the system design round
- **Reported month:** Aug 2026
- **Mentions:** 1
- **Difficulty:** untagged
- **Tags:** data modeling, transactions, concurrency control, object-oriented design, message queue, system design
- **Source:** a reported Amazon interview (Aug 2026)

**Round context:** The round opened with two Leadership Principles, Deliver Results and Bias for Action. The candidate was asked for a project delivered under a tight deadline and for a decision made with incomplete information. The design then filled the rest of the round, so there was no coding problem.

## Problem

Design the software that runs a library network with several branches. The network can own many physical copies of one title, and those copies are spread across branches.

The system must do the following:

1. Members can search for a book by its title or by its ISBN.
2. Members can see which branches have a copy that is free right now.
3. Members can reserve a book, check it out at pickup, and return it.
4. One physical copy can never have two loans whose time periods overlap.
5. Checkouts and returns that arrive at the same moment must leave the data correct.
6. After a return, the system notifies the member who is waiting for that book. If the message cannot be delivered, the return still stands.

Your answer should cover five areas:

- the core entities and their fields
- the APIs
- the indexes and how each main query uses them
- the transaction boundaries and the concurrency control
- the handling of failed notifications

The interviewer cared more about the object and data model than about large-scale distribution. The return transaction received the most detailed questions.

## Examples

The source shows no worked examples.

## Constraints

- A copy is lent only when its current state allows it.
- Loan periods for the same physical copy do not overlap.
- A notification failure never reverses a committed return.
- The source gives no traffic numbers, latency targets or data sizes.

## Variants

- **Object-oriented version:** The trend guide lists the same question as an object-oriented design exercise about lending across several libraries. It gives only a title and keywords, so no separate requirements are known.

No other variant was reported.

## Follow-ups

1. What happens when the notification fails?
2. How do you guarantee that two borrow periods for one copy never overlap?
3. How does the search interface support both a search by name and a check of which libraries have stock?
4. How do you make these queries fast? The interviewer discussed indexes here.

## Assumptions

- **Scale:** The source gives none. I assume 500 branches, 2 million titles, 10 million copies, 5 million members and 100 million loans per year.
- **Reservation target:** A member reserves a title at one pickup branch, not a specific physical copy. The source allows either choice.
- **Reservation order:** Each title and branch pair has a first-come, first-served queue.
- **Hold window:** A copy that is set aside waits 72 hours for pickup. After that, it goes to the next person.
- **Return location:** In the first version, a copy goes back to the branch that lent it. The answer treats returns to other branches as an extension.
- **Loan end:** A loan ends when the copy is returned. An overdue copy is still on loan, even after its due date.
- **Loan rules:** The default loan is 21 days. Borrowing limits, renewals and fines are out of scope unless the interviewer adds them.
- **Checkout:** Staff or a self-service kiosk scans the barcode of a physical copy, so the request names one copy.
- **Freshness:** Availability shown in search may be a few seconds old. Checkout always checks the primary database.
- **ISBN:** The service converts ISBN-10 to ISBN-13. An item without an ISBN gets an internal identifier in the same field.
- **Notification:** Delivery is at least once by email, SMS or push. A rare duplicate message is acceptable.
