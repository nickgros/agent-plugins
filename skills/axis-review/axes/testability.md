# Testability

Can the production code's behavior be covered by cheap, contained unit tests through its interface? If not, what refactor gets it there?

Substituting true boundary dependencies (time, randomness, third-party services, sometimes the network, filesystem, or database) is correct design. Anything else that blocks a test from reaching the behavior has one of these causes:

| Diagnosis | Evidence | Prescription |
| --- | --- | --- |
| **Hidden dependency** | `new Client()`, `Date.now()`, `process.env`, a global singleton, inline | inject it |
| **Tangled effect** | decisions interleaved with writes, sends, or mutation | a pure core that returns a value, and a shell that applies it |
| **Shallow chain** | behavior spread over modules a test must substitute | merge them and test at the new interface |
| **Wide interface** | reaching one behavior needs many params or fixtures | narrow it; bundle clumped params |
| **Hypothetical seam** | an interface with one production implementation, there for a test double | remove it; test with a local stand-in |
| **Unobservable outcome** | the result shows only in internal state, logs, or spies | return the result |

Read the evidence from the diff's test setup. Where there are no tests, sketch the one you'd have to write.

## Report

Each finding gives the quoted evidence, its diagnosis, a before → after sketch of the interface, and the unit test that becomes cheap, in one line. Drop a finding with no such test. If nothing blocks reach, report `Reach is clear.` and stop.

**Mainly owned by**: fixes that land in test code (Test Quality); design smells with no test cost (Standards); the same logic repeated across call sites, or where it should live (Approach).
