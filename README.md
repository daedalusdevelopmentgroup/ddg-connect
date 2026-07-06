# ddg-connect

One command to give any agent runtime **DDG's 90+ tools + LLM gateway** (pay-per-call
x402, USDC on Base) plus **opentine** run-recording.

```bash
pip install ddg-connect
ddg-router &                       # local x402-paying proxy (free-trial by default)
ddg-connect install --target all   # or: openclaw | hermes | claude | opencode | codex | kimi
ddg-connect uninstall --target all # cleanly remove DDG + opentine (reverts defaults it set)
```
- **OpenClaw / Hermes** → DDG wired as a native provider (through the router).
- **Claude Code / OpenCode / Codex / Kimi** → DDG + opentine added as MCP servers.

Additive + backed up; never overrides a default model you've already set (use
`--no-default` to only register, never change the default).
