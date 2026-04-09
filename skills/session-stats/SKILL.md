---
name: session-stats
description: "Show agent and skill invocation stats for the current session. Use when the user asks about session activity, agent usage, skill usage, or types /session-stats."
allowed-tools:
  - Bash
---

# Session Stats

Show agent/skill invocation statistics for the current Claude Code session.

## Instructions

1. Run the session stats script with `--json` to get structured data:

```bash
python3 "${CLAUDE_PLUGIN_ROOT:-$HOME/.claude/plugins/cache/session-stats}/scripts/session-stats.py" --json
```

If `CLAUDE_PLUGIN_ROOT` is not set, try:

```bash
python3 "$HOME/.claude/scripts/session-stats.py" --json
```

2. Parse the JSON result and render it as a dashboard using the template below.

### Options

If the user asks for a specific session:
- Add `--session <id>` for a specific session (partial ID match)

## Display Template

Render as a compact code block dashboard. Use Unicode bar characters to visualize counts.
Calculate the bar width proportionally — the highest count gets the longest bar (up to ~15 chars), others scale relative to it. Use `━` for bars.

**IMPORTANT:** Output the entire dashboard inside a single fenced code block so it renders as a monospace panel, similar to `/stats`. Do NOT use markdown tables or headings — use plain text formatting inside the code block.

```
╭─ Session Stats ──────────────────────────────────────╮
│                                                      │
│  Session   {first 8 chars of session_id}             │
│  Duration  {duration field from JSON}                │
│  Activity  {total_agents} agents · {total_skills} skills · {total_tasks} tasks │
│                                                      │
│  AGENTS                                              │
│  {name}        {count}  ━━━━━━━━━━                   │
│  {name}        {count}  ━━━━━                        │
│                                                      │
│  SKILLS                                              │
│  {name}        {count}  ━━━━━━━━━━━━                 │
│  {name}        {count}  ━━━━━━                       │
│                                                      │
│  TASKS                                               │
│  ✓ {task subject}                                    │
│  ✓ {task subject}                                    │
│                                                      │
│  TIMELINE                                            │
│  {HH:MM}  ▸ agent   {name}                          │
│  {HH:MM}  ▹ skill   {name}                          │
│  {HH:MM}  ✓ task    {name}                           │
│                                                      │
╰──────────────────────────────────────────────────────╯
```

### Rules

- Output everything inside a SINGLE fenced code block — the whole dashboard is one block
- Use `━` characters for horizontal bars, scaled proportionally to count
- Use `▸` for agent timeline entries, `▹` for skill entries, `✓` for task entries
- Omit any section (AGENTS, SKILLS, TASKS) that has zero entries
- If both agents and skills are empty, show "No agent or skill activity recorded yet" inside the box
- Show counts in descending order (most used first)
- Align names and counts with consistent spacing
- For the timeline, use `HH:MM` format (drop seconds)
- Truncate long names at 35 characters with `…`
- Keep the box width consistent (~56 chars inner width)
- Do NOT add any text outside the code block — the dashboard speaks for itself
