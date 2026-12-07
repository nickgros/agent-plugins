# Correctness

Is the code right, independent of what any spec says?

Principles: `../../principle-fix-root-causes/SKILL.md` (guards, retries, swallowed errors), `../../principle-separate-before-serializing-shared-state/SKILL.md` and `../../principle-make-operations-idempotent/SKILL.md` (concurrency, reruns).

## Hunt

- **Boundary inputs**: empty, null, zero, negative, maximum, duplicate, unicode, very large.
- **Error paths**: swallowed errors, the wrong error type, partial failure that leaves state inconsistent.
- **Off-by-one**: ranges, indices, pagination, inclusive versus exclusive bounds.
- **Ordering and concurrency**: races, missing awaits, re-entrancy, event-order assumptions, shared writers, steps that break when rerun.
- **Resources**: leaked handles, connections, listeners, timers.
- **Callers outside the diff**: a changed signature, default, or return shape breaks distant call sites. Read them.
- **Stale state**: for every write to something other code reads (cookie, storage, URL, cache, context, global), confirm every reader sees it. Correctness that depends on callers reloading, remounting or refetching is a finding unless every caller does, including other repos and stories.

## Report

Each finding gives its location, the defect, a **repro** (the input or state that triggers it), the consequence, and the fix. Without a repro, label it "suspected". If you find nothing, report `No defects found.` and stop.

**Mainly owned by**: divergence from the spec (Spec); defects an attacker can reach (Security); behavior with no test (Test Quality).
