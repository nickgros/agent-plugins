---
name: axis-review
description: 'Review a diff since a fixed point (commit, branch, tag, merge-base) across parallel axes: spec, approach, correctness, security, performance, standards, testability, test quality, scope. Use when the user wants a branch, PR, or work-in-progress reviewed, or says "review since X".'
---

Review the diff between `HEAD` and a fixed point the user supplies. Each axis runs as its own parallel sub-agent with its own brief under `axes/`, so no axis's findings colour another's. This skill selects the axes, dispatches them, aggregates, and writes the review to a Markdown file in a temporary directory.

| Axis | Question | Runs when |
| --- | --- | --- |
| **Spec** | Does it do what the spec asked? | a spec is found (step 2) |
| **Approach** | Is this the simplest straightforward way to do what the change is for? | the diff adds or changes production logic, other than a contained fix inside one function; **or** adds a module, dependency, exported type, or cross-cutting mechanism; **or** changes a schema, persisted format, or exported signature or default; **or** the user asks for it |
| **Correctness** | Is it right, independent of the spec? | always |
| **Security** | Can untrusted input reach a dangerous operation? | the diff touches input parsing or request handlers, authn/authz, crypto, secrets or config, shell/SQL/path/URL construction, deserialization, or dependency manifests |
| **Performance** | Is it needlessly slow or costly at realistic scale (extra round-trips, missing index, N+1, unbounded work)? | the diff adds or changes code that performs I/O (database, network, file, cache), queries, loops over collections, or schema/index definitions |
| **Standards** | Is it well made, per the repo's standards and the smell baseline? | always |
| **Testability** | Can the production code be unit-tested cheaply through its interface? | the diff adds or changes production logic (not config, docs, or generated files) |
| **Test Quality** | Are the tests thorough, correctly labeled, and of high quality? | the diff touches production logic or tests |
| **Scope** | Can a reviewer take this in one pass, or should it be a stack? | >400 changed lines (excluding lockfiles and generated files), **or** >15 files, **or** the commits span more than one unrelated concern |

The brief for each axis is `axes/<axis>.md` (`test-quality.md` for Test Quality), relative to this skill's directory.

## Process

### 1. Pin the fixed point

Whatever the user said is the fixed point (a commit SHA, branch name, tag, `main`, `HEAD~5`, etc.). If they didn't specify one, ask for it.

Capture the diff command once: `git diff <fixed-point>...HEAD` (three-dot, so the comparison is against the merge-base). Also note the list of commits via `git log <fixed-point>..HEAD --oneline`.

Before going further, confirm the fixed point resolves (`git rev-parse <fixed-point>`) and the diff is non-empty. A bad ref or empty diff should fail here, not inside parallel sub-agents.

### 2. Identify the spec source

Look for the originating spec, in this order:

1. Issue references in the commit messages (`#123`, `Closes #45`, Jira keys like `ABC-123`, etc.), fetched with the `issue-tracker` skill when it is present.
2. A path the user passed as an argument.
3. A spec file under `docs/`, `specs/`, or `.scratch/` matching the branch name or feature.
4. If nothing is found, ask the user where the spec is. If they say there isn't one, Spec is skipped with "no spec available".

### 3. Identify the standards and decision sources

- **Standards**: anything in the repo that documents how code should be written, such as `CODING_STANDARDS.md` or `CONTRIBUTING.md`. The smell baseline that applies on top of them lives in `axes/standards.md`.
- **Decisions**: ADRs and decision records (`docs/adr/`, `docs/decisions/`), `AGENTS.md`, `CLAUDE.md`. They can record why a simpler shape was already rejected, which keeps Approach from re-proposing it.

### 4. Select the axes

Classify the diff with `git diff --numstat <fixed-point>...HEAD` plus the commit list, and apply the _Runs when_ column. Done when every axis is marked **run** or **skipped** with the condition it failed.

### 5. Dispatch in parallel

Spawn one sub-agent per selected axis, all in a single batch. Each prompt carries:

- The diff command and commit list.
- The absolute path of the axis brief, with the instruction to read it first and follow it: it holds the axis's criteria and finding format.
- For Spec, Approach and Test Quality: the path or fetched contents of the spec. Approach also gets the PR description when there is one, and the merge-base SHA.
- For Standards: the standards-source files from step 3. For Approach: the decision records from step 3.
- Read-only: sub-agents read code and git history, and leave running tests and editing files to the user, since parallel agents sharing a tree collide.
- The shared finding rules below, verbatim.

#### Shared finding rules

- **Anchors**: every finding opens with `path:line` or `path:start-end`, with lines as they stand at `HEAD`. Every symbol a finding or fix names (function, method, type, config key, env var, test) carries the `path:line` of its definition, private and out-of-diff symbols included, so the reader jumps straight to it.
- **Suggested fix**: every finding ends with one. A brief with its own fix format (Standards' `→` fix, Testability's prescription, Scope's stack, Approach's simpler approach) uses that format as the fix, anchored per the rule above.
  - Local: `path:line` plus a snippet of at most 3 lines.
  - Structural: a short conceptual description, its symbols anchored.
  - 2–3 viable fixes: give at most 2, each with its tradeoff in one line.
  - "Suspected" findings: give the check that would confirm the defect instead.
  - No sensible fix: `no fix suggested: <reason>`.
- **Priority**: every finding carries one: P1 must be fixed before merging, P2 should be fixed before merging, P3 nice to have.
- **Length**: report every finding worth acting on and nothing else: no narration of the search, no restating the diff.
- **Principles**: a brief's `Principles:` line lists principle files, relative to the brief. Read each before judging. A finding that applies one names it, and you may name only principles you read.
- **Cross-axis flags**: something serious that another axis mainly owns gets reported anyway, as a location and one line tagged `(also: <axis>)`, with no fix. A duplicate costs one line; a miss costs a bug.

### 6. Aggregate

Assemble the report under `##` headings in this order, verbatim or lightly cleaned: **Spec**, **Approach**, **Correctness**, **Security**, **Performance**, **Standards**, **Testability**, **Test Quality**, **Scope**. The order runs from _is it the right change_ through _is it right_ and _is it well made_ to _how to ship it_. Keep each finding under the axis that reported it and in that axis's order (see _Why multiple axes_), with the priority its axis gave it.

Resolve every `(also: <axis>)` flag before writing:

- The owning axis reported the same location: fold the flag into that finding as a cross-reference naming both axes.
- The owning axis ran but missed it: message that axis's sub-agent with the flag and ask for either a full finding with a fix, placed under its axis, or `not a defect: <reason>`, after which the flag is dropped from the report.
- The owning axis was skipped: spawn it with its normal brief, scoped to the flagged location and its callers and callees, and handle its reply the same way. The skipped-axes line then reads `<axis>: run on flag from <axis>`.

Findings come from the axes alone; the orchestrator routes flags and writes none itself. Done when no flag remains unresolved.

Then one line listing skipped axes with their reasons, and a one-line summary: total findings per axis, and the worst issue _within each axis_ (if any). Name no single winner across axes: that's the reranking the separation exists to prevent.

### 7. Write the review file

Write the aggregated report to the OS temp directory so nothing lands in the repo. Resolve the temp dir from `$TMPDIR`, falling back to `/tmp` (or `%TEMP%` on Windows), and write to `<tmpdir>/axis-review-<timestamp>.md` so each run gets a fresh file. The file opens with a `#` title naming the fixed point and `HEAD` SHAs, then the diff command and commit list, then the axis sections, skipped-axes line, and summary from step 6.

Done when the file exists. Reply in chat with its absolute path and the one-line summary only; the full report lives in the file.

## Why multiple axes

A change can pass some axes and fail others:

- Follows every standard but implements the wrong thing → **Standards pass, Spec fail.**
- Does exactly what the issue asked but crashes on empty input → **Spec pass, Correctness fail.**
- Correct and well tested, but adds a second config loader beside the existing one, where extending the first would do → **Approach fail.**
- Correct and well tested, but 1,200 lines mixing a rename with a new feature → **Scope fail.**
- Correct and secure, but issues two queries where one would do, or one that misses an index → **Performance fail.**
- Correct, but only testable by mocking three owned modules → **Testability fail.**
- Passes everything else, but the tests are mislabeled, vacuous, or missing → **Test Quality fail.**

Reporting them separately stops one axis from masking another.
