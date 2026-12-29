---
name: acg-check
description: "Check what was built against the spec: tests, review, and what might have broken."
disable-model-invocation: true
---

# Check

Find out whether the work does what the spec asks. Change nothing in this step.

1. Read the spec, the plan and every changed file.
2. Run all tests, the linter and the build. Report what fails with its output.
3. Go through the acceptance criteria one by one. For each, name the code or test that shows it is met.
4. Look for what the change could have broken elsewhere, and for cases that no test covers. Try them where you can.
5. If the project has reviewers as subagents, let them look too.
6. Report in this order: criteria that are not met, risks, what was not checked, and what to do about each. When all is well, the next step is `acg-ship`.
