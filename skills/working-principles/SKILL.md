---
name: working-principles
description: Principles for doing the work, as opposed to designing it. Use when writing or reshaping code, fixing a bug, writing or reviewing a test, verifying a result, removing or migrating an API, running a measurement, planning a large mechanical change, or when two fixes have failed the same check.
---

# Working principles

An index of the pstack principles that govern implementation, as `design-principles` does for design. Each link is a short file. Read every principle whose trigger matches what you are about to do.

| Principle | Read it when you... |
| --- | --- |
| [subtract-before-you-add](../principle-subtract-before-you-add/SKILL.md) | start a feature or refactor, or feel the urge to add a guard, validator, or option no requirement asked for |
| [laziness-protocol](../principle-laziness-protocol/SKILL.md) | choose how big a change to make, or repeat one decision in several places |
| [fix-root-causes](../principle-fix-root-causes/SKILL.md) | fix a bug, or reach for a guard, retry, clamp, or swallowed error |
| [attack-the-premise](../principle-attack-the-premise/SKILL.md) | have had two fixes fail the same check |
| [test-behavior-not-implementation](../principle-test-behavior-not-implementation/SKILL.md) | write, change, or review a test |
| [prove-it-works](../principle-prove-it-works/SKILL.md) | are about to say a change works |
| [migrate-callers-then-delete-legacy-apis](../principle-migrate-callers-then-delete-legacy-apis/SKILL.md) | replace or deprecate an API, and are tempted to keep the old one working |
| [outcome-oriented-execution](../principle-outcome-oriented-execution/SKILL.md) | plan a rewrite or migration in phases |
| [sequence-verifiable-units](../principle-sequence-verifiable-units/SKILL.md) | split work into steps, or run a sweep of similar edits |
| [write-it-normal](../principle-write-it-normal/SKILL.md) | write or reshape a function, comment, error, or log message |
| [encode-lessons-in-structure](../principle-encode-lessons-in-structure/SKILL.md) | give the same correction twice, or are about to add an instruction to a skill or `AGENTS.md` |
| [explain-the-number](../principle-explain-the-number/SKILL.md) | trust a measured result such as a benchmark, a timing, or an eval score |
| [guard-the-context-window](../principle-guard-the-context-window/SKILL.md) | plan a long task that reads many files or runs many subagents |
| [never-block-on-the-human](../principle-never-block-on-the-human/SKILL.md) | are about to ask permission for reversible work |

## Tensions

- `migrate-callers-then-delete-legacy-apis` and `outcome-oriented-execution` assume no external users. Check who calls the API before applying them.
- `never-block-on-the-human` does not override a confirm-first rule for destructive or outward-facing actions.
- `subtract-before-you-add` and `laziness-protocol` both push toward the smaller change. When a requirement needs more, build what the requirement names and nothing beyond it.
- `laziness-protocol` passes a consolidated decision "as a simple flag". Pass it as a named value or an enum, or call one of two functions, as `write-it-normal` describes.
