#!/usr/bin/env python3
"""
Session Stats Plugin — Stats Display
Shows agent/skill invocation stats for the current (or specified) session.

Usage:
  session-stats.py                    Stats for the most recent session
  session-stats.py --session abc123   Stats for a specific session (partial match)
  session-stats.py --compact          Compact one-line output (for status line)
  session-stats.py --json             JSON output (for skill rendering)
"""

import argparse
import json
import os
import sys
from collections import Counter
from datetime import datetime, timezone

# Use plugin data dir if available, fallback to ~/.claude/logs
DATA_DIR = os.environ.get("CLAUDE_PLUGIN_DATA", os.path.expanduser("~/.claude/logs"))
LOG_FILE = os.path.join(DATA_DIR, "session-activity.jsonl")


def read_entries() -> list[dict]:
    if not os.path.exists(LOG_FILE):
        return []
    entries = []
    with open(LOG_FILE) as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                entries.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    return entries


def get_current_session_id(entries: list[dict]) -> str:
    for entry in reversed(entries):
        if entry.get("event") == "SessionStart":
            return entry.get("session_id", "")
    return entries[-1].get("session_id", "") if entries else ""


def filter_session(entries: list[dict], session_id: str) -> list[dict]:
    return [e for e in entries if session_id in e.get("session_id", "")]


def time_ago(ts_str: str) -> str:
    try:
        ts = datetime.fromisoformat(ts_str.replace("Z", "+00:00"))
        delta = datetime.now(timezone.utc) - ts
        secs = int(delta.total_seconds())
        if secs < 60:
            return f"{secs}s ago"
        elif secs < 3600:
            return f"{secs // 60}m ago"
        elif secs < 86400:
            return f"{secs // 3600}h ago"
        else:
            return f"{secs // 86400}d ago"
    except (ValueError, TypeError):
        return ""


def format_duration(start_ts: str, end_ts: str) -> str:
    try:
        start = datetime.fromisoformat(start_ts.replace("Z", "+00:00"))
        end = datetime.fromisoformat(end_ts.replace("Z", "+00:00"))
        delta = end - start
        secs = int(delta.total_seconds())
        if secs < 60:
            return f"{secs}s"
        elif secs < 3600:
            m, s = divmod(secs, 60)
            return f"{m}m {s}s"
        else:
            h, remainder = divmod(secs, 3600)
            m, _ = divmod(remainder, 60)
            return f"{h}h {m}m"
    except (ValueError, TypeError):
        return ""


def compact_output(entries: list[dict], session_id: str):
    session_entries = filter_session(entries, session_id)
    agents = Counter()
    skills = Counter()
    for e in session_entries:
        event = e.get("event", "")
        if event == "SubagentStart":
            agents[e.get("agent_type", "unknown")] += 1
        elif event == "PreToolUse" and e.get("tool_name") == "Skill":
            skills[e.get("skill_name", "unknown")] += 1

    parts = []
    total_agents = sum(agents.values())
    total_skills = sum(skills.values())
    if total_agents:
        top_agent = agents.most_common(1)[0][0] if agents else ""
        parts.append(f"agents:{total_agents}")
        if top_agent:
            parts.append(f"top:{top_agent}")
    if total_skills:
        parts.append(f"skills:{total_skills}")
    tasks_done = sum(1 for e in session_entries if e.get("event") == "TaskCompleted")
    if tasks_done:
        parts.append(f"tasks:{tasks_done}")
    print(" | ".join(parts) if parts else "no activity")


def json_output(entries: list[dict], session_id: str):
    session_entries = filter_session(entries, session_id)
    agents = Counter()
    skills = Counter()
    timeline = []

    # Get session start time
    session_start = next(
        (e for e in session_entries if e.get("event") == "SessionStart"), None
    )
    start_ts = session_start.get("timestamp", "") if session_start else ""
    last_ts = session_entries[-1].get("timestamp", "") if session_entries else ""
    duration = format_duration(start_ts, last_ts) if start_ts and last_ts else ""

    for e in session_entries:
        event = e.get("event", "")
        ts = e.get("timestamp", "")
        if event == "SubagentStart":
            agent_type = e.get("agent_type", "unknown")
            agents[agent_type] += 1
            timeline.append({"ts": ts, "type": "agent", "name": agent_type})
        elif event == "PreToolUse" and e.get("tool_name") == "Skill":
            skill_name = e.get("skill_name", "unknown")
            skills[skill_name] += 1
            timeline.append({"ts": ts, "type": "skill", "name": skill_name})
        elif event == "TaskCompleted":
            timeline.append({"ts": ts, "type": "task", "name": e.get("task_subject", "")})

    result = {
        "session_id": session_id,
        "duration": duration,
        "agents": dict(agents.most_common()),
        "skills": dict(skills.most_common()),
        "total_agents": sum(agents.values()),
        "total_skills": sum(skills.values()),
        "total_tasks": sum(1 for e in session_entries if e.get("event") == "TaskCompleted"),
        "timeline": timeline,
    }
    print(json.dumps(result, indent=2))


def main():
    parser = argparse.ArgumentParser(description="Session Stats Plugin")
    parser.add_argument("--session", "-s", default="", help="Session ID (partial match)")
    parser.add_argument("--compact", "-c", action="store_true", help="Compact one-line output")
    parser.add_argument("--json", "-j", action="store_true", help="JSON output")

    args = parser.parse_args()

    entries = read_entries()
    if not entries:
        if args.json:
            print("{}")
        elif args.compact:
            print("no data")
        else:
            print("No activity log found.")
        return

    session_id = args.session if args.session else get_current_session_id(entries)

    if args.compact:
        compact_output(entries, session_id)
    elif args.json:
        json_output(entries, session_id)
    else:
        json_output(entries, session_id)  # Default to JSON for skill rendering


if __name__ == "__main__":
    main()
