#!/bin/sh
# One checkable entry point for the plugin's commands and agents: runs the
# bundled serve.py with the given arguments. Pre-approved allowed-tools
# patterns point here (a shell script the directory's scanner can read)
# rather than at serve.py itself.
ROOT="${CLAUDE_PLUGIN_ROOT:-$(cd "$(dirname "$0")/.." && pwd)}"
exec python3 "$ROOT/serve.py" "$@"
