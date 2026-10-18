"""Canonical coin/algorithm model. Single source of truth for every CLI in screen/.

No I/O in this module. Everything here is a pure function so it can be unit-tested
against measured values.
"""

GIB = 1 << 30                 # 1,073,741,824
DAG_BASE = 1 << 30            # ethash-family DAG starts at 1 GiB
DAG_PER_EPOCH = 1 << 23       # + 8 MiB per epoch
EPOCH_BLOCKS = 7500           # KawPow/Ethash chains in this corpus
VRAM_USABLE_FRACTION = 0.95   # driver + context reserve
VRAM_OVERHEAD_BYTES = 0.45e9  # miner working set on top of the DAG


def dag_bytes(epoch: int) -> int:
    """Ethash-family DAG size in bytes for a given epoch."""
    return DAG_BASE + epoch * DAG_PER_EPOCH


def epoch_for(height: int) -> int:
    """Epoch number for a block height on a 7500-block epoch chain."""
    return height // EPOCH_BLOCKS

FAMILY_DAG = "dag"
FAMILY_GRAPH = "graph"
FAMILY_DATASET = "dataset"
FAMILY_PERMUTATION = "permutation"

# Algorithms whose per-nonce work is pseudo-random reads from a multi-GiB DAG.
DAG_ALGOS = frozenset({
    "ethash", "etchash", "kawpow", "progpow", "progpowz", "evrprogpow",
    "firopow", "meowpow", "ethashb3", "ubqhash", "octaSpace",
})

# Graph search - throughput is graphs/sec, never comparable to a hash rate.
GRAPH_ALGOS = frozenset({
    "cuckoocycle", "cuckaroo29", "cuckatoo32", "c29ae", "c30ctx", "c31", "c32", "cr29",
})

# Fixed dataset / scratchpad per thread. Size-bound, not compute-bound.
DATASET_ALGOS = frozenset({
    "autolykos", "octopus", "verthash", "cryptonightgpu",
})


def algo_family(algo: str) -> str:
    """Classify an algorithm by what its kernel is actually waiting on."""
    a = (algo or "").lower()
    if a in DAG_ALGOS:
        return FAMILY_DAG
    if a in GRAPH_ALGOS:
        return FAMILY_GRAPH
    if a in DATASET_ALGOS:
        return FAMILY_DATASET
    return FAMILY_PERMUTATION

LUT_CROSSOVER_THRESHOLDS = 16


def usable_bytes(vram_gb: float) -> float:
    """Bytes available for a DAG after driver/context reserve and miner overhead."""
    return vram_gb * 1e9 * VRAM_USABLE_FRACTION - VRAM_OVERHEAD_BYTES


def lut_warranted(thresholds_per_row: int) -> bool:
    """Whether a LUT gather beats an arithmetic loop for this workload.

    Measured on an RTX 4050: M=32 with an 18 MiB working set gives 3.77x;
    M=1 gives 0.16x. The crossover is M>=16, and only while the working set
    stays under L2 (24 MiB on that device).
    """
    return thresholds_per_row >= LUT_CROSSOVER_THRESHOLDS

DAG_BLOCKED = "dag_blocked"
UNMEASURED = "unmeasured"
MEMORY_BOUND = "memory_bound"
COMPUTE_BOUND = "compute_bound"
GRAPH_SEARCH = "graph_search"
DATASET_BOUND = "dataset_bound"


def classify(algo: str, measured_hs, vram_gb: float, height=None, unit: str = "H/s") -> str:
    """Per-coin bottleneck verdict.

    Order matters: a chain that cannot fit its DAG is dead regardless of how fast
    the hash kernel is, so the DAG check runs before the measurement check.
    """
    fam = algo_family(algo)

    if fam == FAMILY_DAG and height is not None:
        if dag_bytes(epoch_for(height)) >= usable_bytes(vram_gb):
            return DAG_BLOCKED

    if fam == FAMILY_GRAPH:
        return GRAPH_SEARCH

    if not measured_hs or unit != "H/s":
        return UNMEASURED

    if fam == FAMILY_DATASET:
        return DATASET_BOUND

    if fam == FAMILY_DAG:
        return MEMORY_BOUND

    return COMPUTE_BOUND


def build_row(wtm_entry: dict, measured_hs, vram_gb: float) -> dict:
    """One report row for one coin, combining all three layers.

    The single place where "does this coin need its own kernel" is answered.
    A LUT is never warranted here because a chain is M=1.
    """
    algo = wtm_entry.get("algorithm")
    height = wtm_entry.get("last_block")
    nethash = wtm_entry.get("nethash")

    cls = classify(algo, measured_hs, vram_gb, height=height)

    epoch = epoch_for(height) if (height and algo_family(algo) == FAMILY_DAG) else None
    dag_g = (dag_bytes(epoch) / GIB) if epoch is not None else None

    runnable = cls not in (DAG_BLOCKED, UNMEASURED, GRAPH_SEARCH)
    rigs = (nethash / 3.0 / measured_hs) if (runnable and nethash and measured_hs) else None

    return {
        "coin": (wtm_entry.get("tag") or "").upper(),
        "algo": algo,
        "family": algo_family(algo),
        "class": cls,
        "epoch": epoch,
        "dag_gib": (round(dag_g, 2) if dag_g is not None else None),
        "measured_hs": measured_hs,
        "rigs_33": (round(rigs, 1) if rigs else None),
        "chain_btc_day": wtm_entry.get("btc_revenue"),
        # A single chain screens against one target. M=1 measured 0.16x.
        "lut_warranted": lut_warranted(1),
    }
