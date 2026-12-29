---
name: acg-plan
description: "Turn the current spec into phases that can each be built and checked on their own."
disable-model-invocation: true
---

# Plan

Decide the order of the work and how each part is checked. Write no code in this step.

**Needs:** a spec with a `## Research findings` section. Without the section, say so and ask whether to go on.

1. Read the spec with its findings, and the code that will change.
2. Split the work into phases. Each phase leaves the project working and can be checked by itself.
3. For each phase write the files to change, the decisions it takes, and how to tell that it is done.
4. List the risks, with an answer to each.
5. Check that every acceptance criterion belongs to a phase.
6. Save the plan as `docs/plans/<name>.md`, with the name of the spec. The next step is `acg-build`.
