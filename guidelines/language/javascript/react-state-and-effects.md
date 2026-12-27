# React State And Effects

## Rules

- Keep a single owner for state that several components share. Compute filtered lists, totals, and other values derived from current props or state during render. Store a separate value when it has its own lifecycle, such as an editable draft.
- Keep work initiated by a specific action in that action's handler. Use effects to synchronize with an external system, such as a subscription or browser API. Pair setup with cleanup and keep the dependencies complete.
- Use an entity's stable ID for its list key when items may move, be inserted, or be removed. Change a component's key deliberately when switching to a new entity should reset its local state.
- For data loading, use the repository's existing loader or query layer. Keep loading, empty and error states visible. Discard late responses when the selection changes so stale data cannot replace the current view.
- Test behavior through the visible controls. For a stateful list, cover reordering or removing an item and check that the remaining item's input state stays with the correct entity.

## Review

Check that an effect names the external system it synchronizes. Verify that it can clean up and run again without leaving duplicate subscriptions or restoring stale state.

Reference [React's guidance on effects](https://react.dev/learn/you-might-not-need-an-effect).
