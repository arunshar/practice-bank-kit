# r013: Resource access control with roles

**Kind:** coding | **Topic:** trees, tries and linked lists | **Roles:** Software Engineer | **Level:** SDE-2 version of the loop | **Round:** onsite technical round 1, coding and low-level design | **Reported:** Jun 2026 | **Mentions:** 1 | **Difficulty:** untagged

**Source:** a reported Rippling interview (Jun 2026). Only a short summary was available. It gives the task, the idea of roles and one follow-up. The candidate passed and said later that the coding did not use AI tools. Some readers doubted the report, so treat the details as uncertain. The class names, method signatures, examples and limits below are mine. The answer adapts the group access entry of the Pinterest bank (i024).

## Problem

Design and code a small system that decides what each user may do with each resource.

The summary asks for two things:

1. The system manages permissions for several operations, such as read, write and delete, on different resources.
2. The system has roles. A role holds permissions, and users receive roles.

This entry turns the summary into one class, `AccessControl(operations=("read", "write", "delete"))`, with these methods:

- `add_resource(resource)` registers a resource, and `remove_resource(resource)` removes it with every permission on it.
- `create_role(role)` creates an empty role, and `delete_role(role)` removes the role, its permissions and its assignments.
- `assign_role(user, role)` gives a role to a user, and `unassign_role(user, role)` takes it back.
- `grant(role, operation, resource)` lets the role run the operation on the resource, and `revoke(role, operation, resource)` undoes exactly that grant.
- `is_allowed(user, operation, resource)` returns `True` when at least one role of the user has that permission, and `False` otherwise.
- `allowed_operations(user, resource)` returns the set of operations that the user may run on the resource.
- `users_with_access(operation, resource)` returns the set of users who may run the operation on the resource.

## Examples

The source gives no examples. Both of these are mine.

Example 1 shows two roles on one resource.

```
add_resource("budget")          add_resource("handbook")
create_role("editor")           create_role("viewer")
grant("editor", "read", "budget")
grant("editor", "write", "budget")
grant("viewer", "read", "budget")
assign_role("ana", "editor")    assign_role("bo", "viewer")

is_allowed("ana", "write", "budget")     -> True
is_allowed("bo", "read", "budget")       -> True
is_allowed("bo", "write", "budget")      -> False
is_allowed("ana", "delete", "budget")    -> False
is_allowed("ana", "read", "handbook")    -> False
is_allowed("dee", "read", "budget")      -> False   (dee has no role)
allowed_operations("ana", "budget")      -> {"read", "write"}
users_with_access("read", "budget")      -> {"ana", "bo"}
```

Example 2 continues from Example 1. Two roles of one user give the same permission.

```
assign_role("ana", "viewer")
revoke("editor", "read", "budget")
is_allowed("ana", "read", "budget")      -> True    (through viewer)
unassign_role("ana", "viewer")
is_allowed("ana", "read", "budget")      -> False
is_allowed("ana", "write", "budget")     -> True
```

## Constraints

- The source gives no limits on users, roles, resources or grants.
- Checks are assumed to be far more frequent than changes.
- A grant, a revoke or an assignment should not get slower as the number of users or resources grows.
- A change must be visible to the very next check.

## Variants

The source lists no separate variants. It asks for the first extension below as a follow-up. I added the second one, because an interviewer is likely to ask about exceptions once folders exist.

1. **Folders (from the source):** A permission on a folder also applies to every file inside it. Write `FolderAccessControl` with these changes:
   - `add_resource(resource, parent=None)` puts the resource inside `parent`, or at the top level.
   - `remove_resource(resource)` also removes everything inside the resource.
   - `move_resource(resource, new_parent)` moves the resource with its contents, and `None` means the top level.
2. **Denials (mine):** Write `DenyAccessControl`, which has folders and two more methods. `deny(role, operation, resource)` refuses the operation on the resource and its contents. `undo_deny(role, operation, resource)` removes that denial. The closest place that has a rule for any role of the user decides. If the user's roles disagree at that place, the answer is `False`.

Example 3 is mine and uses folders.

```
add_resource("finance")
add_resource("payroll", "finance")
add_resource("june.csv", "payroll")
add_resource("notes.txt", "finance")
add_resource("legal")
create_role("auditor")
assign_role("cy", "auditor")
grant("auditor", "read", "finance")

is_allowed("cy", "read", "june.csv")     -> True
is_allowed("cy", "write", "june.csv")    -> False
is_allowed("cy", "read", "legal")        -> False
add_resource("july.csv", "payroll")
is_allowed("cy", "read", "july.csv")     -> True
```

Example 4 is mine. It continues from Example 3 with a `DenyAccessControl` object.

```
deny("auditor", "read", "payroll")
is_allowed("cy", "read", "notes.txt")    -> True
is_allowed("cy", "read", "june.csv")     -> False
grant("auditor", "read", "june.csv")
is_allowed("cy", "read", "june.csv")     -> True    (the file itself is closest)
```

## Follow-ups

The first one comes from the source. The others are likely next questions that I added.

1. How would permission inheritance work, so that a permission on a folder reaches all files inside it?
2. What happens to inherited permissions when a file moves to another folder?
3. How would you support a permission that belongs to one user and not to a role?
4. How would one role include all permissions of another role?
5. How would you list every resource that a user can read?
6. How would you store this in a database, and how would you cache the checks?
7. Who may change permissions, and how would you record the changes?
8. What breaks when many threads use the object at the same time?

## Assumptions

- **Names:** Users, roles, operations and resources are nonempty strings, and they are case-sensitive. Any other value raises `ValueError`. The four kinds are separate, so a role and a resource may share a name.
- **Resource names are unique:** A name identifies one resource in the whole system, even inside different folders. A real system would use ids or full paths.
- **Unknown names:** An unknown role, operation or resource raises `ValueError`, because a silent `False` would hide a typing mistake.
- **Unknown user:** The class has no user list. A user without a role gets `False` and no error.
- **Duplicates:** Adding a resource or creating a role under a name in use raises `ValueError`. The existing one does not change.
- **Default answer:** Access is refused unless a grant allows it.
- **Several roles:** In the first two classes, permissions add up. One role that allows the operation is enough.
- **Operations are independent:** A permission to write does not include a permission to read.
- **Repeated calls:** A second identical grant or assignment changes nothing, and one revoke or unassign removes it.
- **Missing facts:** Revoking a grant or removing an assignment that does not exist does nothing. This also holds when the access is inherited from a folder.
- **Reused names:** A removed resource or deleted role leaves nothing behind. A new one with the same name starts empty.
- **Folder:** A folder is a resource that contains others, so the class does not have a separate folder type. A grant on a folder covers the folder itself and its contents at any depth. It does not reach the parent or a sibling.
- **Moves:** Rules set directly on moved resources stay with them, and inherited access follows the new place. Moving a resource into itself or into its own contents raises `ValueError`.
- **Depth:** Folders can be nested to any depth.
- **Denials, same key:** A role has one rule per operation and resource. A later `grant` or `deny` replaces the earlier one.
- **Denials, tie:** When two roles of the user have opposite rules at the closest place, the denial wins.
- **Denials, undoing:** `revoke` removes only a grant, and `undo_deny` removes only a denial.
- **Results:** Each returned set is a new set, so editing it does not change any permission.
- **Threads:** The classes serve one thread. Follow-up 8 covers the rest.
