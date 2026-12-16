---
name: principle-write-it-normal
description: "Apply when writing or reshaping a function, comment, error, or log message. Write the version a reader follows top to bottom on the first pass, the way a careful engineer would."
disable-model-invocation: true
---

# Write It Normal

Write the version a reader follows top to bottom on the first pass. Everything below is a default, not a rule to satisfy. Match the surrounding file first. Complexity is whatever makes code hard to understand or change; line count, function length, and argument count are not the measure.

Strange code comes from five habits. Hunt for them:

- **Compression**: several steps packed into one expression, tuple, or sentence.
- **Invention**: a helper, type, wrapper, or term the codebase or language already has.
- **Ceremony**: structure that serves an abstraction rather than the reader.
- **Context-dependence**: a comment that only makes sense right after the previous one.
- **Copying**: an idiom reused from nearby code without asking whether it fits here.

## Shape

- Inline a helper when the reader must jump to it to see what happens, when it wraps one call, or when two helpers only make sense read together. Extract one when the caller then reads as an overview of its steps, when it has a second caller, or when a test calls it directly. A maze of tiny functions and a 200-line function that repeats itself are both failures.
- Split an expression read inside out into named steps, one per line. Keep left-to-right chains and well-known combinators as they are.
- Give positions names: two plain variables instead of a tuple built only to destructure, named fields for same-typed arguments, and an enum or two separate functions in place of a `bool` or mode parameter. Near-duplicate sibling functions are fine.
- Return a union that names the outcome or the decision, and switch on it exhaustively. Derive state from what already exists instead of keeping a second copy in sync.
- Call the constructor or method itself, not a local closure standing in for it.

## Comments

Comment where the code is surprising, ordering-sensitive, or roundabout on purpose, and say why: why this and not the obvious version, one comment per case of a non-obvious switch, a warning where the next mistake would happen. Short step labels in a long function are fine. Where a dependency or callback is injected only so tests can replace it, say so at its declaration. Each comment names what it refers to and stands on its own. Cut comments that restate the code, the surrounding context, or the task.

## Errors, logs, and names

- An error says who failed to do what, with the IDs needed to act on it. A log or status line says what actually happened, at the level it deserves.
- A name promises exactly what the code delivers: `default()` is safe to use without thinking, `new()` is cheap, `skipped` is harmless. Use the team's established term for a thing.

## Rewrites

A readability rewrite keeps observable behavior, including what gets logged. Propose a behavior change and ask before making it.

The sign you over-applied this: every line is defensible under a rule, and the whole is strange.
