import pytest
from servicex.servicex_client import GuardList
from typer.testing import CliRunner

from atlas_mc_scanner import common
from atlas_mc_scanner.cli import app


@pytest.mark.parametrize(("command", "args"), [("particles", []), ("decays", ["13"])])
def test_reports_empty_delivery(monkeypatch, command, args):
    monkeypatch.setattr(
        common, "deliver", lambda *a, **k: {"atlas-mc-scanner": GuardList([])}
    )

    result = CliRunner().invoke(app, [command, "rucio://scope:unknown", *args])

    assert result.exit_code == 1
    assert "ServiceX returned no files" in result.stderr
    assert "rucio://scope:unknown" in result.stderr
    assert "container name" in result.stderr
    assert "Traceback" not in result.output


def test_reports_delivery_failure_with_service_context(monkeypatch):
    monkeypatch.setattr(
        common,
        "deliver",
        lambda *a, **k: {
            "atlas-mc-scanner": GuardList(ValueError("Dataset is unavailable"))
        },
    )

    result = CliRunner().invoke(app, ["particles", "rucio://scope:unknown"])

    assert result.exit_code == 1
    assert "rucio://scope:unknown" in result.stderr
    assert "Dataset is unavailable" in result.stderr
    assert "Traceback" not in result.output
