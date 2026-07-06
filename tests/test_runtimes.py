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
