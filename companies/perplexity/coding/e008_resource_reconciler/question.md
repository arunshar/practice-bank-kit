# e008: Resource reconciler for desired, recorded and remote state

**Kind:** coding. **Topic:** arrays, hashing and prefix sums. **Roles:** SWE. **Level:** not stated. **Round:** not stated. **Reported month:** not shown. **Mentions:** 1.

**Source:** This is a reported Perplexity interview (month not shown). Only a short summary, cut off in the middle, and two part titles were available. They confirm six parts, the three inputs, the CREATE plan of Part 1 and the apply step of Part 2. The field names, the error rules and all of Parts 3 to 6 are my reconstruction.

## Problem

You are writing the core of a small infrastructure tool. It works with three views of the same resources.

- **Desired config:** a mapping from an address, such as `"db"`, to a `ResourceSpec`. The user wrote it.
- **Recorded state:** a mapping from an address to a `ResourceBinding`. The tool wrote it during earlier runs, and it remembers the remote id of each resource.
- **Remote client:** an object that can read and change the live resources.

The question has six parts. The first two are below, and the other four are under Variants.

```python
class ResourceSpec:       # type: str, attributes: Mapping[str, str], depends_on: tuple[str, ...]
class ResourceBinding:    # type: str, remote_id: str, depends_on: tuple[str, ...]
class Change:             # action, address, spec, remote_id, changed

client.create(spec) -> str                 # the new remote id
client.read(remote_id) -> Mapping | None   # the live attributes, or None when the resource is gone
```

`Change.action` is a member of `Action`, which has `CREATE`, `UPDATE` and `DELETE`. Any client method may raise `RemoteError`.

**Part 1:** Write `plan_creates(desired, state, client)`. It returns the CREATE changes in ascending address order.

- An address with no binding needs a CREATE, and the client is not called for it.
- An address with a binding is checked with `client.read`. It needs a CREATE only when the read returns `None`.
- The planner changes neither the state nor the remote.
- `Change.remote_id` holds the recorded id, or `None` when there was no binding.

**Part 2:** Write `apply_creates(changes, state, client)`. It creates each resource in the given order and saves the new binding under its address in `state`. A binding for a resource that is gone gets replaced.

- If a create raises `RemoteError`, the error reaches the caller. Bindings saved before it stay in the state.
- A plan that no longer matches the state raises `StalePlanError` before any remote call.

## Examples

The source showed no examples, so all of these are mine.

**Example 1 (Part 1):** The live resources are `r-1` only.

| Address | Binding | Live | Result |
|---|---|---|---|
| `web` | none | not read | CREATE with `remote_id=None` |
| `db` | `r-1` | yes | no change |
| `cache` | `r-2` | no | CREATE with `remote_id="r-2"` |

The plan is `[CREATE cache, CREATE web]`. The client gets two reads, for `r-1` and `r-2`.

**Example 2 (Part 1):** The desired addresses `vm.2`, `vm.10` and `Vm.3` have no bindings. The plan order is `Vm.3`, `vm.10`, `vm.2`, because addresses compare as plain strings.

**Example 3 (Part 2):** The plan is `[CREATE db, CREATE web]`, and `db` had a binding to a resource that is gone. The client hands out `new-1` and then `new-2`. The state becomes `db -> new-1` and `web -> new-2`. A second call to `plan_creates` returns `[]`.

**Example 4 (Part 2):** The plan creates `a`, `b` and `c`, and the create of `b` fails. The state gains `a` only, and `RemoteError` reaches the caller. The next plan covers `b` and `c`.

## Constraints

The source gave no limits. These are my working limits.

- There are up to $10^5$ addresses and $2 \cdot 10^5$ dependency entries in total.
- An address is a non-empty string.
- A remote call is far slower than any local step, so the number of calls matters.
- A dependency chain may be thousands of resources long.

## Variants

The listing names Part 1 and Part 2 as separate problems. Parts 3 to 6 exist, but their content was not shown. The versions below are my practice extension, and the real parts may differ. The client gains two methods for them.

```python
client.update(remote_id, changed) -> None   # sets these attributes and leaves the others alone
client.delete(remote_id) -> None            # a missing id is not an error
```

**Part 3, drift:** Write `plan_updates(desired, state, client)`. It returns an UPDATE for each live resource that differs from its spec, in ascending address order. `Change.changed` holds only the attributes that must be set. An extra live attribute that the spec does not mention is fine. A different set of recorded dependencies also needs an UPDATE, possibly with an empty `changed`. A live resource whose type changed raises `ValueError`.

- Example: the spec of `b` has `size=2, zone=x`, and the live resource has `size=1, arn=q`. The result is one UPDATE with `changed={"size": "2", "zone": "x"}`.

**Part 4, removal:** Write `plan_deletes(desired, state)`. It returns a DELETE for each recorded address that is no longer desired, in ascending address order.

- Example: the state holds `z`, `b` and `a`, and only `b` is desired. The result is `[DELETE a, DELETE z]`.

**Part 5, one ordered plan:** Write `plan(desired, state, client)`. A spec lists in `depends_on` the addresses that must exist before it.

- Creates and updates come first, and deletes come last.
- Order all desired addresses so that each one follows its dependencies. Whenever several could go next, take the smallest address. Then drop the unchanged addresses.
- Order the deletes so that each resource goes before the resources it uses, with the same tie rule. The recorded `depends_on` gives these links.
- A dependency that is not in the desired config raises `ValueError`. A cycle raises `CycleError`. Both happen before any read.
- Each bound desired address is read exactly once.
- Example: `app` uses `db` and `net`, `db` uses `net`, and `bucket` uses nothing. The state holds `old-vm`, which uses `old-disk`. The plan is CREATE `bucket`, `net`, `db`, `app`, then DELETE `old-vm`, `old-disk`.

**Part 6, partial failure:** Write `apply_plan(changes, state, client)`. It keeps going after a `RemoteError` and returns `ApplyReport(applied, failed, skipped)`.

- A create or an update is skipped when one of its direct dependencies failed or was skipped in this run.
- A delete is skipped while the binding of any other address still lists it as a dependency.
- A failed or skipped address keeps its old binding, or still has none.
- An UPDATE with an empty `changed` rewrites the binding and makes no remote call.
- Example: `db` uses `net`, `app` uses `db`, `log` uses nothing, and the create of `db` fails. The report has `applied=["log", "net"]`, `failed={"db": ...}` and `skipped=["app"]`.

## Follow-ups

The source showed no follow-ups. These are the ones I expect.

1. The process dies after `client.create` returns and before the binding is saved. What happens on the next run?
2. Two people run the tool at the same moment. How do you keep them safe?
3. How would you speed up a plan with thousands of remote reads?
4. A type change needs a replacement. How would you add it?
5. The user removes an attribute from a spec. Does the tool notice?
6. How would you store the state in a file or a database?

## Assumptions

1. **Missing remote resource:** the summary is cut off right after it mentions `client.read` for a bound address. I assume that a read of `None` leads to a CREATE.
2. **Failed read:** a `RemoteError` during a read stops the plan. It never counts as a missing resource.
3. **Empty attributes:** a read of `{}` means that the resource exists.
4. **Address order:** addresses compare by Unicode code point, so `vm.10` comes before `vm.2`. A desired address that is empty or is not a string raises `ValueError`.
5. **Saving:** `state` is a mutable mapping, and writing to it counts as saving. Each binding is written right after its own create.
6. **Failed create:** in Part 2 the first failure stops the run. Part 6 is the version that continues.
7. **Stale plan:** a plan is stale when the recorded id at an address differs from `Change.remote_id`. Applying the same CREATE plan twice is therefore an error.
8. **Malformed plan:** two changes for one address raise `ValueError`. So do a CREATE or UPDATE without a spec, an UPDATE or DELETE without a remote id, and any change other than CREATE in Part 2. All of these checks run before the first remote call.
9. **Parts 1 and 2 and dependencies:** Part 1 ignores `depends_on`, and Part 2 only copies it into the binding.
10. **Attribute values:** they are strings. An attribute counts as changed when the live key is missing or its value differs.
11. **Dependency lists:** order and repeats in `depends_on` do not matter when two lists are compared.
12. **Type change on a missing resource:** this is a plain CREATE, because nothing is left to replace.
13. **Removed address:** Part 4 does not read it first, because deleting a missing id is allowed. The apply step then drops the binding.
14. **Unchanged dependency:** in Part 6 an unchanged resource blocks nobody, even when something it depends on failed.
15. **Other exceptions:** Part 6 catches only `RemoteError`. A programming error reaches the caller.
