#!/bin/bash
# Routes stdin (JSON from Claude Code hooks) to the Python event logger.
exec python3 "${CLAUDE_PLUGIN_ROOT}/scripts/event-logger.py"
