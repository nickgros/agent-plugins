# Approach

Is this the simplest straightforward way to do what the change is for? Correct, tested code can still be the long way round. Reading the diff first anchors you on its shape, so work in this order.

Principles: `../../principle-redesign-from-first-principles/SKILL.md`, `../../principle-subtract-before-you-add/SKILL.md`, `../../principle-minimize-reader-load/SKILL.md`, `../../principle-migrate-callers-then-delete-legacy-apis/SKILL.md`.

1. **Intent.** From the spec, PR description and commits, write what the change must do in one or two sentences, as behavior. Look only at `git diff --stat`. If the intent is unclear, that is the finding.
2. **Your sketch.** From the code at the merge base (`git show <merge-base>:<path>`), its callers, and the sources its inputs come from (the query, store, selector, loader or prop chain that produces them), sketch the smallest change that meets the intent as if the requirement had been there from the start: where state lives, where each transform of shared data happens, which signatures change, what gets deleted, rough size.
3. **Compare.** Now read the diff. Prefer the shape where each piece of state has one owner, each task has one way to do it, and callers need to know least. **Fan-out:** if the diff calls the same helper or applies the same rule in two or more places, trace each one back to where its data comes from. If they share an upstream source, sketch the change there, and keep only what truly needs consumer-only context (display labels, rendering) at the consumers. Report the shared source even when your simpler approach for the rest of the change stays local.
4. **Burden.** The diff carries it. If your sketch meets the intent with less, report it. Otherwise report `Approach holds: <why>` and stop.

Also report a compatibility layer kept for an internal API whose callers are all in this repo, a contract change to persisted data, published packages or other repos' callers with no path for old readers, and a removed lint or architecture test that enforced a boundary.

## Report

Each finding gives the intent, the diff's approach (anchored), your simpler approach as the fix (anchored), what it removes (files, lines), and a verdict: `change in this PR`, `follow-up`, or `note only`, and whether the switch is a one-way or two-way door.

**Mainly owned by**: smells inside one hunk or file (Standards); call sites broken today (Correctness); PR packaging (Scope).
