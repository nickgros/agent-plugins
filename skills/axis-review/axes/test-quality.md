# Test Quality

Are the tests for this change thorough, correctly labeled, and of high quality?

Principles: `../../principle-test-behavior-not-implementation/SKILL.md`.

A finding whose fix lands in test code is yours. One whose fix lands in production code is Testability's: flag it `(also: Testability)`.

## Report

- **Coverage**: which tests cover the changes and the spec.
- **Missing cases**: behavior in the diff or spec that no test exercises, especially error paths and boundary inputs.
- **Quality**: _mislabeled_ (claims a behavior or test level it doesn't match), _vacuous_ (would still pass if the behavior broke), _past the interface_ (would fail if only the internals changed), _obscure_ (the name and setup don't show which rule it checks).

Quote the test file and name for each finding, with the test to add or the change to make.

**Mainly owned by**: production code shaped so it can't be tested cheaply (Testability).
