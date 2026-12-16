# agent-plugins

This repo sets up agent environments: `install.sh` writes to `~/.agents/skills`, `~/.omp/agent` and `~/.config/agent-sandbox`.

- Work on this repo in the `agent-plugins` sandbox (`asbx up agent-plugins`, manifest in `sandbox-projects/`). Its guest has no host skills mount, and every provision runs `install.sh` from a clean checkout, so it is the fresh-machine test.
- On the host, run only what touches the host on purpose: `./install.sh`, and `asbx` commands, which need host Incus. Test installs and syncs in the sandbox or in a scratch project directory, never by redirecting `HOME`.
- `sandbox/` is the `asbx` tool (tests: `python3 -m pytest sandbox/tests`). `sandbox-projects/` is how I use it.

## Vendored skills

Skills listed in `skills-lock.json` come from upstream. `pnpm skills:sync` overwrites them with upstream's copies, so a local change survives only if its intent is recorded.

- A commit that changes a vendored skill, or adds repo text that overrides or counters one, gets one `Intent:` trailer per decision it makes against upstream: what we want, and why, on one line. Retire an intent with an `Intent-Dropped:` trailer carrying the same text.
- After a sync, before committing it, list the active intents:

  ```sh
  comm -23 \
    <(git log --format='%(trailers:key=Intent,valueonly,unfold)' | sed '/^$/d' | sort -u) \
    <(git log --format='%(trailers:key=Intent-Dropped,valueonly,unfold)' | sed '/^$/d' | sort -u)
  ```

  Check the whole incoming diff against each one, including skills we have never edited. Restore what violates an intent. If we accept upstream's change instead, record that with `Intent-Dropped:` in the sync commit.
