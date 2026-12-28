---
name: acg-build
description: "Build the next phase of the current plan, with its tests."
disable-model-invocation: true
---

# Build

Build one phase of the plan, and only that.

**Needs:** a plan in `docs/plans/`. Without one, stop and suggest `acg-plan`.

1. Read the plan and find the first phase that is not marked complete, or the one that was named.
2. Say in one sentence what you will build.
3. Follow the patterns the project has. When the plan turns out to be wrong, say so and correct the plan first.
4. Write tests for what the phase adds, and run those that it can affect.
5. Mark the phase as complete in the plan, with anything that turned out differently.
6. Say what changed, what was tested and what was not. Ask before you start the next phase. After the last one, the next step is `acg-check`.
