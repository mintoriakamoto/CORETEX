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
