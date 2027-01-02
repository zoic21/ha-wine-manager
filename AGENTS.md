# Wine Manager contribution guidelines

These rules apply across the repository. Wine Manager is a Home Assistant integration with a panel for phones and desktops. Read the [relevant milestone](docs/cahier-des-charges.md) and its [mockups](docs/maquettes.md) before changing a workflow.

## Keep the code simple

- Solve the requested problem with as little custom code as possible. Use short functions, descriptive names, and straightforward control flow.
- Check Home Assistant and the repository first. Reuse shared logic. Avoid dependencies, abstractions, and options for hypothetical needs.
- Keep each change focused. Separate unrelated redesigns, version bumps, and releases.

## Prefer native Home Assistant components

- Start with components available in the panel for buttons, fields, entity selectors, dates, dialogs, menus, icons, and notifications. Verify them in Home Assistant.
- Follow Home Assistant conventions for navigation, back actions, themes, translations, and accessibility. Keep a single mobile header.
- Reserve custom code for gaps in native components. Briefly explain significant departures in the change summary. Avoid copying a component or manipulating its internal DOM.
- Mockups specify hierarchy, actions, and required information. Adapt visual details to native components. Keep spacing and alignment consistent, labels short, and controls easy to tap.
- In Python, prefer Home Assistant mechanisms for configuration, storage, events, and panel communication. Release resources on unload. Keep slow work off the event loop.

## Protect the cellar

- Centralize stock rules in the integration. Check permissions, quantities, and locations on every write. Save stock and history together. Prevent duplicate counts after a double tap or reconnection.
- Distinguish vintages and bottle sizes. Sum quantities of the same wine across shelves. Preserve existing data when storage changes.
- Keep manual management available without AI. A photo prepares an editable draft. Only user confirmation adds stock. Distinguish label text, existing data, and AI suggestions.
- Send only the data the selected service needs. Never log photos, secrets, or full conversations. Use fictional data for screenshots and tests.

## Verify before delivery

- Test changed behavior and failure cases. Add a focused regression test for fixes where possible. Never weaken a test to bypass an error.
- Check visual changes on mobile and desktop in light and dark modes. Cover keyboard use, long text, scrolling, back navigation, closing dialogs, and horizontal overflow.
- Update the milestone and visual references when expected behavior changes. Distinguish mockups from screenshots of the running integration.
- Report checks performed and untested areas. Mark a milestone complete only after verifying its acceptance criteria.
