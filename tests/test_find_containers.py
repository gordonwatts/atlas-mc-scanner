import pytest

from atlas_mc_scanner import find_containers


@pytest.mark.parametrize(
    ("dataset_name", "expected_did", "expected_files"),
    [
        ("scope:dataset", "rucio://scope:dataset?files=1", None),
        ("rucio://scope:dataset", "rucio://scope:dataset?files=1", None),
        ("https://example.org/input.root", None, ["https://example.org/input.root"]),
    ],
)
def test_execute_find_containers(monkeypatch, dataset_name, expected_did, expected_files):
    fake_output = "\n".join([
        "fooAuxDyn.pdgId",
        "something else",
        "barAuxDyn.pdgId",
    ])

    def get_structure(dataset, *, array_out):
        assert dataset.did == expected_did
        assert getattr(dataset, "files", None) == expected_files
        assert array_out is False
        return fake_output

    monkeypatch.setattr(find_containers, "get_structure", get_structure)

    result = find_containers.execute_find_containers(dataset_name)

    expected = [
        find_containers.ContainerInfo(name="bar"),
        find_containers.ContainerInfo(name="foo"),
    ]

    assert result == expected


def test_execute_find_containers_rejects_local_file(monkeypatch, tmp_path):
    local_file = tmp_path / "input.root"
    local_file.touch()

    def get_structure(*args, **kwargs):
        pytest.fail("Local files must never be submitted to ServiceX")

    monkeypatch.setattr(find_containers, "get_structure", get_structure)

    with pytest.raises(ValueError, match="Local files are unsupported"):
        find_containers.execute_find_containers(str(local_file))
