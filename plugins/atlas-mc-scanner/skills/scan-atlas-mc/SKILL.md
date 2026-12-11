---
name: scan-atlas-mc
description: Inspect ATLAS xAOD Monte Carlo samples with ServiceX MCP. Find likely truth-particle containers, summarize particle multiplicities, or measure decay frequencies for a signed parent PDG ID or particle name.
---

# Scan ATLAS MC truth

Use the user's connected ServiceX MCP (possibly namespaced by the ATLAS AF gateway). Discover the available tools and follow the facility's service policy. The HTTP connection handles identity. Run the bundled Python scripts relative to this skill with `uv run --script`. They require no ServiceX connection configuration.

## Select input and scope

For a DID, strip an optional `rucio://` prefix and use `dataset_kind="rucio"`. Default to one file (`num_files=1`) as in the scanner. For an accessible HTTP(S) or XRootD file use `file_list` with the single file URI. Translate CERNBox public EOS paths under `https://cernbox.cern.ch/files/spaces/` to `root://eospublic.cern.ch//` followed by the EOS path when applicable. For local paths and decoded `file://` URIs follow the local-file procedure below.

Default to `TruthBSMWithDecayParticles` unless the user selects a container. State the dataset, container and actual file/event coverage with the result. Distinguish a one-file scan from a full-dataset measurement.

## Find containers

Use `servicex_get_structure` with the dataset, kind, `tree="CollectionTree"` and `filter_branch="AuxDyn.pdgId"`. This starts a one-file inspection. Resume pending results with the returned `request_id`. Page truncated results with that same ID, tree, filter and the next offset. Extract the container from branch names ending in `(\w+)AuxDyn\.pdgId$` and return the sorted, distinct names as candidates. For an accessible xAOD file the local reader below can inspect the same keys.

## Count particles or decays

1. Check for `servicex_submit_query`, `servicex_get_transform_status`, a deployed ATLAS xAOD code generator (`servicex_list_code_generators`), and a way to read the resulting ROOT files. The upstream status tool returns counts and a log URL. A working download tool, readable output files, or a supplied result location is necessary for a table. When the gateway only exposes metadata, use an accessible input file below or identify the missing capability. Follow the gateway's confirmation policy for the exact dataset and query before launching work.
2. Generate the raw Qastle selection with `uv run --script scripts/query.py --container CONTAINER`. For decays add `--parent 25` or a signed particle name such as `--parent mu+`. Pass stdout as the MCP `query` string. Submit once with the selected dataset and kind, file limit, `codegen="atlasr25"` (the helper's query model), a descriptive title and `result_format="root-file"`.
3. Retain the returned request ID. Poll status with `transform_id` set to that ID. Resume existing work after a timeout. Check terminal status, completed and failed file counts before reporting coverage. On failure give the request ID and diagnostic. Keep signed result URLs private.
4. Read all successfully delivered files for the selected coverage. Inspect the ROOT keys for the output tree. Use `uv run --script scripts/report.py particles --tree TREE file1.root file2.root` or substitute `decays`. Use `--signed` for separate particle and antiparticle counts (CLI `--no-abs`). Report particle ID, name, count, mean, maximum and minimum per event, including empty events. For decays report the ordered daughter IDs and names, frequency and percentage of all matching signed parents. A missing vertex appears as **Stable** and a vertex with zero daughters as **No Decay Products**. If there are zero parents, say so.

## Accessible xAOD files

Run `uv run --script scripts/report.py containers FILE` for discovery, or `uv run --script scripts/report.py particles --raw-container CONTAINER FILE` for particle counts. Both read CollectionTree directly and accept readable file URLs supported by uproot. For a local decay scan use the scanner's Docker-backed ServiceX local adapter when available:

```sh
uvx --from 'atlas-mc-scanner[local] @ git+https://github.com/gordonwatts/atlas-mc-scanner.git@aeaae315c53607edc9e66dfbdb3612e97b80dae0' atlas-mc-scanner decays /absolute/path/to/input.root 25 --container TruthBSMWithDecayParticles
```

Use an existing local file for this command. A remote worker cannot open a workstation path. If the available input is only a DID and the connection lacks transform or delivery access, report that limitation and the input needed to finish.
