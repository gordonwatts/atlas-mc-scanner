# /// script
# requires-python = ">=3.10"
# dependencies = ["func-adl-servicex-xaodr25", "servicex==3.1.1", "particle"]
# ///
"""Emit the query string consumed by servicex_submit_query, without contacting ServiceX."""
import argparse

from func_adl_servicex_xaodr25 import FuncADLQueryPHYS
from particle import Particle


def selection(container, parent=None):
    particles = FuncADLQueryPHYS().Select(lambda e: e.TruthParticles(container))
    if parent is None:
        query = particles.Select(lambda ps: {"pdgid": [p.pdgId() for p in ps]})
    else:
        try:
            pid = int(parent)
        except ValueError:
            pid = int(Particle.from_name(parent).pdgid)
        matches = particles.Select(lambda ps: ps.Where(lambda p: p.pdgId() == pid))
        query = matches.Select(lambda ps: {
            "none_count": ps.Where(lambda p: not p.hasDecayVtx()).Count(),
            "decay_pdgId": [
                [child.pdgId() for child in p.decayVtx().outgoingParticleLinks()]
                for p in ps.Where(lambda p: p.hasDecayVtx())
            ],
        })
    return query.generate_selection_string()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--container", default="TruthBSMWithDecayParticles")
    parser.add_argument("--parent", help="Signed integer PDG ID or particle name")
    args = parser.parse_args()
    print(selection(args.container, args.parent))
