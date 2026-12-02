# Configuration: `config.yaml`

`~/.config/agent-sandbox/config.yaml` is the host-wide configuration. Set
`ASBX_CONFIG_DIR` to use another directory. `asbx init` writes every default
into it.

Merge rules:

- **Unknown keys:** a hard error naming the key.
- **Mappings:** merged key by key over the built-in defaults.
- **Lists:** replace the default list entirely.

Because `init` writes every default, a default list added in a newer `asbx`
does not reach an existing `config.yaml`. Add the new entries yourself.
`network.block_cidrs` is an example.

| Key                         | Default                                     | Meaning                                                                                                     |
| --------------------------- | ------------------------------------------- | ----------------------------------------------------------------------------------------------------------- |
| `backend`                   | `auto`                                      | VM service: `incus`, `tart`, or `auto` (Tart on macOS, Incus on Linux) ([ADR 0006](adr/0006-one-backend-per-host-os.md)) |
| `guest_user`                | `agent`                                     | Guest account. Used in `/home/<guest_user>` paths and the SSH `User`. Baked in at `build-base`.             |
| `instance_prefix`           | `sandbox-`                                  | Instance name is `<prefix><manifest name>`                                                                  |
| `image_alias`               | `agent-sandbox-base`                        | Incus: rolling alias `build-base` publishes and `up` creates from. Tart: name of the base VM.               |
| `base_image_source`         | `images:debian/13/cloud`                    | Incus image `build-base` starts from                                                                        |
| `tart.base_image_source`    | `ghcr.io/cirruslabs/debian:trixie`          | Tart image `build-base` starts from                                                                         |
| `tart.softnet_dir`          | `/usr/local/libexec/asbx`                   | Root-owned directory holding the setuid `softnet` ([host setup](host-setup.md#softnet))                    |
| `shell`                     | `bash`                                      | Guest login shell for every sandbox: `bash` or `zsh`. See [zsh](#zsh-shell).                                |
| `network.name`              | `incusbr0`                                  | Incus only. Bridge the sandboxes attach to                                                                  |
| `network.acl`               | `asbx-egress`                               | Incus only. Name of the egress ACL                                                                          |
| `network.dns_domain`        | `incus`                                     | Incus only. Bridge `dns.domain`. SSH `HostName` is `<instance>.<dns_domain>`.                               |
| `network.block_cidrs`       | RFC1918, link-local, `100.64.0.0/10`, ULA   | Egress drop list, both backends ([security](security.md#network-egress)). Tart uses only the IPv4 entries; it drops all IPv6. |
| `network.ingress.interfaces` | `[]`                                     | Incus only. Adopted ingress interfaces you run, e.g. `[tailscale0]`. Kernel WireGuard or `tun` only ([security](security.md#network-ingress)). |
| `network.ingress.wireguard.enabled` | `false`                           | Incus only. Add the asbx-managed WireGuard interface to ingress. The other `network.ingress.wireguard.*` keys are Incus-only too. |
| `network.ingress.wireguard.interface` | `asbx0`                         | Managed WireGuard interface name; `wg-quick@<interface>`                                                    |
| `network.ingress.wireguard.address` | `10.99.0.1/24`                    | Host's tunnel address. Client addresses are `/32`s inside it.                                               |
| `network.ingress.wireguard.listen_port` | `51820`                       | UDP port the host listens on                                                                                |
| `network.ingress.wireguard.endpoint` | `""`                             | `host:port` clients dial. Required for `client-config`; never autodetected.                                 |
| `network.ingress.wireguard.clients` | `{}`                              | `name: {public_key, address}`, e.g. `laptop: {public_key: "<base64>", address: 10.99.0.2}`. Remove an entry and re-run `asbx ingress setup` to revoke. |
| `ssh.key`                   | `~/.config/agent-sandbox/id_ed25519`        | Key used from the host to the guests                                                                        |
| `ssh.config_dir`            | `~/.ssh/agent-sandbox.d`                    | Generated per-instance SSH configs                                                                          |
| `ssh.known_hosts`           | `~/.config/agent-sandbox/known_hosts`       | Dedicated known-hosts file. `rm` and `up` purge the instance's entry.                                       |
| `ssh.extra_pubkeys`         | `[]`                                        | Additional `authorized_keys` lines for the guest user ([connecting](connecting.md#from-another-machine))    |
| `defaults.resources`        | `cpu: 4`, `memory: 8GiB`, `disk: 30GiB`     | Per-sandbox limits, overridable per manifest. `disk` also sizes the base image build.                       |
| `defaults.auth`             | `[github-gh, aws-creds]`                    | Auth providers. A manifest's `auth` replaces this list.                                                     |
| `defaults.mounts`           | `~/.agents/skills` read-only                | Mounts for every sandbox. A manifest entry with the same `guest` path replaces one.                         |
| `defaults.copy_binaries`    | `[]`                                        | Host binaries `build-base` copies into the guest user's `~/.local/bin`. Missing and non-ELF (e.g. macOS) ones are skipped with a warning. omp is installed in the image, not copied. |
| `defaults.env`              | `{}`                                        | Guest environment for every sandbox                                                                         |
| `defaults.git.name`/`email` | empty                                       | Guest git identity. Empty means the host's `git config user.name`/`user.email`.                             |
| `defaults.tools`            | `{}`                                        | mise tool to version for every sandbox, e.g. `maven: "3.9"`. A manifest's `tools` wins per tool ([manifest](manifest.md#tools)). |
| `defaults.remotes`          | `{}`                                        | Extra git remotes for every repo ([manifest](manifest.md))                                                  |
| `aws.profiles`              | `[sage-bedrock]`                            | Host AWS profiles whose short-lived credentials `aws-creds` pushes into sandboxes. A manifest's `aws_profiles` adds to it. |
| `harness_env`               | Bedrock settings for Claude Code            | Guest environment for the harness CLIs. Also written to `~/.claude/settings.json`.                          |
| `claude.settings`           | `{}`                                        | Claude Code settings for every sandbox, e.g. `attribution: {commit: "", pr: ""}` ([below](#claude-code-settings)). A manifest's `claude_settings` merges over it. |
| `mcp_servers`               | `{}`                                        | Remote MCP servers for Claude Code and omp in every sandbox, `name: {url, type}` ([below](#mcp-servers)). A manifest's `mcp_servers` adds to it. |
| `harness_settings.sync`     | `[omp]`                                     | Host harness files pushed into every sandbox on `up` and `asbx settings-sync`. Built-in item names or `{host, guest}` entries; credential items are rejected here. |
| `harness_settings.credentials` | `[]`                                     | Opt-in credential items (`omp-env`, `omp-secrets`) or `{host, guest}` entries, pushed as mode 0600. A manifest's `harness_credentials` adds to it. |

Guest environment precedence, lowest to highest: `harness_env`,
`defaults.env`, then the manifest's `env`. The result is written to
`/etc/profile.d/asbx-env.sh`.

## Claude Code settings

asbx owns the guest's `~/.claude/settings.json` and rewrites it on every
`asbx up` and `asbx settings-sync`: `claude.settings`, then the manifest's `claude_settings` merged
over it, plus an `env` block holding `harness_env` and the manifest's `env`.
Mappings merge key by key; any other value, lists included, is replaced. An
`env` key in either is rejected, so the guest env has one source. Nothing is
copied from the host's `~/.claude`, whose hooks and status line usually run
host-only scripts.

```yaml
claude:
  settings:
    attribution: { commit: "", pr: "" }   # no Co-Authored-By or PR footer
```

## MCP servers

`mcp_servers` declares remote MCP servers by URL; `type` is `http` (the
default) or `sse`. URLs must be `https://`; plain `http://` is accepted only
for `localhost`, `127.0.0.1` and `[::1]`, since the harness sends its token
on every request. The servers from `config.yaml` and the manifest's are
merged, a manifest entry replacing one of the same name, so a server can be
given to one sandbox only:

```yaml
# sandbox-projects/synapse.yaml
mcp_servers:
  atlassian: { url: "https://mcp.atlassian.com/v2/mcp?tools=all" }
  figma: { url: "https://mcp.figma.com/mcp" }
```

On every `asbx up` and `asbx settings-sync`, asbx adds them to `mcpServers`
in the guest's `~/.claude.json` (Claude Code) and `~/.omp/agent/mcp.json`
(omp). Both files are also written by their harness, so they are merged,
not replaced: asbx sets `type` and `url` on the servers it manages, keeps
their other keys (omp's sign-in binding, for one) while the URL is
unchanged, removes servers it added that are no longer declared, and leaves
every other server and setting alone. Changing a server's URL drops the
keys asbx doesn't set, so you sign in to the new server again. A sandbox with no servers declared is not touched. Other harnesses
(Codex, Gemini, opencode) are not configured.

Only remote servers can be declared, and asbx carries no credentials for
them. Sign in once per harness inside the sandbox: `/mcp` in Claude Code or
omp. The tokens stay in the guest, survive `asbx up` and are lost on
`asbx rebuild` or `rm`. The sign-in redirects your browser to a `localhost`
port the harness listens on in the guest; VS Code Remote forwards it on its
own, plain `ssh` needs `-L <port>:localhost:<port>`. A harness that is
running when the servers change picks them up when it restarts. Claude Code
rewrites `~/.claude.json` while it runs, so asbx replaces the file only if it
is unchanged since asbx read it, and merges again otherwise; after a few
tries it gives up with a warning. Re-run `asbx settings-sync` once Claude
Code is idle.

The `omp-mcp` credential item, which copied the host's whole `mcp.json`, has
been removed: its OAuth bindings point at the host's `agent.db`, so they
never worked in a guest. A config or manifest that still lists it fails
with a pointer here.

## zsh shell

`shell: zsh` makes zsh the guest user's login shell on the next `asbx up`.
`asbx shell` and `asbx ssh` then open zsh; `asbx shell --root` stays bash.
`up` installs zsh if the image predates it and rewrites `/etc/zsh/zprofile` so
zsh login shells load `/etc/profile.d/asbx-env.sh` and activate mise.

Every file under `~/.config/agent-sandbox/zsh/` (`$ASBX_CONFIG_DIR/zsh/`) is
pushed to the same relative path under the guest home on `asbx up` and
`asbx settings-sync`: `zsh/.zshrc` becomes `~/.zshrc`,
`zsh/.config/starship.toml` becomes `~/.config/starship.toml`. The host dir is
authoritative; a file removed from it is pruned from the guest on the next
sync. asbx installs no zsh framework: bootstrap one from your `.zshrc`. With no
`.zshrc` pushed, the guest gets an empty one so zsh skips its first-run wizard.

Switching back to `shell: bash` and running `asbx up` restores `/bin/bash`
and prunes the pushed files. Provision hooks, repo `setup` and auth commands
keep running under `bash -l`.
