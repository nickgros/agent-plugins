---
name: axis-review-and-fix
description: Run an axis review on a diff, then triage the findings and fix the ones worth fixing.
disable-model-invocation: true
---

Run the `axis-review` skill, then act on its findings. The review stays read-only; this skill is where the edits happen.

## 1. Review

Invoke the `axis-review` skill with the fixed point the user gave (it asks for one if they didn't). Done when it has written its review file; read that file in full.

## 2. Triage

Give every finding a verdict with a one-line reason. Priority informs the verdict but does not decide it.

- **fix**: apply it in this change.
- **before**: a change that would be easier to review on its own and makes this one easier ("first make the change easy, then make the easy change"), landed ahead of it.
- **after**: a follow-up, worth doing but best reviewed on its own once this change lands.
- **skip**: not worth doing.

Weigh each finding by:

- **Code is cheap.** A small improvement that raises quality gets fixed now. Deferring it saves nothing.
- **Review is expensive.** A big edit is no reason to skip a fix, but it is a reason to ship it separately. When folding a fix in would make the diff hard to review, because it is large or a different concern from the task, mark it **before** if the task builds on it, otherwise **after**.
- **Complexity is expensive.** Judge a fix by the complexity it leaves behind: new abstractions, options, indirection, or branches for cases that don't occur. Skip a finding whose fix costs more complexity than the defect does, and when a finding offers two fixes, take the one that leaves less.
- **Tests earn their place by catching regressions.** Add a missing test when it pins behaviour a plausible future change could break. A test that restates the implementation or covers a path nothing threatens bloats the PR: skip it.

Done when every finding in the file has a verdict.

## 3. Check with the user

Two kinds of verdict reshape the work, so the user sees them before anything is applied:

- A **significant** fix changes the shape of the solution: it adopts a different approach (most Approach findings), adds or removes a module or dependency, or changes a schema, persisted format, or exported signature.
- A **before** verdict reorders the work: the preparatory change lands first, as its own commit or a stack layer beneath this one (the `gh-stack` skill handles stacks).

Present each one with the finding, the proposed change, and its tradeoff in a line or two. Wait for their answer, since either can make other findings moot, then update the verdicts to match.

With neither, go straight to step 4.

## 4. Fix

Apply each **before** change the user approved, in the shape they chose, then every **fix** verdict. Once all are applied, run the checks the repo provides for the touched code (tests, type check, lint). Done when every fix is applied and those checks pass, or a failure is shown to predate the change.

## 5. Report

Reply with the review file path, then the findings grouped by verdict: done before the change, fixed, deferred as follow-ups, and skipped, each with its one-line reason. Draft each follow-up per the `writing-issues` skill, ready for the user to file; filing it is theirs. List any check that still fails, with its output.
