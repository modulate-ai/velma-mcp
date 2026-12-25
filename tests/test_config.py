import pytest
from mcp.server.fastmcp.exceptions import ToolError

from velma_mcp.config import DEFAULT_BASE_URL, get_api_key, load_settings


def test_output_mode_is_stripped_and_lowercased(monkeypatch):
    monkeypatch.setenv("VELMA_MCP_OUTPUT_MODE", "  Both ")
    assert load_settings().output_mode == "both"


def test_empty_output_mode_falls_back_to_files(monkeypatch):
    monkeypatch.setenv("VELMA_MCP_OUTPUT_MODE", "")
    assert load_settings().output_mode == "files"


def test_base_path_defaults_to_desktop(monkeypatch, tmp_path):
    monkeypatch.delenv("VELMA_MCP_BASE_PATH", raising=False)
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("USERPROFILE", str(tmp_path))
    assert load_settings().base_path == (tmp_path / "Desktop").resolve()


def test_empty_base_path_defaults_to_desktop(monkeypatch, tmp_path):
    monkeypatch.setenv("VELMA_MCP_BASE_PATH", "")
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("USERPROFILE", str(tmp_path))
    assert load_settings().base_path == (tmp_path / "Desktop").resolve()


def test_base_path_expands_tilde(monkeypatch, tmp_path):
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("USERPROFILE", str(tmp_path))
    monkeypatch.setenv("VELMA_MCP_BASE_PATH", "~/clips")
    assert load_settings().base_path == (tmp_path / "clips").resolve()


def test_api_base_url_default_and_trailing_slashes(monkeypatch):
    monkeypatch.delenv("VELMA_API_BASE_URL", raising=False)
    assert load_settings().api_base_url == DEFAULT_BASE_URL
    monkeypatch.setenv("VELMA_API_BASE_URL", "https://example.test/api///")
    assert load_settings().api_base_url == "https://example.test/api"


def test_api_key_strips_whitespace_and_rejects_blank(monkeypatch):
    monkeypatch.setenv("VELMA_API_KEY", "  abc123  ")
    assert get_api_key() == "abc123"
    monkeypatch.setenv("VELMA_API_KEY", "   ")
    with pytest.raises(ToolError, match="VELMA_API_KEY is not set"):
        get_api_key()
