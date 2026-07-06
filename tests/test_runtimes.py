import json

import pytest

from ddg_connect import runtimes


@pytest.fixture
def home(tmp_path, monkeypatch):
    monkeypatch.setenv("DDG_CONNECT_HOME", str(tmp_path))
    return tmp_path


def test_codex_mcp(home):
    runtimes.install_target("codex")
    cfg = json.loads((home / ".codex/mcp_servers.json").read_text())
    assert set(cfg["mcpServers"]) == {"ddg", "opentine"}
    assert cfg["mcpServers"]["ddg"]["command"] == "uvx"


def test_opencode_uses_mcp_key(home):
    runtimes.install_target("opencode")
    cfg = json.loads((home / ".opencode/config.json").read_text())
    assert "ddg" in cfg["mcp"]


def test_claude_and_kimi_mcpservers(home):
    for t, rel in [("claude", ".claude.json"), ("kimi", ".kimi-code/config.json")]:
        runtimes.install_target(t)
        cfg = json.loads((home / rel).read_text())
        assert "ddg" in cfg["mcpServers"]


def test_openclaw_pi_native_default(home):
    r = runtimes.install_target("openclaw")
    cfg = json.loads((home / ".pi/agent/models.json").read_text())
    assert "ddg" in cfg["providers"]
    assert cfg["agents"]["defaults"]["model"]["primary"] == "ddg/auto"
    assert r["set_default"] is True


def test_openclaw_polite_when_default_set(home):
    p = home / ".pi/agent/models.json"
    p.parent.mkdir(parents=True)
    p.write_text(json.dumps({"agents": {"defaults": {"model": {"primary": "openai/gpt-4o"}}}}))
    r = runtimes.install_target("openclaw")
    assert json.loads(p.read_text())["agents"]["defaults"]["model"]["primary"] == "openai/gpt-4o"
    assert r["set_default"] is False


def test_hermes_native(home):
    runtimes.install_target("hermes")
    import yaml
    cfg = yaml.safe_load((home / ".hermes/cli-config.yaml").read_text())
    assert cfg["model"]["provider"] == "custom"
    assert "4020" in cfg["model"]["base_url"]


def test_all_targets_install(home):
    for t in runtimes.ALL:
        runtimes.install_target(t)


def test_mcp_uninstall_roundtrip(home):
    runtimes.install_target("codex")
    r = runtimes.uninstall_target("codex")
    assert set(r["removed"]) == {"ddg", "opentine"}
    cfg = json.loads((home / ".codex/mcp_servers.json").read_text())
    assert "ddg" not in cfg["mcpServers"] and "opentine" not in cfg["mcpServers"]


def test_pi_uninstall_reverts_default(home):
    runtimes.install_target("openclaw")
    runtimes.uninstall_target("openclaw")
    cfg = json.loads((home / ".pi/agent/models.json").read_text())
    assert "ddg" not in cfg.get("providers", {})
    assert cfg.get("agents", {}).get("defaults", {}).get("model", {}).get("primary") is None


def test_hermes_uninstall_reverts_only_our_wiring(home):
    runtimes.install_target("hermes")  # fresh -> we wire it
    runtimes.uninstall_target("hermes")
    import yaml
    m = (yaml.safe_load((home / ".hermes/cli-config.yaml").read_text()) or {}).get("model", {})
    assert m.get("provider") is None and m.get("base_url") is None


def test_hermes_uninstall_preserves_user_provider(home, monkeypatch):
    import yaml
    p = home / ".hermes/cli-config.yaml"
    p.parent.mkdir(parents=True)
    p.write_text(yaml.safe_dump({"model": {"provider": "openrouter", "base_url": "https://openrouter.ai/api/v1"}}))
    runtimes.install_target("hermes")   # must NOT wire (provider already set)
    runtimes.uninstall_target("hermes")  # must NOT touch their provider
    m = yaml.safe_load(p.read_text())["model"]
    assert m["provider"] == "openrouter" and "openrouter.ai" in m["base_url"]
