# Copyright © 2026 Jonathan Cook. All rights reserved.
# CORETEX Decision Compiler - Patent Pending

"""Production Decision Compiler with GPU acceleration and REST API.

Core modules:
- decision_compiler: Feature selection, boundary derivation, LUT enumeration, packing
- triton_kernel: GPU-accelerated decision evaluation with Triton
- verification: Bit-exact CPU/GPU verification
- rest_api: Flask deployment interface
- benchmarks: Performance measurement harness
"""

__version__ = "1.0.0"
__author__ = "CORETEX Contributors"

from .decision_compiler import DecisionCompiler
from .triton_kernel import TritonKernel

__all__ = ["DecisionCompiler", "TritonKernel"]
