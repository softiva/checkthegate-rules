---
name: acg-spec
description: "Write down what a feature or change has to do before any code is written."
disable-model-invocation: true
---

# Specify

Write down what is wanted, so that the work can be judged against it. Write no code in this step.

1. Ask for a short name if none was given, and use it in lowercase with hyphens.
2. Read the parts of the project the request is about, so that you ask only what the code cannot answer.
3. Ask for what is still open: the goal, who needs it, how to tell that it is done, limits, and what is out of scope. Suggest an answer for each question.
4. Save the result as `docs/specs/<name>.md` with the headings below.
5. Say in a few sentences what you wrote and what you assumed. The next step is `acg-research`.

```markdown
# Spec: <name>

## Goal

## User stories

## Acceptance criteria
- [ ] One sentence each, and each can be checked

## Constraints

## Out of scope
```
