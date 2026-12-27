# q038: Reusable dropdown menu component

**Kind:** system-design | **Topic:** ML system design | **Roles:** Frontend Software Engineer | **Level:** senior (inferred from the round name) | **Round:** onsite, senior developer round (the first of three rounds in that report) | **Reported month:** Jun 2026 | **Mentions:** 1 | **Frequency:** untagged | **Difficulty:** untagged

**Source:** a reported Roblox interview (Jun 2026).

## Problem

You are building a dropdown menu that many product teams will share. A user presses a trigger, a small list of choices appears beside it, and the user picks one or dismisses the list. Design the component and defend your choices. React is fine, and so is any other frontend framework that you know well.

Your design should cover six areas:

- **API:** Say which props and callbacks the component exposes. Show how a parent can own the state (controlled use) and how the component can own it (uncontrolled use).
- **State:** Say how you track whether the menu is open, which item is selected and which items are disabled.
- **Interaction:** Describe what happens when the user clicks the trigger, clicks outside the menu, or uses only the keyboard.
- **Accessibility:** Name the ARIA attributes, and say where focus goes at each step.
- **Positioning:** Place the menu relative to its trigger, handle the edges of the viewport, and render through a portal.
- **Testing:** Explain how you would prove that the component works.

## Examples

The report gives an API sketch as data. It shows controlled use, with one enabled item and one disabled item.

```jsx
<Dropdown open={open} onOpenChange={setOpen}>
  <DropdownTrigger>Actions</DropdownTrigger>
  <DropdownMenu>
    <DropdownItem onSelect={handleEdit}>Edit</DropdownItem>
    <DropdownItem disabled>Delete</DropdownItem>
  </DropdownMenu>
</Dropdown>
```

The same sketch lists these props for the root:

```ts
open?: boolean
defaultOpen?: boolean
onOpenChange?: (open: boolean) => void
placement?: 'bottom-start' | 'bottom-end' | 'top-start' | ...
closeOnSelect?: boolean
```

The next trace was made up for practice. It uses the items Edit, Delete (disabled) and Share.

```text
Press ArrowDown on the trigger   -> the menu opens and focus is on Edit
Press ArrowDown                  -> focus is on Share, because Delete is disabled
Press ArrowDown                  -> focus wraps to Edit
Press Escape                     -> the menu closes and focus is on the trigger
```

## Constraints

- The component must be reusable, so it cannot depend on one product screen.
- Both controlled and uncontrolled use must work.
- The menu must be fully usable by keyboard and by screen reader.
- A parent with `overflow: hidden` must not clip the menu.
- The report gives no item count, browser list, bundle limit or round length.

## Variants

- **Full form:** The onsite report asks for all six areas listed above.
- **Short form:** A summary listing (also Jun 2026) asks only for a reusable frontend dropdown menu and its API. Start with the API there, and offer the other five areas yourself.
- **Framework choice:** The candidate may answer in React or in another framework.
- **Practice variant, no framework:** The trend guide says that a number of frontend rounds at this company permit only plain HTML, CSS and JavaScript. This prompt permits a framework, but practice the plain version too.

## Follow-ups

The report records no follow-up questions. These are practice follow-ups written for this bank:

1. How would you add nested submenus?
2. How would the design change for a form field that picks a value, or for multiple selection?
3. What changes when the list holds thousands of items, or when the items load from a server?
4. What happens when the menu is opened inside a modal dialog?
5. How does the menu behave on a phone and in a right-to-left language?
6. How would you ship a breaking API change to many teams?
7. Would you build this or adopt an existing headless library?

## Assumptions

- **Meaning of dropdown:** It is a menu of actions, as the sketch shows. A form value picker is a separate Select component that can share the same internals.
- **Selected item:** The prompt mentions a selected item, but a plain action has no lasting selection. The design therefore adds radio and checkbox items for choices that persist.
- **Submenus, search and multiple selection:** The report does not mention them. Version 1 has one level and no search field. Checkbox items cover simple multiple selection.
- **Disabled items:** Arrow keys skip them, because the report's suggested solution does so. A prop can make them focusable.
- **Focus wrap:** The arrow keys wrap at both ends.
- **Modality:** The menu is non-modal. The page behind it can still scroll and be clicked.
- **Size:** A menu has at most about 50 items, and one page may hold 1,000 triggers.
- **Browsers:** The design targets current evergreen browsers, on desktop and mobile.
- **Suggested solution:** The report's solution was not verified, and its hint panel was collapsed. The answer checks it and says where it differs.
