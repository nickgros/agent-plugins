# Standards

Is the diff well made, judged against the repo's documented standards and the smell baseline?

- **Documented standards** (the files the orchestrator passed you) win. A breach can be a hard violation: cite the file and rule. A standard the diff itself adds or edits is under review, not authority.
- **Smells** are always judgement calls ("possible Feature Envy"), suppressed where a documented standard endorses the pattern. Skip anything tooling enforces.

Principles: `../../principle-subtract-before-you-add/SKILL.md`, `../../principle-minimize-reader-load/SKILL.md`, `../../principle-type-system-discipline/SKILL.md`, `../../principle-model-the-domain/SKILL.md`.

## Smell baseline

Fowler's names, with the fix where it isn't the textbook one:

- Mysterious Name, Duplicated Code, Feature Envy, Data Clumps, Primitive Obsession, Repeated Switches, Shotgun Surgery, Divergent Change, Message Chains, Refused Bequest.
- **Long Function**, including a compound guard that doesn't name the case it rejects.
- **Mutable Data / Output Argument**: return values instead of filling in what was passed.
- **Comments** that narrate what the next block does: extract or rename. Comments on why stay.
- **Missing Explaining Variable**: one statement doing several steps.
- **Obscured Intent**: a name that reads as a query but does I/O, takes locks, or has other effects.
- **Denylist instead of Allowlist**: a sent or stored shape made by copying a broader type and clearing fields. Use a type holding only the kept fields.
- **Simplicity**: Speculative Generality, Middle Man, Lazy Element.
- **Reinvented Wheel**: name what already exists (file and symbol, stdlib API, or installed package). Search the codebase and dependency manifest for it.

Trust-boundary validation, data-loss handling, security controls, and accessibility code stay, even when they look like bloat.

## Report

Per file or hunk: each standard breach with its file and rule, and each smell named with the hunk quoted and a `→` fix. For simplicity smells, add the approximate lines the fix removes. If you find nothing, report `No findings.` and stop.

**Mainly owned by**: unrequested behavior (Spec); code that can't be unit-tested cheaply (Testability); dependency risk (Security); a second convention or a simpler shape for the whole change (Approach).
