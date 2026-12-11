from typer.testing import CliRunner

from atlas_mc_scanner.__about__ import __version__
from atlas_mc_scanner.cli import app


def test_version_prints_installed_version_without_subcommand():
    result = CliRunner().invoke(app, ["--version"])

    assert result.exit_code == 0
    assert result.stdout == f"{__version__}\n"
