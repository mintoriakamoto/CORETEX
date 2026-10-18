"""Tests for lib/coinmodel.py - the shared per-coin model."""
import pytest

from lib.coinmodel import dag_bytes, epoch_for, GIB


def test_dag_bytes_epoch_zero_is_one_gib():
    assert dag_bytes(0) == GIB


def test_dag_bytes_epoch_611_matches_measured_rvn():
    # RVN height 4,586,887 -> epoch 611 -> 5.7734375 GiB (measured this session)
    assert dag_bytes(611) == 6199181312


def test_epoch_for_uses_7500_block_windows():
    assert epoch_for(4_586_887) == 611
    assert epoch_for(7_499) == 0
    assert epoch_for(7_500) == 1


from lib.coinmodel import algo_family


@pytest.mark.parametrize("algo,expected", [
    ("KawPow", "dag"),
    ("Etchash", "dag"),
    ("Ethash", "dag"),
    ("kawpow", "dag"),
    ("Karlsenhashv2", "permutation"),
    ("FishHash", "permutation"),
    ("NexaPow", "permutation"),
    ("SHA3x", "permutation"),
    ("Cuckaroo29", "graph"),
    ("Cuckatoo32", "graph"),
    ("CuckooCycle", "graph"),
    ("Autolykos", "dataset"),
    ("Octopus", "dataset"),
    ("Verthash", "dataset"),
    ("", "permutation"),
])
def test_algo_family(algo, expected):
    assert algo_family(algo) == expected


from lib.coinmodel import lut_warranted


def test_lut_not_warranted_for_one_chain():
    """A single chain has M=1, where the measured LUT is 0.16x - a regression."""
    assert lut_warranted(1) is False


def test_lut_not_warranted_below_crossover():
    assert lut_warranted(5) is False
    assert lut_warranted(15) is False


def test_lut_warranted_at_measured_crossover():
    """M=32 measured 3.77x. This is the only regime where the LUT wins."""
    assert lut_warranted(16) is True
    assert lut_warranted(32) is True


from lib.coinmodel import (
    classify, DAG_BLOCKED, UNMEASURED, MEMORY_BOUND, COMPUTE_BOUND,
    GRAPH_SEARCH, DATASET_BOUND,
)


def test_classify_etc_is_dag_blocked_on_6gb():
    # ETC height 25,560,553 -> epoch 3408 -> 27.62 GiB
    assert classify("Etchash", 22_980_000, 6.0, height=25_560_553) == DAG_BLOCKED


def test_classify_epic_fails_by_two_percent():
    # EPIC height 3,757,500 -> epoch 501 -> 4.91 GiB vs 4.89 GiB usable
    assert classify("ProgPow", None, 6.0, height=3_757_500) == DAG_BLOCKED


def test_classify_epic_fits_on_8gb():
    assert classify("ProgPow", 11_000_000, 8.0, height=3_757_500) == MEMORY_BOUND


def test_classify_kawpow_on_6gb_is_memory_bound():
    # KRGN height 169,360 -> epoch 22 -> 1.17 GiB, fits
    assert classify("KawPow", 11_550_000, 6.0, height=169_360) == MEMORY_BOUND


def test_classify_karlsen_is_compute_bound():
    assert classify("Karlsenhashv2", 15_300_000, 6.0) == COMPUTE_BOUND


def test_classify_graph_algo_is_graph_search():
    assert classify("Cuckatoo32", None, 6.0) == GRAPH_SEARCH


def test_classify_unmeasured_returns_unmeasured():
    assert classify("FiroPow", None, 6.0) == UNMEASURED


def test_classify_dataset_algo_is_dataset_bound():
    assert classify("Autolykos", 1_000_000, 6.0) == DATASET_BOUND


from lib.coinmodel import build_row


def test_build_row_etc_reports_dead_with_dag_numbers():
    wtm_entry = {"tag": "ETC", "algorithm": "Etchash",
                 "nethash": 2.4e15, "last_block": 25_560_553,
                 "btc_revenue": "0.0009"}
    row = build_row(wtm_entry, measured_hs=22_980_000, vram_gb=6.0)
    assert row["coin"] == "ETC"
    assert row["class"] == "dag_blocked"
    assert row["epoch"] == 3408
    assert row["dag_gib"] == pytest.approx(27.62, abs=0.01)
    assert row["rigs_33"] is None
    assert row["lut_warranted"] is False


def test_build_row_krgn_reports_memory_bound_with_rigs():
    wtm_entry = {"tag": "KRGN", "algorithm": "KawPow",
                 "nethash": 1.57e9, "last_block": 169_360,
                 "btc_revenue": "0.0000112"}
    row = build_row(wtm_entry, measured_hs=11_550_000, vram_gb=6.0)
    assert row["class"] == "memory_bound"
    assert row["dag_gib"] == pytest.approx(1.17, abs=0.01)
    assert row["rigs_33"] == pytest.approx(45.3, abs=0.5)
    assert row["lut_warranted"] is False
