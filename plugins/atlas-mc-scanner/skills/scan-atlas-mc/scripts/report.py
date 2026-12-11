# /// script
# requires-python = ">=3.10"
# dependencies = ["uproot>=5,<6", "awkward>=2,<3", "particle"]
# ///
"""Produce compact JSON summaries from ROOT files, reading one batch at a time."""
import argparse
from collections import Counter
import json
import re

import awkward as ak
from particle import Particle
import uproot


def name(pid):
    try:
        return Particle.from_pdgid(pid).name
    except (ValueError, RuntimeError):
        return f"Unknown ({pid})"


def containers(tree):
    candidates = {key for key in tree.keys() if key.endswith("AuxDyn.pdgId")}
    for key in tuple(candidates):
        count = getattr(tree[key], "count_branch", None)
        if count is not None:
            candidates.discard(count.name)
    matches = (re.search(r"(\w+)AuxDyn\.pdgId$", key) for key in candidates)
    return sorted({match[1] for match in matches if match})


def particles(events, signed):
    totals, minima, maxima, present = Counter(), {}, Counter(), Counter()
    n = 0
    for ids in events:
        n += 1
        counts = Counter(ids if signed else map(abs, ids))
        totals.update(counts)
        present.update(counts.keys())
        for pid, k in counts.items():
            minima[pid] = min(minima.get(pid, k), k)
            maxima[pid] = max(maxima[pid], k)
    return {"events": n, "particles": [
        dict(pdgid=pid, name=name(pid), count=k, avg=k/n,
             min=minima[pid] if present[pid] == n else 0, max=maxima[pid])
        for pid, k in totals.most_common()
    ]}


def decays(events):
    counts = Counter()
    n = 0
    for children, stable in events:
        n += 1
        counts.update(tuple(mode) for mode in children)
        if stable:
            counts[None] += stable
    total = sum(counts.values())
    return {"events": n, "parents": total, "decays": [
        dict(products=mode, names=("Stable" if mode is None else
             " + ".join(map(name, mode)) if mode else "No Decay Products"),
             count=k, fraction=k/total)
        for mode, k in counts.most_common()
    ]}


def events(files, tree, branches):
    for path in files:
        with uproot.open(path) as root:
            for batch in root[tree].iterate(branches, library="ak", how=dict):
                columns = [ak.to_list(batch[key]) for key in branches]
                yield from zip(*columns)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["containers", "particles", "decays"])
    parser.add_argument("files", nargs="+")
    parser.add_argument("--tree", default="atlas_xaod_tree")
    parser.add_argument("--raw-container", help="Read particle IDs directly from an xAOD")
    parser.add_argument("--signed", action="store_true")
    args = parser.parse_args()
    if args.mode == "containers":
        with uproot.open(args.files[0]) as root:
            result = containers(root["CollectionTree"])
    elif args.mode == "particles":
        tree, branch = args.tree, "pdgid"
        if args.raw_container:
            tree, branch = "CollectionTree", args.raw_container + "AuxDyn.pdgId"
        rows = events(args.files, tree, [branch])
        result = particles((ids for ids, in rows), args.signed)
    else:
        rows = events(args.files, args.tree, ["decay_pdgId", "none_count"])
        result = decays(rows)
    print(json.dumps(result))


if __name__ == "__main__":
    main()
