"""Exercise the installed skill's data interfaces without a ServiceX account."""
import json
from pathlib import Path
import subprocess
import sys

import awkward as ak
import uproot
from qastle import text_ast_to_python_ast

SCRIPTS = (Path(__file__).resolve().parents[1] / "plugins/atlas-mc-scanner"
           / "skills/scan-atlas-mc/scripts")


def run(script, *args):
    return subprocess.check_output([sys.executable, str(SCRIPTS / script), *args], text=True)


def test_raw_discovery_and_counts(tmp_path):
    path = tmp_path / "input.root"
    with uproot.recreate(path) as root:
        root.mktree("CollectionTree", {
            "OtherAuxDyn.pdgId": ak.Array([[11], [], []]),
            "BSMAuxDyn.pdgId": ak.Array([[-13, 13], [-13], []]),
            "JetAuxDyn.pdgIdExtra": [0, 0, 0],
        })
    assert json.loads(run("report.py", "containers", path)) == ["BSM", "Other"]
    args = ["particles", "--raw-container", "BSM", path]
    result = json.loads(run("report.py", *args))
    assert result == {"events": 3, "particles": [
        dict(pdgid=13, name="mu-", count=3, avg=1, min=0, max=2)
    ]}
    signed = json.loads(run("report.py", *args, "--signed"))["particles"]
    assert [(p["pdgid"], p["count"], p["max"]) for p in signed] == [(-13, 2, 1), (13, 1, 1)]


def test_delivered_results(tmp_path):
    path = tmp_path / "output.root"
    with uproot.recreate(path) as root:
        root["events"] = {
            "pdgid": ak.Array([[22], [22, 22]]),
            "decay_pdgId": ak.Array([[[13, -13], [-13, 13]], [[]]]),
            "none_count": [0, 2],
        }
    args = ["--tree", "events", path]
    row, = json.loads(run("report.py", "particles", *args))["particles"]
    assert (row["count"], row["min"], row["max"]) == (3, 1, 2)
    result = json.loads(run("report.py", "decays", *args))
    assert (result["parents"], result["events"]) == (5, 2)
    assert [(r["names"], r["fraction"]) for r in result["decays"]] == [
        ("Stable", 0.4), ("mu- + mu+", 0.2), ("mu+ + mu-", 0.2), ("No Decay Products", 0.2)
    ]


def test_mcp_queries():
    particles = run("query.py", "--container", "TruthMuons")
    decay = run("query.py", "--parent", "mu+")
    assert text_ast_to_python_ast(particles)
    assert text_ast_to_python_ast(decay)
    assert "'TruthMuons'" in particles and "'pdgid'" in particles
    assert decay == run("query.py", "--parent=-13")
    assert "'decay_pdgId'" in decay and "'none_count'" in decay
