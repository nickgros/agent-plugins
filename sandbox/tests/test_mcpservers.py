"""Tests for asbxlib.mcpservers. incus is never run."""
from __future__ import annotations

import json
import os

import pytest

from asbxlib import harnesssync, manifest, mcpservers
from asbxlib.errors import AsbxError
from asbxlib.incusbackend import IncusGuest
from fake_incus import FakeIncus

CLAUDE = "/home/agent/.claude.json"
OMP = "/home/agent/.omp/agent/mcp.json"
STATE = "/home/agent/.asbx/mcp-servers.json"
JIRA = {"type": "http", "url": "https://mcp.atlassian.com/v2/mcp"}
FIGMA = {"type": "http", "url": "https://mcp.figma.com/mcp"}


def _guest_file(fake: FakeIncus, path: str, body: str) -> None:
    """Scripts the guest read of `path`: its sha256 line, then its content."""
    fake.stub(f"cat {path}", stdout=f"digest-of-{path}\n{body}")


def _written(fake: FakeIncus, path: str) -> dict:
    """The JSON asbx renamed into `path`, after checking it went through a tmp file."""
    tmp = path + mcpservers.TMP_SUFFIX
    assert any(c[0] == "exec" and f"mv -f {tmp} {path}" in c[-1] for c in fake.calls)
    return json.loads(fake.pushed[tmp])


def _sync(fake: FakeIncus, servers: dict) -> list[str]:
    return mcpservers.sync(IncusGuest(fake, "sandbox-a"), "agent", servers)


# ---------------------------------------------------------------------------
# merge
# ---------------------------------------------------------------------------

def test_merge_keeps_unrelated_state_and_servers():
    doc = {"numStartups": 3, "mcpServers": {"mine": {"type": "stdio", "command": "x"}}}

    out = mcpservers.merge(doc, {"jira": JIRA}, previous=[])

    assert out == {"numStartups": 3, "mcpServers": {"mine": {"type": "stdio", "command": "x"}, "jira": JIRA}}


def test_merge_keeps_keys_a_harness_added_to_a_managed_entry():
    auth = {"type": "oauth", "credentialId": "c1"}
    doc = {"mcpServers": {"jira": {"type": "sse", "url": JIRA["url"], "auth": auth}}}

    out = mcpservers.merge(doc, {"jira": JIRA}, previous=["jira"])

    assert out["mcpServers"]["jira"] == {**JIRA, "auth": auth}


def test_merge_drops_a_harness_binding_when_the_url_changes():
    doc = {"mcpServers": {"jira": {"type": "http", "url": "https://old", "auth": {"type": "oauth"}}}}

    out = mcpservers.merge(doc, {"jira": JIRA}, previous=["jira"])

    assert out["mcpServers"]["jira"] == JIRA


def test_merge_replaces_malformed_values():
    assert mcpservers.merge({"mcpServers": []}, {"jira": JIRA}, []) == {"mcpServers": {"jira": JIRA}}
    assert mcpservers.merge({"mcpServers": {"jira": "x"}}, {"jira": JIRA}, ["jira"]) == {"mcpServers": {"jira": JIRA}}


def test_merge_removes_only_previously_managed_servers_no_longer_declared():
    doc = {"mcpServers": {"jira": JIRA, "figma": FIGMA, "mine": {"url": "https://m"}}}

    out = mcpservers.merge(doc, {"jira": JIRA}, previous=["jira", "figma"])

    assert out["mcpServers"] == {"jira": JIRA, "mine": {"url": "https://m"}}


def test_merge_drops_the_key_when_no_servers_are_left():
    assert mcpservers.merge({"a": 1, "mcpServers": {"jira": JIRA}}, {}, previous=["jira"]) == {"a": 1}


# ---------------------------------------------------------------------------
# sync
# ---------------------------------------------------------------------------

def test_sync_with_nothing_declared_or_previously_synced_touches_nothing():
    fake = FakeIncus()

    assert _sync(fake, {}) == []
    assert fake.pushed == {}


def test_sync_creates_both_files_and_records_the_managed_names():
    fake = FakeIncus()

    assert _sync(fake, {"jira": JIRA, "figma": FIGMA}) == [CLAUDE, OMP]

    assert _written(fake, CLAUDE) == {"mcpServers": {"jira": JIRA, "figma": FIGMA}}
    assert _written(fake, OMP) == {"mcpServers": {"jira": JIRA, "figma": FIGMA}}
    assert json.loads(fake.pushed[STATE])["servers"] == ["figma", "jira"]
    assert all("--mode" in c and c[c.index("--mode") + 1] == "0600"
               for c in fake.calls if c[:2] == ["file", "push"] and mcpservers.TMP_SUFFIX in c[3])


def test_sync_merges_into_existing_claude_state():
    fake = FakeIncus()
    _guest_file(fake, CLAUDE, json.dumps({"hasCompletedOnboarding": True, "projects": {"/w": {}}}))

    _sync(fake, {"jira": JIRA})

    assert _written(fake, CLAUDE) == {"hasCompletedOnboarding": True, "projects": {"/w": {}},
                                      "mcpServers": {"jira": JIRA}}


def test_sync_leaves_an_unchanged_file_alone():
    fake = FakeIncus()
    _guest_file(fake, CLAUDE, json.dumps({"mcpServers": {"jira": JIRA}}))

    assert _sync(fake, {"jira": JIRA}) == [OMP]
    assert CLAUDE + mcpservers.TMP_SUFFIX not in fake.pushed


def test_sync_removes_servers_dropped_since_the_last_sync():
    fake = FakeIncus()
    _guest_file(fake, STATE, json.dumps({"version": 1, "servers": ["jira"]}))
    _guest_file(fake, OMP, json.dumps({"mcpServers": {"jira": JIRA}}))

    _sync(fake, {})

    assert _written(fake, OMP) == {}
    assert json.loads(fake.pushed[STATE])["servers"] == []


def test_sync_skips_a_file_that_is_not_json(capsys):
    fake = FakeIncus()
    _guest_file(fake, CLAUDE, "{not json")

    assert _sync(fake, {"jira": JIRA}) == [OMP]
    assert CLAUDE + mcpservers.TMP_SUFFIX not in fake.pushed
    assert f"{CLAUDE} is not a JSON object" in capsys.readouterr().err


def test_sync_raises_when_a_file_cannot_be_read():
    fake = FakeIncus()
    fake.stub(f"cat {CLAUDE}", rc=1, stderr="Permission denied")

    with pytest.raises(AsbxError, match="cannot read /home/agent/.claude.json: Permission denied"):
        _sync(fake, {"jira": JIRA})


def test_sync_does_not_rewrite_unchanged_state():
    fake = FakeIncus()
    _guest_file(fake, STATE, json.dumps({"version": 1, "servers": ["jira"]}))
    for path in (CLAUDE, OMP):
        _guest_file(fake, path, json.dumps({"mcpServers": {"jira": JIRA}}))

    assert _sync(fake, {"jira": JIRA}) == []
    assert fake.pushed == {}


def test_sync_ignores_a_corrupt_state_file():
    fake = FakeIncus()
    _guest_file(fake, STATE, "{bad")
    _guest_file(fake, OMP, json.dumps({"mcpServers": {"jira": JIRA}}))

    assert _sync(fake, {}) == []
    assert STATE not in fake.pushed


def test_sync_keeps_tracking_dropped_servers_while_a_target_is_skipped(capsys):
    fake = FakeIncus()
    _guest_file(fake, STATE, json.dumps({"version": 1, "servers": ["figma", "jira"]}))
    _guest_file(fake, CLAUDE, "{not json")
    _guest_file(fake, OMP, json.dumps({"mcpServers": {"jira": JIRA, "figma": FIGMA}}))

    _sync(fake, {"jira": JIRA})

    assert _written(fake, OMP) == {"mcpServers": {"jira": JIRA}}
    # figma may still be in ~/.claude.json, so the state keeps it for the next sync to remove.
    assert STATE not in fake.pushed


def test_sync_gives_up_when_the_file_keeps_changing_under_it():
    fake = FakeIncus()
    fake.stub(f"mv -f {CLAUDE}{mcpservers.TMP_SUFFIX}", rc=1)  # the re-check before the rename fails

    with pytest.raises(AsbxError, match="kept changing"):
        _sync(fake, {"jira": JIRA})

    renames = [c for c in fake.calls if c[0] == "exec" and f"mv -f {CLAUDE}" in c[-1]]
    assert len(renames) == mcpservers.WRITE_ATTEMPTS
    assert any(c[0] == "exec" and f"rm -f {CLAUDE}{mcpservers.TMP_SUFFIX}" in c[-1] for c in fake.calls)


def test_sync_renames_only_if_the_file_is_unchanged_since_the_read():
    fake = FakeIncus()
    _guest_file(fake, CLAUDE, json.dumps({"a": 1}))

    _sync(fake, {"jira": JIRA})

    rename = next(c[-1] for c in fake.calls if c[0] == "exec" and f"mv -f {CLAUDE}" in c[-1])
    assert rename.index(f"digest-of-{CLAUDE}") < rename.index("mv -f")


# ---------------------------------------------------------------------------
# harnesssync.sync_instance runs it after the file push
# ---------------------------------------------------------------------------

@pytest.fixture
def host_home(tmp_path, monkeypatch):
    home = tmp_path / "home"
    (home / ".omp" / "agent").mkdir(parents=True)
    (home / ".omp" / "agent" / "config.yml").write_text("x\n")
    monkeypatch.setenv("HOME", str(home))
    return home


def _manifest(**kw) -> manifest.Manifest:
    return manifest.Manifest(path="/x.yaml", name="a", instance="sandbox-a", **kw)


def test_sync_instance_recreates_the_omp_mcp_file_the_old_item_pushed(host_home, cfg, capsys):
    fake = FakeIncus()
    # The previous sync pushed ~/.omp/agent/mcp.json through the removed omp-mcp item.
    fake.stub("cat /home/agent/.asbx/harness-settings.json", stdout=json.dumps({"version": 1, "paths": [OMP]}))

    harnesssync.sync_instance(IncusGuest(fake, "sandbox-a"), cfg, _manifest(mcp_servers={"jira": JIRA}))

    execs = [c[-1] for c in fake.calls if c[0] == "exec"]
    prune = next(i for i, c in enumerate(execs) if "rm -f" in c and OMP in c)
    rename = next(i for i, c in enumerate(execs) if f"mv -f {OMP}{mcpservers.TMP_SUFFIX}" in c)
    assert prune < rename
    assert _written(fake, OMP) == {"mcpServers": {"jira": JIRA}}
    assert "mcp servers (1 declared, 2 files updated)" in capsys.readouterr().err


def test_sync_instance_without_servers_reports_no_mcp_line(host_home, cfg, capsys):
    harnesssync.sync_instance(IncusGuest(FakeIncus(), "sandbox-a"), cfg, _manifest())

    assert "mcp servers" not in capsys.readouterr().err


def test_sync_instance_writes_claude_settings_from_the_manifest(host_home, cfg):
    fake = FakeIncus()
    cfg["harness_env"] = {"FOO": "1"}
    m = _manifest(env={"BAR": "2"}, claude_settings={"attribution": {"commit": "", "pr": ""}})

    harnesssync.sync_instance(IncusGuest(fake, "sandbox-a"), cfg, m)

    assert json.loads(fake.pushed["/home/agent/.claude/settings.json"]) == {
        "attribution": {"commit": "", "pr": ""},
        "env": {"FOO": "1", "BAR": "2"},
    }


@pytest.mark.skipif(os.geteuid() == 0, reason="root reads any file")
def test_sync_instance_applies_servers_even_when_the_file_push_fails(host_home, cfg):
    (host_home / ".omp" / "agent" / "config.yml").chmod(0)
    fake = FakeIncus()

    with pytest.raises(AsbxError, match="cannot read .*config.yml"):
        harnesssync.sync_instance(IncusGuest(fake, "sandbox-a"), cfg, _manifest(mcp_servers={"jira": JIRA}))

    assert _written(fake, CLAUDE) == {"mcpServers": {"jira": JIRA}}
    assert "/home/agent/.claude/settings.json" in fake.pushed
