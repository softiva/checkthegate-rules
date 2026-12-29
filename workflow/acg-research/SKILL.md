---
name: acg-research
description: "Study the code and the web for what the current spec needs, and add the findings to it."
disable-model-invocation: true
---

# Research

Find out how the spec can be met, and at what cost. Write no code in this step.

**Needs:** a spec in `docs/specs/`. Without one, stop and suggest `acg-spec`.

1. Read the newest spec in `docs/specs/`, or the one that was named.
2. Search the project for code to reuse, patterns to follow, and anything the change would break.
3. If the change needs servers, storage or paid services, ask what the person prefers before you compare any.
4. Look up what you are not sure of in current documentation. Note the address of every source.
5. Add a `## Research findings` section to the spec: what the code offers, what the sources say, the way you recommend and why, its risks, and what in the spec should change.
6. Say what matters most in a few sentences. The next step is `acg-plan`.
