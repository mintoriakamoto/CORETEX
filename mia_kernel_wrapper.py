#!/usr/bin/env python3
"""Wrapper: expose the CORETEX integer rule kernel as a Python callable.

The rule: Z = −1143 + 40t − 32r; approve iff Z > 0 AND blk == 0.
This implementation is exact on all 65,536 states (proven vs float form).

Usage:
    from mia_kernel_wrapper import DecisionKernel
    kernel = DecisionKernel()
    decisions = kernel.evaluate(t_values, r_values, flags)
"""

import ctypes
import os
import subprocess
import tempfile
from pathlib import Path
from typing import List, Tuple
import numpy as np
import numpy.ctypeslib


class DecisionKernel:
    """Wraps the compiled decision kernel.

    Internally builds `bench/limits/pipeline.c` and friends into a shared library.
    Calls `decide_packed` which is exact against the float rule.
    """

    def __init__(self, repo_root: str = "/home/user/CORETEX"):
        self.repo_root = Path(repo_root)
        self.lib_path = None
        self._lib = None
        self._decide_fn = None
        self._compile_kernel()

    def _compile_kernel(self):
        """Compile C sources and load shared library."""
        # Check if sources exist
        pipeline_c = self.repo_root / "bench" / "limits" / "pipeline.c"
        dec_packed_c = self.repo_root / "bench" / "limits" / "dec_packed.c"

        if not pipeline_c.exists() or not dec_packed_c.exists():
            raise FileNotFoundError(f"Sources not found: {pipeline_c} or {dec_packed_c}")

        # Create temp directory for build
        with tempfile.TemporaryDirectory() as tmpdir:
            tmpdir = Path(tmpdir)
            lib_path = tmpdir / "libdecision.so"

            # Compile to shared object
            # We need to expose decide_packed as a callable function
            # Build a minimal wrapper that allows Python ctypes to call it
            compile_cmd = [
                "gcc",
                "-O3",
                "-march=native",
                "-mprefer-vector-width=512",
                "-fPIC",
                "-shared",
                str(dec_packed_c),
                "-o",
                str(lib_path),
                "-lm",
            ]

            result = subprocess.run(compile_cmd, capture_output=True, text=True)
            if result.returncode != 0:
                raise RuntimeError(f"Compilation failed:\n{result.stderr}")

            # Load the shared library
            self._lib = ctypes.CDLL(str(lib_path))

            # Define the C function signature
            # void decide_packed(const uint16_t* in, uint8_t* out, size_t n)
            self._decide_fn = self._lib.decide_packed
            self._decide_fn.argtypes = [
                ctypes.POINTER(ctypes.c_uint16),
                ctypes.POINTER(ctypes.c_uint8),
                ctypes.c_size_t,
            ]
            self._decide_fn.restype = None

            # Keep lib_path alive (the ctypes lib is already loaded)
            self.lib_path = str(lib_path)
            print(f"[KERNEL] Compiled and loaded: {lib_path}")

    def evaluate(
        self, t: np.ndarray, r: np.ndarray, flags: np.ndarray = None
    ) -> np.ndarray:
        """Evaluate the decision rule on arrays of (t, r) pairs.

        Args:
            t: array of t values (0-127)
            r: array of r values (0-127)
            flags: array of flag bits (0-3), or None (treated as 0)

        Returns:
            numpy array of 1-bit decisions (0 or 1)
        """
        t = np.asarray(t, dtype=np.uint16)
        r = np.asarray(r, dtype=np.uint16)
        if flags is None:
            flags = np.zeros_like(t, dtype=np.uint16)
        else:
            flags = np.asarray(flags, dtype=np.uint16)

        # Encode state: bits [15:14] = flags, [13:7] = r, [6:0] = t
        # (matching pipeline.c src() hash generation)
        states = (flags << 14) | (r << 7) | t
        states = states.astype(np.uint16)

        n = len(states)
        out = np.zeros(n, dtype=np.uint8)

        # Call the C function
        self._decide_fn(
            np.ctypeslib.as_ctypes(states),
            np.ctypeslib.as_ctypes(out),
            ctypes.c_size_t(n),
        )

        return out

    def evaluate_numpy_states(self, states: np.ndarray) -> np.ndarray:
        """Evaluate raw 16-bit states directly.

        Args:
            states: array of 16-bit integers encoding (flags, r, t)

        Returns:
            array of 1-bit decisions
        """
        states = np.asarray(states, dtype=np.uint16)
        n = len(states)
        out = np.zeros(n, dtype=np.uint8)
        self._decide_fn(
            np.ctypeslib.as_ctypes(states),
            np.ctypeslib.as_ctypes(out),
            ctypes.c_size_t(n),
        )
        return out


def reference_decision(t: int, r: int, flags: int = 0) -> int:
    """Python reference implementation of the rule.

    Z = -1143 + 40*t - 32*r
    approve if Z > 0 and flags == 0
    """
    Z = -1143 + 40 * t - 32 * r
    return 1 if (Z > 0 and flags == 0) else 0


if __name__ == "__main__":
    # Quick test
    kernel = DecisionKernel()

    # Test a few known values
    t_vals = np.array([0, 29, 63, 100, 127], dtype=np.uint16)
    r_vals = np.array([0, 16, 32, 50, 127], dtype=np.uint16)

    decisions = kernel.evaluate(t_vals, r_vals)

    print("\n[TEST] Kernel decisions:")
    for i, (t, r, d) in enumerate(zip(t_vals, r_vals, decisions)):
        ref = reference_decision(int(t), int(r), 0)
        match = "✓" if d == ref else "✗"
        print(f"  t={t:3d} r={r:3d} kernel={d} ref={ref} {match}")

    # Full exhaustive test
    print("\n[TEST] Exhaustive 16-bit state check...")
    all_states = np.arange(65536, dtype=np.uint16)
    kernel_results = kernel.evaluate_numpy_states(all_states)

    mismatches = 0
    for state in all_states:
        t = int(state & 0x7F)
        r = int((state >> 7) & 0x7F)
        flags = int((state >> 14) & 0x3)

        expected = reference_decision(t, r, flags)
        actual = int(kernel_results[state])

        if expected != actual:
            mismatches += 1
            if mismatches <= 10:
                print(f"  MISMATCH at state={state} (t={t}, r={r}, flags={flags}): expected {expected}, got {actual}")

    print(f"  Total mismatches: {mismatches}/65536")
    if mismatches == 0:
        print("  ✓ KERNEL EXACT on all 65,536 states")
    else:
        raise AssertionError(f"Kernel failed exactness: {mismatches} mismatches")
