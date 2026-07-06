"""ddg-connect — install DDG (+ opentine) into agent runtimes.

Native provider (via the local x402-paying ddg-router) for OpenClaw/Pi and Hermes;
MCP server for Claude Code, OpenCode, Codex, Kimi. Bundles opentine's MCP server
too (run recording / .tine provenance). Everything is additive + backed up, and
never clobbers a default the user already set.
"""
from __future__ import annotations

import json
import os
import shutil
import time
from pathlib import Path

ROUTER_URL = os.environ.get("DDG_BASE_URL", "http://127.0.0.1:4020/v1")
RUNS_DIR = os.environ.get("OPENTINE_RUNS_DIR", "~/.tine_runs")


def _home() -> Path:
    return Path(os.environ.get("DDG_CONNECT_HOME") or Path.home())


def _ddg_mcp() -> dict:
    env = {}
    if os.environ.get("DDG_AGENT_ID"):
        env["DDG_AGENT_ID"] = os.environ["DDG_AGENT_ID"]
    server = {"command": "uvx", "args": ["ddg-agent-services-mcp"]}
    if env:
        server["env"] = env
    return server


def _opentine_mcp() -> dict:
    return {"command": "python", "args": ["-m", "opentine.mcp_server"], "env": {"OPENTINE_RUNS_DIR": RUNS_DIR}}


def _load_json(p: Path) -> dict:
    if p.exists():
        try:
            return json.loads(p.read_text() or "{}")
        except json.JSONDecodeError:
            return {}
    return {}


def _backup_write(p: Path, cfg: dict) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    if p.exists():
        shutil.copy2(p, f"{p}.bak.{int(time.time())}")
    p.write_text(json.dumps(cfg, indent=2) + "\n")


# MCP runtimes: (relative config path, top-level key holding the server map)
_MCP = {
    "claude": (".claude.json", "mcpServers"),
    "codex": (".codex/mcp_servers.json", "mcpServers"),
    "opencode": (".opencode/config.json", "mcp"),
    "kimi": (".kimi-code/config.json", "mcpServers"),
}


def install_mcp(target: str) -> dict:
    rel, key = _MCP[target]
    p = _home() / rel
    cfg = _load_json(p)
    servers = cfg.setdefault(key, {})
    servers["ddg"] = _ddg_mcp()
    servers["opentine"] = _opentine_mcp()
    _backup_write(p, cfg)
    return {"target": target, "type": "mcp", "config": str(p), "servers": ["ddg", "opentine"]}


def install_pi(set_default: bool = True) -> dict:
    """OpenClaw is built on Pi — write the DDG provider into ~/.pi/agent/models.json."""
    p = _home() / ".pi/agent/models.json"
    cfg = _load_json(p)
    cfg.setdefault("providers", {})["ddg"] = {
        "baseUrl": ROUTER_URL,
        "api": "openai-completions",
        "apiKey": "${DDG_API_KEY:-x402-router}",
        "models": [
            {"id": "auto", "name": "DDG Auto (x402)", "reasoning": True, "input": ["text"]},
            {"id": "nano", "name": "DDG Nano", "reasoning": False, "input": ["text"]},
            {"id": "glm-4.5-air", "name": "DDG GLM-4.5-Air", "reasoning": True, "input": ["text"]},
        ],
    }
    set_it = False
    if set_default:
        model = cfg.setdefault("agents", {}).setdefault("defaults", {}).setdefault("model", {})
        if not model.get("primary"):
            model["primary"] = "ddg/auto"
            set_it = True
    _backup_write(p, cfg)
    return {"target": "openclaw", "type": "native(pi)", "config": str(p), "set_default": set_it}


def install_hermes(set_default: bool = False) -> dict:
    """Hermes: point its custom provider at the ddg-router (OpenAI-compatible)."""
    import yaml  # pyyaml

    p = _home() / ".hermes/cli-config.yaml"
    p.parent.mkdir(parents=True, exist_ok=True)
    cfg = {}
    if p.exists():
        shutil.copy2(p, f"{p}.bak.{int(time.time())}")
        cfg = yaml.safe_load(p.read_text()) or {}
    model = cfg.setdefault("model", {})
    # polite: only wire the router if no provider is set, so we never repoint an
    # existing provider's base_url (which would break e.g. an OpenRouter setup).
    wired = False
    if not model.get("provider"):
        model["provider"] = "custom"
        model["base_url"] = ROUTER_URL
        wired = True
    set_it = False
    if wired and set_default and not model.get("default"):
        model["default"] = "glm-4.5-air"
        set_it = True
    p.write_text(yaml.safe_dump(cfg, sort_keys=False))
    return {"target": "hermes", "type": "native", "config": str(p), "wired": wired, "set_default": set_it}


ALL = ["openclaw", "hermes", "claude", "opencode", "codex", "kimi"]


def install_target(target: str, set_default: bool = True) -> dict:
    if target in _MCP:
        return install_mcp(target)
    if target == "openclaw":
        return install_pi(set_default=set_default)
    if target == "hermes":
        return install_hermes(set_default=set_default)
    raise ValueError(f"unknown target: {target}")


def uninstall_mcp(target: str) -> dict:
    rel, key = _MCP[target]
    p = _home() / rel
    if not p.exists():
        return {"target": target, "type": "mcp", "removed": []}
    cfg = _load_json(p)
    servers = cfg.get(key, {})
    removed = [s for s in ("ddg", "opentine") if servers.pop(s, None) is not None]
    _backup_write(p, cfg)
    return {"target": target, "type": "mcp", "removed": removed}


def uninstall_pi() -> dict:
    p = _home() / ".pi/agent/models.json"
    if not p.exists():
        return {"target": "openclaw", "removed": False}
    cfg = _load_json(p)
    removed = cfg.get("providers", {}).pop("ddg", None) is not None
    model = cfg.get("agents", {}).get("defaults", {}).get("model", {})
    if model.get("primary") == "ddg/auto":
        model.pop("primary", None)
    _backup_write(p, cfg)
    return {"target": "openclaw", "removed": removed}


def uninstall_hermes() -> dict:
    import yaml

    p = _home() / ".hermes/cli-config.yaml"
    if not p.exists():
        return {"target": "hermes", "removed": False}
    cfg = yaml.safe_load(p.read_text()) or {}
    model = cfg.get("model", {})
    removed = False
    # only revert what WE wired (custom provider pointed at the router)
    if model.get("provider") == "custom" and model.get("base_url") == ROUTER_URL:
        model.pop("provider", None)
        model.pop("base_url", None)
        if model.get("default") == "glm-4.5-air":
            model.pop("default", None)
        removed = True
    shutil.copy2(p, f"{p}.bak.{int(time.time())}")
    p.write_text(yaml.safe_dump(cfg, sort_keys=False))
    return {"target": "hermes", "removed": removed}


def uninstall_target(target: str) -> dict:
    if target in _MCP:
        return uninstall_mcp(target)
    if target == "openclaw":
        return uninstall_pi()
    if target == "hermes":
        return uninstall_hermes()
    raise ValueError(f"unknown target: {target}")
