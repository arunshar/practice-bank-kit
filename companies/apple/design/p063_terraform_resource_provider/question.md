# p063: Terraform provider for asynchronous cloud resources

**Metadata:** Kind: system-design. Topic: ML system design. Role: software engineer, cloud infrastructure (ASE). Level: new graduate. Round: first video round, 55 minutes, probably with the hiring manager. Reported month: Sep 2026. Mentions: 1. Difficulty: not tagged. Source: a reported Apple interview (Sep 2026).

**Round note:** The first half was a relaxed conversation. The design discussion filled a little more than the last 20 minutes and stayed at a high level. The interviewer also left time for questions from the candidate. The title of the report mentions Golang, but the report describes no coding.

## Problem

You work for a cloud provider, and you own its Terraform provider plugin. The plugin manages one kind of resource, such as a virtual machine, a database instance or a load balancer.

The cloud API is asynchronous. A create, update or delete call is accepted at once and returns an operation ID. The resource settles into its final state some time later.

Design how the plugin manages the life of this resource. Explain the design in words and diagrams, because no code is expected. Cover these areas:

1. **Schema:** Decide which main fields the resource shows to Terraform users. Examples are its ID, name, size, region and status.
2. **Create:** Explain how the plugin waits for provisioning after it sends the request.
3. **Read:** Explain how the real remote state gets into Terraform state.
4. **Update:** Separate the changes that can happen in place from the fields that force a new resource.
5. **Delete:** Explain how the plugin starts a deletion and proves that the resource is gone.
6. **Polling:** Explain how the plugin follows operations and resource states over time.
7. **Failures:** Handle timeouts, short-lived API errors, failed polls, final failure states and a user who cancels midway.
8. **Repeat runs and drift:** Prevent duplicate resources, keep repeated `terraform apply` runs idempotent, and handle resources that someone edited or deleted outside Terraform.

## Examples

The report gives no worked input and output. These are the API paths and state names that appear with the question.

| Item | Data |
|---|---|
| Operation lookup | `GET /operations/{operationID}` |
| Resource lookup | `GET /resources/{id}` |
| Create call name | `CreateResource` |
| Normal create path | `PENDING -> PROVISIONING -> ACTIVE` |
| Failed create path | `PENDING -> FAILED` or `PROVISIONING -> FAILED` |
| Ready states | `ACTIVE` or `RUNNING` |
| End of a deletion | `404 Not Found` or `DELETED` |

## Constraints

- Create, update and delete are all asynchronous, and each one returns an operation ID immediately.
- The resource reaches its final state later, and it can fail on the way.
- The same configuration can be applied many times.
- People can change or delete the resource without Terraform.
- The user can cancel while an operation is still running.
- The answer is a design discussion, so no code is required.
- The report gives no numbers for scale, latency or rate limits.

## Variants

- **Short spoken version, as asked:** You are the cloud provider, and you want people to provision a resource with Terraform. What would you do? The candidate reported that this prompt was hard to interpret, so clarifying it is part of the task.
- **Long version:** This is the eight-part list in the Problem section. It is a later expansion of the short prompt, and the interviewer did not read it out.
- **Resource type:** The resource can be a virtual machine, a database instance or a load balancer. The flow stays the same, but the immutable fields and the cost of replacement change.

## Follow-ups

The report shows no follow-up questions. These are practice follow-ups written for this bank, and nobody reported them:

1. The plugin process is killed after the API accepted a create. What happens on the next apply?
2. A create times out, but the resource becomes ready two minutes later. What does the user see?
3. A replacement must cause no downtime, but names are unique. What do you change?
4. An apply manages 1,000 resources and hits the API rate limit. What do you change?
5. How do you bring an existing resource under Terraform?
6. How do you test the plugin without waiting for real provisioning?
7. How do you handle a database password?

## Assumptions

1. **Scope:** We design the plugin and the API contract that it needs. The machinery that places a virtual machine on a host is out of scope.
2. **Resource:** We use a virtual machine called `cloud_instance`, and we note where a database differs.
3. **Create response:** The API returns the resource ID together with the operation ID. If it returned only the operation ID, the plugin would read the resource ID from the operation record.
4. **Idempotency token:** We own the API, so we require it to accept a client token on every write. The server remembers a token for 24 hours.
5. **Names:** A name is unique within a project and region among live resources. It cannot change after creation.
6. **Mutable fields:** Size and tags can change in place. Region, network, image and name force replacement.
7. **Provisioning time:** We assume 4 minutes on average and 10 minutes at the 99th percentile.
8. **Default timeouts:** Create gets 20 minutes, update gets 20 minutes and delete gets 10 minutes. Users can override each one.
9. **Cancellation:** Stopping Terraform stops the waiting. It does not cancel the remote operation.
10. **State storage:** The team uses a remote state backend with locking. State is not stored by the plugin.
11. **Existing resources:** The plugin never silently adopts a resource that it cannot prove it created. It asks the user to import it.
