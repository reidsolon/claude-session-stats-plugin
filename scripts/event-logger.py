#!/usr/bin/env python3
"""
Session Stats Plugin — Event Logger
Receives JSON event data via stdin from Claude Code hooks.
Logs structured entries to the plugin's persistent data directory.
"""

import json
import os
import sys
from datetime import datetime, timezone

# Use plugin data dir if available, fallback to ~/.claude/logs
DATA_DIR = os.environ.get("CLAUDE_PLUGIN_DATA", os.path.expanduser("~/.claude/logs"))
LOG_FILE = os.path.join(DATA_DIR, "session-activity.jsonl")


def main():
    os.makedirs(os.path.dirname(LOG_FILE), exist_ok=True)

    raw = sys.stdin.read().strip()
    if not raw:
        return

    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        return

    ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    event = data.get("hook_event_name", "unknown")

    entry = {
        "timestamp": ts,
        "event": event,
        "session_id": data.get("session_id", ""),
        "cwd": data.get("cwd", ""),
    }

    if event == "SessionStart":
        entry["source"] = data.get("source", "")
        entry["model"] = data.get("model", "")
        agent_type = data.get("agent_type")
        if agent_type:
            entry["agent_type"] = agent_type

    elif event == "PreToolUse":
        tool_name = data.get("tool_name", "")
        entry["tool_name"] = tool_name
        tool_input = data.get("tool_input", {})
        if tool_name == "Skill":
            entry["skill_name"] = tool_input.get("skill", tool_input.get("skill_name", ""))
            args = tool_input.get("args", "")
            if args:
                entry["skill_args"] = args
        elif tool_name == "Agent":
            entry["agent_type"] = tool_input.get("subagent_type", "")
            entry["agent_description"] = tool_input.get("description", "")

    elif event == "SubagentStart":
        entry["agent_id"] = data.get("agent_id", "")
        entry["agent_type"] = data.get("agent_type", "")

    elif event == "SubagentStop":
        entry["agent_id"] = data.get("agent_id", "")
        entry["agent_type"] = data.get("agent_type", "")
        entry["transcript_path"] = data.get("agent_transcript_path", "")

    elif event == "TaskCompleted":
        entry["task_id"] = data.get("task_id", "")
        entry["task_subject"] = data.get("task_subject", "")
        desc = data.get("task_description")
        if desc:
            entry["task_description"] = desc
        teammate = data.get("teammate_name")
        if teammate:
            entry["teammate_name"] = teammate

    elif event == "Stop":
        entry["stop_hook_active"] = data.get("stop_hook_active", False)

    elif event == "SessionEnd":
        entry["reason"] = data.get("reason", "")

    with open(LOG_FILE, "a") as f:
        f.write(json.dumps(entry) + "\n")


if __name__ == "__main__":
    main()
