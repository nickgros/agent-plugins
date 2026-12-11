---
name: writing-issues
description: How to write a tracker issue (story, improvement, bug, or task) so it states the need and leaves the plan to the implementer. Use when drafting an issue or filing follow-up work in an issue tracker.
---

An issue is read by whoever picks it up, possibly much later. That person, or agent, will research the work when it is imminent, more deeply than the author did, and will reach the same plan or a better one. So an issue carries the **need** and leaves the **plan** to them.

A **premature plan** is the failure this guards against: an issue that sketches the implementation from research done in passing. Its steps harden into requirements nobody needs, and the implementer has to pick apart every requirement to tell a real need from an assumption the sketch made. It also goes stale as the code moves.

## Pick the issue type

The type decides the framing. These are the Synapse Jira types; map them onto another tracker's types by the same intent.

- **Story / Improvement**: a feature, centred on the user. Emphasises user intention and acceptance criteria. Leaves implementation to the implementer.
- **Bug**: something behaves unexpectedly. Emphasises reproduction steps (or a pointer to the unexpected state) plus expected vs. actual behaviour. Leaves the fix to the implementer.
- **Task**: a mechanical change to the system, or a change needed to meet a nonfunctional requirement (performance, security, an upgrade). Here the change itself can be the point, so implementation details belong when they are the requirement: the rename to make, the version to reach, the limit to meet.

## What an issue carries

Include only the sections that apply, and scale length to the weight of the work: a small bug or task may need only a few lines. Write a section only when it has content, and state each fact once.

- **Problem**: what is wrong or missing, and who it hurts, from their point of view. For a Bug, this is where reproduction steps and expected vs. actual behaviour live.
- **Why now**: what surfaced it, with a pointer to the evidence: the review finding, the failing case, the conversation, the user report.
- **Outcome**: the observable result once the issue is done, written as acceptance criteria (omit if a Bug's expected behaviour already says it completely). Make it precise enough to reject a plausible wrong fix: where a near-miss would pass a loose wording, name the near-miss and rule it out ("shown in the user's local time, not the server's").
- **Constraints**: limits imposed by a real need (a caller that must keep working, a deadline, a compatibility promise), each with the need it comes from. A constraint you assumed rather than confirmed goes under Observations as an open question ("Does anything outside this service read this field?").
- **Decisions**: decisions made with the user that shape the work (what it must rely on, what it leaves out), each with its reason, so the implementer neither re-opens it nor mistakes it for a guess. Tracker bookkeeping, such as why this is a new issue or which epic it sits in, goes in the issue's fields and links.
- **Observations**: facts you already found that will save the implementer a search, labelled as observations. They are leads to check, not requirements. Record what you came across while doing other work; the digging is the implementer's.

## The requirement test

Every requirement and acceptance criterion must name the need behind it. Then ask: if the implementer found a better design, would this line still hold?

- **Premature plan:** "Extract `parseRow()` into `shared/csv.ts` so both the importer and API use it."
- **Need + observation:** "Malformed dates must fail identically in the importer and API. *Observation:* both currently share the importer's date parser."

A line that holds for any good design is a requirement. A line that holds only for the design you sketched is plan: cut it, or demote the fact behind it to an observation. A Task's implementation details pass when the change they describe is the need itself.

Done when every line of the issue passes that test or is labelled an observation or decision.
