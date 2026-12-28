---
name: acg-ship
description: "Make sure everything is ready, then prepare the commit and the pull request."
disable-model-invocation: true
---

# Ship

Prepare the work for others. Commit and push only when the person says so.

1. Run all tests. If one fails, stop and report it.
2. Make sure that the spec and the plan say what was really built.
3. List the changed files, and point out any that do not belong to this work or that hold a password or key.
4. Draft the pull request with the headings below, in words that somebody who was not there understands.
5. Show the draft and ask whether to commit, and whether to push.

```markdown
## Summary

## Changes

## Spec and plan

## How it was tested
- [ ] One line for each acceptance criterion
```
