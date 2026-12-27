# a142: Restaurant run by a robot fleet

**Kind:** system-design | **Topic:** ML system design | **Roles:** Software Engineer | **Level:** not stated | **Round:** phone screen (first round) | **Reported month:** Sep 2026 | **Mentions:** 1

**Source:** a reported Amazon interview (Sep 2026).

## Problem

You are designing the software for a restaurant where robots do most of the work. The fleet is large. The interviewer gives little more than this and asks how you would coordinate the robots, so you must narrow the scope with questions.

The fuller written version of the question describes this scope:

- Robots can take orders, help coordinate cooking, collect finished dishes from the kitchen, bring them to tables, clear used dishes, clean, and recharge themselves.
- The software must keep robots, the kitchen, the tables and the guests working together from arrival to cleanup.

Your answer should cover these areas:

1. Name the main services, the data they store, and the states that a robot moves through.
2. Explain how orders become tasks and how each task reaches a suitable robot. Robots must not collide, two robots must not do the same task, and the fleet must not reach a deadlock.
3. Explain what happens when a robot loses its connection, runs low on battery, or takes too long, and when the kitchen runs late.
4. Explain how the system copes with the busiest hours, when both orders and active robots peak.
5. Explain how task state stays consistent, how operators see what is happening, and how the system recovers from failures.

## Examples

The source gives no worked example. The trace below was written for this bank to make the scope concrete.

| Time | Event |
|---|---|
| 18:00:00 | Table 12 orders two mains. |
| 18:14:00 | The kitchen reports that both mains are ready at the pickup shelf. |
| 18:14:30 | Robot R7 is chosen to deliver them. |
| 18:15:10 | R7 stops sending messages on its way. |

The design must say who delivers the food to table 12, what happens to R7, and what other robots do near R7.

## Constraints

- The source gives no numbers for tables, robots, orders or latency. You may state reasonable business and scale assumptions.
- Robots share the floor with people, so safety comes before speed.
- Networks, robots and services can fail at any moment.

## Variants

- **As asked in the interview:** The candidate heard a short, vague prompt about a restaurant with many robots and how to coordinate their work. It needed many clarifying questions.
- **As written up later:** The detailed list in the Problem section is the expanded version. The trend guide lists only a title and the keywords "robot restaurant" and "coordination".

## Follow-ups

The source reports no follow-up on this design. The same round had an easy first technical question, this design second, and a design for watching millions of files third. Two Leadership Principles questions came at the end. One was about missing a project deadline for lack of time, and the other was about digging to a root cause.

These practice follow-ups were written for this bank:

1. The robot delivered the food, but its confirmation was lost. What happens next?
2. A robot dies in the middle of the only aisle. What happens to the space it holds?
3. The restaurant loses its internet connection during dinner. What still works?
4. How do you grow from one restaurant to 1,000?
5. Would you compute the best assignment for the whole fleet or use a quick rule?
6. How would you test this before real robots move near guests?

## Assumptions

- **Month:** The report was posted in Sep 2026, while its header tag says Oct to Dec 2026. The entry uses Sep 2026, which the trend guide also uses.
- **Site size:** One large restaurant has 100 tables, 400 seats and 80 mobile robots.
- **Robot types:** Mobile robots share one base and differ by capability, such as tray, dish bin or mop. Fixed cooking machines belong to the kitchen system.
- **Navigation:** Each robot can already localize itself, follow a path and stop for obstacles. The design covers coordination above that layer.
- **Load:** A robot runs one task at a time. A delivery task may carry all the dishes of one course for one table.
- **People:** Guests and a few staff walk on the floor. Staff handle cases that software cannot resolve.
- **Location of control:** Coordination runs on servers inside the restaurant. The cloud holds menus, payments, reports and fleet software.
- **Payment:** An existing payment service is used and is out of scope.
- **Food rule:** Food that sat too long or whose custody is unknown is made again. The limit is 5 minutes, and it can be configured.
- **Delivery target:** 95% of dishes reach the table within 3 minutes of being ready.
