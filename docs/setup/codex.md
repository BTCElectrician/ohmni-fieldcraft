# Codex setup

This page is for whoever sets up Fieldcraft on a computer. Electricians start
with [How to use Fieldcraft](../../START-HERE.md).

## What this app reads

Codex reads [AGENTS.md](../../AGENTS.md) when you open the
Fieldcraft folder. It points to the [agent guide](../../AGENT_GUIDE.md).

Ohmni's personality comes from [SOUL.md](../../SOUL.md), which `AGENTS.md`
tells Codex to read. Leave Codex's own `personality` setting at its default.
If its built-in style fights Ohmni's voice, set `personality = "none"` in
`~/.codex/config.toml` so `SOUL.md` is the only personality.

The commercial service, transformer and visual skills are in `.agents/skills/`.
The calculators run with Python 3.12+ and [uv](https://docs.astral.sh/uv/).
Ask your agent to check whether it can run the calculator.

## From your phone

Heavy work happens on the computer. When you reach Codex from your phone, the
work still runs on the computer, so leave it on and awake. A typical phone
request: "I just put some stuff in my Drive inbox; sort it out." See
[sort the inbox](../../workflows/sort-the-inbox.md).

Check OpenAI's current Codex documentation if these steps change.
