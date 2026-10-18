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
