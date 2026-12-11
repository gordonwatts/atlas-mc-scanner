from dataclasses import dataclass
import re
from typing import List

from servicex_analysis_utils import get_structure

from atlas_mc_scanner.common import find_dataset


@dataclass
class ContainerInfo:
    """Information about a container that likely holds TruthParticles."""

    name: str


def execute_find_containers(data_set_name: str) -> List[ContainerInfo]:
    """Return containers that likely contain TruthParticles for the given dataset name."""

    dataset, run_local = find_dataset(data_set_name)
    if run_local:
        raise ValueError(
            "find-containers requires a Rucio dataset or a remote xAOD URL. "
            "Local files are unsupported."
        )

    data = get_structure(dataset, array_out=False)
    assert isinstance(data, str), "Expected data to be a string"

    possible_types = [line for line in data.split("\n") if ".pdgId" in line]
    container_names = []
    for line in possible_types:
        match = re.search(r"(\w+)AuxDyn\.pdgId", line)
        if match:
            container_names.append(match.group(1))
    # container_names now contains the parsed names, e.g., ['TruthBSM', ...]

    return sorted(
        [ContainerInfo(name=n) for n in container_names], key=lambda x: x.name
    )
