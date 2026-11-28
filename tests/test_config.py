import pytest

from proofpatch.config import settings


def test_explicit_key_file_can_be_read_without_exporting_secret(tmp_path, monkeypatch):
    for name in ["PROOFPATCH_BASE_URL", "PROOFPATCH_MODEL", "PROOFPATCH_API_KEY"]:
        monkeypatch.delenv(name, raising=False)
    path = tmp_path / ".env"
    path.write_text('PROOFPATCH_BASE_URL=https://model.invalid/v1\nPROOFPATCH_MODEL=model\nPROOFPATCH_API_KEY="private-test-value"\n')
    result = settings(path)
    assert result["PROOFPATCH_API_KEY"] == "private-test-value"
    import os
    assert "PROOFPATCH_API_KEY" not in os.environ


def test_config_error_never_echoes_secret(tmp_path):
    path = tmp_path / ".env"
    path.write_text("BAD_KEY=private-test-value\n")
    with pytest.raises(ValueError) as error:
        settings(path)
    assert "private-test-value" not in str(error.value)


def test_config_values_are_not_shell_expanded(tmp_path, monkeypatch):
    monkeypatch.delenv("PROOFPATCH_API_KEY", raising=False)
    path = tmp_path / ".env"
    path.write_text("PROOFPATCH_API_KEY=$(do-not-execute)\n")
    assert settings(path)["PROOFPATCH_API_KEY"] == "$(do-not-execute)"
