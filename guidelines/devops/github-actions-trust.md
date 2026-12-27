# GitHub Actions Trust Boundaries

## Rules

- Run pull-request tests with a read-only token and without deployment or signing credentials. Give publishing permissions only to the trusted job that needs them and use protected environments for production releases.
- Keep workflows that triage a pull request separate from jobs that execute its proposed changes. A privileged workflow may use PR metadata for labeling or commenting. Keep checkout, execution and installation of PR-controlled content inside the unprivileged testing workflow.
- Pass titles, branch names and other contributor-controlled text to tools as data. In shell steps, pass them through environment variables and quote the expansion.
- Pin third-party actions to reviewed full commit hashes. Audit reusable workflows and composite actions for the permissions, secrets and input handling they inherit.
- In a privileged job, verify an artifact's producing workflow, repository and expected revision before using it. Keep executable artifacts from untrusted runs out of jobs with access to sensitive credentials.

## Review

For each job, identify who controls the trigger, source files and artifacts. Review its effective token permissions and available secrets together with those inputs.

References [GitHub's secure use guidance](https://docs.github.com/en/actions/reference/security/secure-use) and [pull-request target guidance](https://docs.github.com/en/actions/reference/security/securely-using-pull_request_target).
