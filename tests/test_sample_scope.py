from types import SimpleNamespace

import awkward as ak
import pytest
from typer.testing import CliRunner

from atlas_mc_scanner import common
from atlas_mc_scanner.cli import app


@pytest.mark.parametrize("command", ["particles", "decays"])
@pytest.mark.parametrize(
    "dataset_name, is_rucio",
    [
        ("scope:name", True),
        ("rucio://scope:name", True),
        ("https://example.org/sample.root", False),
        (None, False),
    ],
)
def test_cli_reports_sample_scope(command, dataset_name, is_rucio, monkeypatch, tmp_path):
    if command == "particles":
        data = ak.Array({"pdgid": [[13]]})
        header = "Avg Count/Event"
    else:
        data = ak.Array({"decay_pdgId": [[[13, 22]]], "none_count": [0]})
        header = "Frequency"

    def deliver(spec, **_kwargs):
        dataset = spec.Sample[0].Dataset
        if is_rucio:
            assert isinstance(dataset, common.dataset.Rucio)
            assert dataset.num_files == 1
        else:
            assert isinstance(dataset, common.dataset.FileList)
        return {"atlas-mc-scanner": ["sample.root"]}

    monkeypatch.setattr(common, "deliver", deliver)
    monkeypatch.setattr(common, "to_awk", lambda _: {"atlas-mc-scanner": data})
    if dataset_name is None:
        local_file = tmp_path / "sample.root"
        local_file.touch()
        dataset_name = local_file.as_uri()
        monkeypatch.setattr(common, "install_sx_local", lambda: ("codegen", "local", None))
        monkeypatch.setattr(common, "sx_local", SimpleNamespace(deliver=deliver))

    args = [command, dataset_name]
    if command == "decays":
        args.append("25")
    result = CliRunner().invoke(app, args)

    assert result.exit_code == 0, result.exception
    assert header in result.stdout
    assert ("Results summarize a one-file Rucio sample." in result.stderr) == is_rucio
