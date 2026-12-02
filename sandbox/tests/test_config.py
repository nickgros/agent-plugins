from __future__ import annotations

import copy

import pytest

from asbxlib import config
from asbxlib.errors import AsbxError


def test_deep_merge_unknown_nested_key_named_with_full_dotted_path():
    with pytest.raises(AsbxError, match=r"unknown key 'network\.bogus'"):
        config.deep_merge(config.DEFAULT_CONFIG, {"network": {"bogus": True}})


def test_deep_merge_nested_override_keeps_siblings_and_leaves_base_untouched():
    base = {"network": {"name": "incusbr0", "acl": "asbx-egress"}, "guest_user": "agent"}
    merged = config.deep_merge(base, {"network": {"name": "br1"}})
    assert merged["network"] == {"name": "br1", "acl": "asbx-egress"}
    assert merged["guest_user"] == "agent"
    assert base["network"] == {"name": "incusbr0", "acl": "asbx-egress"}


def test_deep_merge_accepts_arbitrary_keys_in_open_maps():
    merged = config.deep_merge(config.DEFAULT_CONFIG, {
        "defaults": {"env": {"FOO": "1"}, "remotes": {"upstream": "git@x:y.git"}},
        "harness_env": {"EXTRA": "2"},
    })
    assert merged["defaults"]["env"] == {"FOO": "1"}
    assert merged["defaults"]["remotes"] == {"upstream": "git@x:y.git"}
    assert merged["harness_env"]["EXTRA"] == "2"
    assert merged["harness_env"]["AWS_REGION"] == "us-east-1"   # defaults kept


def test_deep_merge_still_rejects_unknown_keys_beside_open_maps():
    with pytest.raises(AsbxError, match="defaults.bogus"):
        config.deep_merge(config.DEFAULT_CONFIG, {"defaults": {"bogus": 1}})


def test_normalize_env_stringifies_scalars_yaml_style():
    out = config.normalize_env({"A": 1, "B": True, "C": False, "D": "x", "E": 1.5}, "env")
    assert out == {"A": "1", "B": "true", "C": "false", "D": "x", "E": "1.5"}


def test_normalize_env_rejects_non_scalar_values_naming_the_key():
    with pytest.raises(AsbxError, match="env.BAD"):
        config.normalize_env({"BAD": ["a"]}, "env")


def test_deep_merge_rejects_removed_aws_profile_key():
    with pytest.raises(AsbxError, match=r"unknown key 'aws\.profile'"):
        config.deep_merge(config.DEFAULT_CONFIG, {"aws": {"profile": "x"}})


# ---------------------------------------------------------------------------
# validate_harness_list
# ---------------------------------------------------------------------------

def test_harness_credential_item_in_sync_rejected():
    with pytest.raises(AsbxError, match="'omp-env' carries credentials"):
        config.validate_harness_list(["omp-env"], "harness_settings.sync", credentials=False)


def test_removed_harness_item_points_at_its_replacement():
    with pytest.raises(AsbxError, match="'omp-mcp' was removed; declare remote servers under mcp_servers"):
        config.validate_harness_list(["omp-mcp"], "harness_credentials", credentials=True)


def test_harness_plain_item_in_credentials_rejected():
    with pytest.raises(AsbxError, match="'omp' holds no credentials"):
        config.validate_harness_list(["omp"], "harness_settings.credentials", credentials=True)


def test_harness_unknown_item_rejected():
    with pytest.raises(AsbxError, match="unknown harness item 'nope'"):
        config.validate_harness_list(["nope"], "w", credentials=False)


@pytest.mark.parametrize("value,message", [
    ("omp", "must be a list"),
    ([1], "must be a list"),
    ([{"guest": "~/a"}], "'host' is required"),
    ([{"host": "~/a", "extra": 1}], "unknown key 'extra'"),
    ([{"host": "a"}], "must start with ~/ or /"),
])
def test_harness_malformed_lists_rejected(value, message):
    with pytest.raises(AsbxError, match=message):
        config.validate_harness_list(value, "w", credentials=False)


def test_harness_inline_host_outside_home_requires_guest():
    with pytest.raises(AsbxError, match="guest is required when host is not under ~"):
        config.validate_harness_list([{"host": "/etc/x"}], "w", credentials=False)


@pytest.mark.parametrize("guest,message", [
    ("~/../b", "must not contain '..'"),
    ("~/a/../b", "must not contain '..'"),
    ("/abs", "must start with ~/"),
    ("b", "must start with ~/"),
    ("~/", "not ~ itself"),
    ("~/.", "not ~ itself"),
])
def test_harness_inline_guest_must_stay_under_home(guest, message):
    with pytest.raises(AsbxError, match=message):
        config.validate_harness_list([{"host": "~/a", "guest": guest}], "w", credentials=False)


def test_harness_inline_guest_is_normalized_so_prune_paths_match():
    out = config.validate_harness_list([{"host": "~/a", "guest": "~//x/./y//z"}], "w", credentials=False)

    assert out == [{"host": "~/a", "guest": "~/x/y/z"}]


def test_harness_inline_guest_defaults_to_host():
    assert config.validate_harness_list([{"host": "~/a"}, "omp"], "w", credentials=False) == [
        {"host": "~/a", "guest": "~/a"}, "omp"]


def test_load_config_rejects_credential_item_in_sync(tmp_path, monkeypatch):
    monkeypatch.setenv(config.CONFIG_DIR_ENV, str(tmp_path))
    (tmp_path / "config.yaml").write_text("harness_settings:\n  sync: [omp-env]\n")

    with pytest.raises(AsbxError, match="harness_settings.sync: 'omp-env' carries credentials"):
        config.load_config()


def test_load_config_rejects_unknown_shell(tmp_path, monkeypatch):
    monkeypatch.setenv(config.CONFIG_DIR_ENV, str(tmp_path))
    (tmp_path / "config.yaml").write_text("shell: fish\n")

    with pytest.raises(AsbxError, match="'shell' must be one of: bash, zsh"):
        config.load_config()


def test_load_config_rejects_unknown_backend(tmp_path, monkeypatch):
    monkeypatch.setenv(config.CONFIG_DIR_ENV, str(tmp_path))
    (tmp_path / "config.yaml").write_text("backend: docker\n")

    with pytest.raises(AsbxError, match="'backend' must be one of: auto, incus, tart"):
        config.load_config()


def test_load_config_accepts_default_tools_and_stringifies_versions(tmp_path, monkeypatch):
    monkeypatch.setenv(config.CONFIG_DIR_ENV, str(tmp_path))
    (tmp_path / "config.yaml").write_text("defaults:\n  tools:\n    maven: '3.9'\n    java: 21\n")

    assert config.load_config()["defaults"]["tools"] == {"maven": "3.9", "java": "21"}


def test_normalize_tools_keeps_ints_and_strings_exactly():
    assert config.normalize_tools({"java": 21, "python": "3.10", "n:p": "latest"}, "tools") == {
        "java": "21", "python": "3.10", "n:p": "latest"}


@pytest.mark.parametrize("tools, match", [
    ({"python": 3.1}, "tools.python: quote the version"),
    ({"java": True}, "tools.java"),
    ({"maven": ""}, "tools.maven"),
    ({"maven": "  "}, "tools.maven"),
    ({"maven": ["3.9"]}, "tools.maven"),
    ({"": "1"}, "tool names"),
    ({1: "1"}, "tool names"),
    (["maven"], "mapping"),
])
def test_normalize_tools_rejects_what_would_silently_corrupt_or_fail_later(tools, match):
    with pytest.raises(AsbxError, match=match):
        config.normalize_tools(tools, "tools")


def test_load_config_rejects_non_mapping_default_tools(tmp_path, monkeypatch):
    monkeypatch.setenv(config.CONFIG_DIR_ENV, str(tmp_path))
    (tmp_path / "config.yaml").write_text("defaults:\n  tools: [maven]\n")

    with pytest.raises(AsbxError):
        config.load_config()


def test_load_config_defaults_shell_to_bash(tmp_path, monkeypatch):
    monkeypatch.setenv(config.CONFIG_DIR_ENV, str(tmp_path))
    (tmp_path / "config.yaml").write_text("guest_user: agent\n")

    assert config.load_config()["shell"] == "bash"


VALID_KEY = "Y2xpZW50IGtleSBmb3IgYXNieCB0ZXN0cyAzMiBieXQ="


def _ingress(**wireguard):
    ingress = copy.deepcopy(config.DEFAULT_CONFIG["network"]["ingress"])
    ingress["wireguard"].update(wireguard)
    return ingress


def test_validate_ingress_normalizes_clients_and_leaves_its_input_untouched():
    raw = _ingress(clients={"laptop": {"public_key": VALID_KEY, "address": "10.99.0.2"}})
    raw["interfaces"] = ["tailscale0", "tailscale0"]
    before = copy.deepcopy(raw)

    out = config.validate_ingress(raw)

    assert out["interfaces"] == ["tailscale0"]
    assert out["wireguard"]["clients"] == {"laptop": {"public_key": VALID_KEY, "address": "10.99.0.2"}}
    assert raw == before


@pytest.mark.parametrize("wireguard, match", [
    ({"clients": {"l": {"public_key": "not-a-key", "address": "10.99.0.2"}}}, "public_key"),
    ({"clients": {"l": {"public_key": VALID_KEY, "address": "10.98.0.2"}}}, "inside 10.99.0.0/24"),
    ({"clients": {"l": {"public_key": VALID_KEY, "address": "10.99.0.1"}}}, "already used"),
    ({"clients": {"a": {"public_key": VALID_KEY, "address": "10.99.0.2"},
                  "b": {"public_key": VALID_KEY, "address": "10.99.0.3"}}}, "already used by another client"),
    ({"clients": {"l": {"public_key": VALID_KEY}}}, "exactly 'public_key' and 'address'"),
    ({"address": "10.99.0.0/24"}, "host address"),
    ({"listen_port": 0}, "listen_port"),
    ({"interface": "a name with spaces"}, "wireguard.interface"),
])
def test_validate_ingress_rejects(wireguard, match):
    with pytest.raises(AsbxError, match=match):
        config.validate_ingress(_ingress(**wireguard))


def test_validate_ingress_rejects_interface_names_that_could_escape_the_ruleset():
    raw = _ingress()
    raw["interfaces"] = ['wg0" accept']
    with pytest.raises(AsbxError, match="interfaces"):
        config.validate_ingress(raw)


def test_set_config_value_writes_the_override_and_keeps_others(tmp_path, monkeypatch):
    monkeypatch.setenv(config.CONFIG_DIR_ENV, str(tmp_path))
    (tmp_path / "config.yaml").write_text("guest_user: dev\n")

    config.set_config_value(("network", "ingress", "interfaces"), ["tailscale0"])

    loaded = config.load_config()
    assert loaded["guest_user"] == "dev"
    assert loaded["network"]["ingress"]["interfaces"] == ["tailscale0"]
    assert loaded["network"]["name"] == "incusbr0"


def test_set_config_value_refuses_to_drop_comments(tmp_path, monkeypatch):
    monkeypatch.setenv(config.CONFIG_DIR_ENV, str(tmp_path))
    original = "# my notes\nguest_user: dev\n"
    (tmp_path / "config.yaml").write_text(original)

    with pytest.raises(AsbxError, match="interfaces:\n    - tailscale0"):
        config.set_config_value(("network", "ingress", "interfaces"), ["tailscale0"])
    assert (tmp_path / "config.yaml").read_text() == original


# ---------------------------------------------------------------------------
# claude.settings and mcp_servers
# ---------------------------------------------------------------------------

def test_load_config_reads_claude_settings_and_mcp_servers(tmp_path, monkeypatch):
    monkeypatch.setenv(config.CONFIG_DIR_ENV, str(tmp_path))
    (tmp_path / "config.yaml").write_text(
        "claude:\n  settings:\n    attribution: {commit: '', pr: ''}\n"
        "mcp_servers:\n  jira: {url: 'https://mcp.atlassian.com/v1/sse', type: sse}\n"
        "  figma: {url: 'https://mcp.figma.com/mcp'}\n")

    cfg = config.load_config()

    assert cfg["claude"]["settings"] == {"attribution": {"commit": "", "pr": ""}}
    assert cfg["mcp_servers"] == {
        "jira": {"type": "sse", "url": "https://mcp.atlassian.com/v1/sse"},
        "figma": {"type": "http", "url": "https://mcp.figma.com/mcp"},
    }


def test_load_config_defaults_leave_claude_and_mcp_empty(tmp_path, monkeypatch):
    monkeypatch.setenv(config.CONFIG_DIR_ENV, str(tmp_path))
    (tmp_path / "config.yaml").write_text("{}\n")

    cfg = config.load_config()

    assert cfg["claude"]["settings"] == {} and cfg["mcp_servers"] == {}


def test_claude_settings_reject_env():
    with pytest.raises(AsbxError, match="claude.settings: set Claude's env with harness_env"):
        config.validate_claude_settings({"env": {"A": "1"}}, "claude.settings")


@pytest.mark.parametrize("value", [["x"], {1: "x"}])
def test_claude_settings_must_be_a_mapping_with_string_keys(value):
    with pytest.raises(AsbxError, match="must be a mapping"):
        config.validate_claude_settings(value, "claude.settings")


def test_claude_settings_reject_values_json_cannot_hold():
    import datetime
    with pytest.raises(AsbxError, match="not representable as JSON .*quote the value"):
        config.validate_claude_settings({"when": datetime.date(2026, 1, 1)}, "claude.settings")


@pytest.mark.parametrize("url", ["http://localhost:3000/mcp", "http://127.0.0.1/mcp", "http://[::1]:8/mcp"])
def test_mcp_servers_allow_plain_http_on_loopback(url):
    assert config.validate_mcp_servers({"x": {"url": url}}, "mcp_servers")["x"]["url"] == url


def test_mcp_server_names_up_to_100_characters():
    assert list(config.validate_mcp_servers({"a" * 100: {"url": "https://x"}}, "mcp_servers")) == ["a" * 100]


def test_merge_settings_merges_mappings_and_replaces_everything_else():
    base = {"attribution": {"commit": "", "pr": ""}, "permissions": {"allow": ["a"]}, "model": "opus"}

    out = config.merge_settings(base, {"attribution": {"pr": "x"}, "permissions": {"allow": ["b"]}})

    assert out == {"attribution": {"commit": "", "pr": "x"}, "permissions": {"allow": ["b"]}, "model": "opus"}
    assert base["attribution"] == {"commit": "", "pr": ""}


@pytest.mark.parametrize("servers, message", [
    ([], "must be a mapping"),
    ({"bad name": {"url": "https://x"}}, "server name 'bad name'"),
    ({"x": "https://x"}, "x must be a mapping with a url"),
    ({"x": {}}, r"x\.url must be an https:// URL"),
    ({"x": {"url": "ftp://x"}}, r"x\.url must be an https:// URL"),
    ({"x": {"url": "http://mcp.example.com"}}, r"http:// only for localhost"),
    ({"x": {"url": "http://127.0.0.1.example.com"}}, r"http:// only for localhost"),
    ({"x": {"url": "https://"}}, r"x\.url must be an https:// URL"),
    ({"a" * 101: {"url": "https://x"}}, "server name"),
    ({"x": {"url": "https://x", "type": "stdio"}}, r"x\.type must be one of: http, sse"),
    ({"x": {"command": "npx"}}, "unknown key 'command'"),
])
def test_mcp_servers_validation(servers, message):
    with pytest.raises(AsbxError, match=message):
        config.validate_mcp_servers(servers, "mcp_servers")
