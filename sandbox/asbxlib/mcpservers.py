"""Remote MCP servers (`mcp_servers` in the config and manifest) written into
the guest's Claude Code and omp configs on every `asbx up` and `asbx settings-sync`.

asbx only declares servers. Each harness signs in to them itself, inside the
guest, and keeps its own token, so no OAuth credential ever leaves the host or
moves between harnesses.

Both target files are also written by their harness: Claude Code keeps all
its state in ~/.claude.json, and omp records an OAuth binding (`auth`) under a
server's entry after sign-in. So the files are merged, never replaced: for
each server it manages, asbx sets `type` and `url` and keeps the entry's other
keys while the URL is unchanged (a new URL drops them, so a sign-in binding is
never sent to another server); it removes servers an earlier sync added that
are no longer declared; everything else in the file is left alone. A file is
only written when that changes it, so a sandbox without MCP servers is never
touched.

The host reads these guest files only to merge into them. What it parses goes
back into the same guest file and nowhere else.
"""
from __future__ import annotations

import json
import posixpath
import shlex
from typing import Optional

from . import ui
from .backend import Guest
from .errors import AsbxError

STATE_VERSION = 1
TMP_SUFFIX = ".asbx-tmp"
# (harness, path under the guest home). Both hold `mcpServers` at the top level.
TARGETS = (
    ("claude", ".claude.json"),
    ("omp", ".omp/agent/mcp.json"),
)
STATE_PATH = ".asbx/mcp-servers.json"
# A harness may rewrite its file between our read and our rename; each retry
# re-reads and re-merges, so a write that lands in between isn't lost.
WRITE_ATTEMPTS = 3


def merge(doc: dict, servers: dict[str, dict[str, str]], previous: list[str]) -> dict:
    """`doc` with `servers` applied and the `previous` sync's servers that are
    no longer declared removed. A server entry keeps keys asbx doesn't set
    while its URL is unchanged."""
    current = doc.get("mcpServers")
    current = dict(current) if isinstance(current, dict) else {}
    for name in previous:
        if name not in servers:
            current.pop(name, None)
    for name, spec in servers.items():
        entry = current.get(name)
        keep = entry if isinstance(entry, dict) and entry.get("url") == spec["url"] else {}
        current[name] = {**keep, **spec}
    out = dict(doc)
    if current:
        out["mcpServers"] = current
    else:
        out.pop("mcpServers", None)
    return out


def _content(path: str) -> str:
    """Shell snippet printing the guest file at `path`, nothing when absent."""
    q = shlex.quote(path)
    return f"{{ [ ! -e {q} ] || cat {q}; }}"


def _digest_cmd(path: str) -> str:
    """Shell snippet printing the sha256 of `_content(path)`, computed in the guest."""
    return f"{_content(path)} | sha256sum | cut -c1-64"


def _read(g: Guest, user: str, path: str) -> tuple[str, str]:
    """(guest-side sha256, text) of the guest file at `path`; text is '' when absent."""
    proc = g.exec(["bash", "-c", f"{_digest_cmd(path)} && {_content(path)}"], user=user, check=False)
    if proc.returncode != 0:
        raise AsbxError(f"mcp servers: cannot read {path}: {(proc.stderr or '').strip()}")
    digest, _sep, text = (proc.stdout or "").partition("\n")
    return digest, text


def _read_text(g: Guest, user: str, path: str) -> str:
    return _read(g, user, path)[1]


def _parse(text: str) -> Optional[dict]:
    """{} for an empty file, None for one that isn't a JSON object (left alone
    rather than clobbered)."""
    if not text.strip():
        return {}
    try:
        data = json.loads(text)
    except ValueError:
        return None
    return data if isinstance(data, dict) else None


def _read_state(g: Guest, user: str, path: str) -> list[str]:
    try:
        data = _parse(_read_text(g, user, path))
    except AsbxError:
        return []
    names = (data or {}).get("servers")
    if not isinstance(names, list) or not all(isinstance(n, str) for n in names):
        return []
    return names


def _apply(g: Guest, user: str, uid: int, path: str, servers: dict[str, dict[str, str]],
           previous: list[str]) -> Optional[bool]:
    """Merges `servers` into the guest file at `path`. True when it wrote the
    file, False when it was already up to date, None when it isn't a JSON
    object. The file is re-read just before the rename; if a harness rewrote
    it meanwhile, the merge starts over from the new content."""
    tmp = path + TMP_SUFFIX
    digest, text = _read(g, user, path)
    for _attempt in range(WRITE_ATTEMPTS):
        doc = _parse(text)
        if doc is None:
            return None
        merged = merge(doc, servers, previous)
        if merged == doc:
            return False
        g.exec(["mkdir", "-p", posixpath.dirname(path)], user=user)
        g.push_text(tmp, json.dumps(merged, indent=2) + "\n", mode="0600", uid=uid, gid=uid)
        # One exec: unchanged since the read, then rename, so neither harness
        # reads a half-written file.
        unchanged = f'[ "$({_digest_cmd(path)})" = {shlex.quote(digest)} ]'
        proc = g.exec(["bash", "-c", f"{unchanged} && mv -f {shlex.quote(tmp)} {shlex.quote(path)}"],
                      user=user, check=False)
        if proc.returncode == 0:
            return True
        digest, text = _read(g, user, path)
    g.exec(["rm", "-f", tmp], user=user, check=False)
    raise AsbxError(f"mcp servers: {path} kept changing while asbx merged into it; "
                    "re-run once the harness is idle")


def sync(g: Guest, guest_user: str, servers: dict[str, dict[str, str]]) -> list[str]:
    """Applies `servers` to every target file. Returns the paths it wrote."""
    home = f"/home/{guest_user}"
    state_path = f"{home}/{STATE_PATH}"
    previous = _read_state(g, guest_user, state_path)
    if not servers and not previous:
        return []

    uid = g.uid_of(guest_user)
    written: list[str] = []
    skipped = False
    for harness, rel in TARGETS:
        path = f"{home}/{rel}"
        result = _apply(g, guest_user, uid, path, servers, previous)
        if result is None:
            ui.warn(f"mcp servers: {path} is not a JSON object; {harness} left unchanged")
            skipped = True
        elif result:
            written.append(path)

    # A skipped file may still hold servers dropped from the declaration, so
    # keep tracking them until a sync gets to remove them.
    managed = sorted(set(servers) | (set(previous) if skipped else set()))
    if managed != sorted(previous):
        state = json.dumps({"version": STATE_VERSION, "servers": managed}) + "\n"
        g.exec(["mkdir", "-p", posixpath.dirname(state_path)], user=guest_user)
        g.push_text(state_path, state, mode="0644", uid=uid, gid=uid)
    return written
