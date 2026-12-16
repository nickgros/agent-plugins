#!/bin/bash
# Runs in the guest as `agent` on every provision; must stay idempotent.
set -euo pipefail

# The asbx test suite (sandbox/tests) needs pytest and PyYAML. The image's apt
# lists are as old as the image, and Debian drops superseded .debs, so refresh
# them before installing; skip both once the modules import.
if ! python3 -c 'import pytest, yaml' 2>/dev/null; then
  sudo apt-get update -qq
  sudo apt-get install -y -qq python3-pytest python3-yaml >/dev/null
fi

# Fresh-machine check: install from the clean checkout. A failure here fails
# the provision, which is the point.
/workspace/agent-plugins/install.sh
