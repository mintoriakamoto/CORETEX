"""Integration: the report must reproduce values measured this session."""
import json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

import pytest
from lib.coinmodel import build_row

WTM = "/tmp/wtm.json"


@pytest.mark.skipif(not pathlib.Path(WTM).exists(), reason="no WhatToMine snapshot")
def test_report_matches_measured_values():
    coins = json.load(open(WTM))["coins"]
    by_tag = {(v.get("tag") or "").upper(): v for v in coins.values()}

    expect = {
        "ETC":  ("dag_blocked",   27.62),
        "EPIC": ("dag_blocked",    4.91),
        "KRGN": ("memory_bound",   1.17),
        "NEOX": ("memory_bound",   3.40),
        "XNA":  ("memory_bound",   2.89),
    }
    hs = {"KRGN": 11_550_000, "NEOX": 11_550_000, "XNA": 11_550_000,
          "ETC": 22_980_000, "EPIC": 11_000_000}

    for tag, (cls, dag) in expect.items():
        row = build_row(by_tag[tag], hs[tag], 6.0)
        assert row["class"] == cls, f"{tag}: {row['class']} != {cls}"
        assert row["dag_gib"] == pytest.approx(dag, abs=0.02), f"{tag} DAG"
        assert row["lut_warranted"] is False


@pytest.mark.skipif(not pathlib.Path(WTM).exists(), reason="no WhatToMine snapshot")
def test_no_coin_ever_warrants_a_lut():
    """The core claim: a chain is M=1, so no per-coin LUT kernel is justified."""
    coins = json.load(open(WTM))["coins"]
    for v in coins.values():
        if not (v.get("tag") or ""):
            continue
        assert build_row(v, 11_550_000, 6.0)["lut_warranted"] is False
