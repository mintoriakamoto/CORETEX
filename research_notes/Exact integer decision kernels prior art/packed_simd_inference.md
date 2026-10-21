# Packed, mask-based, and SIMD/GPU kernels for decision and binary-network inference: prior art

Verification legend: **[F]** = fetched and read (abstract page only, unless noted); **[S]** = search snippet only, not opened. No full-paper PDFs were read in this pass, so any table values from full papers are absent and listed as gaps.

## Q1. Published work using compare-to-mask or ballot-based packing of decision outputs

### Takeaway
I found the primitives documented (AVX-512 compare-into-mask, CUDA ballot) but no source in this pass that measures throughput or bandwidth of compare-to-mask or ballot packing of decision outputs for inference. This is a real gap in the search, not evidence that no such work exists.

### Cited Findings
- AVX-512 integer compare returns a `__mmask16` (16-bit mask) per 512-bit comparison; the family includes eq/ge/gt/le/lt/neq and masked forms, mapped to VPCMPD [S] — [Intel C++ Compiler Developer Guide, Intrinsics for Integer Comparison Operations](https://www.intel.com/content/www/us/en/docs/cpp-compiler/developer-guide-reference/2021-8/intrinsics-for-integer-comparison-operations.html). Note: the results were the 2021-8/2021-9 editions; Intel says a newer edition exists.
- Rust `core::arch::x86` mirrors describe `_mm512_cmp_epi32_mask` as taking two 512-bit integer vectors and a compile-time predicate, returning `__mmask16` [S] — [Rust docs, _mm512_cmp_epi32_mask](https://rust.docs.kernel.org/core/arch/x86/fn._mm512_cmp_epi32_mask.html). Signatures vary by Rust version; imm8 predicate values were not confirmed.
- CUDA `__ballot_sync(mask, predicate)` returns a 32-bit word where bit i is set when lane i's predicate is true [S] — [NVIDIA forum quoting the CUDA guide](https://forums.developer.nvidia.com/t/do-syncwarp-and-ballot-sync-protect-global-write-scheduling/279421). The official CUDA Programming Guide page was **not** retrieved; this is a secondary quote.
- Ballot does not imply a memory barrier; `__syncwarp()` is needed for ordering [S] — same forum source.
- HIP exposes warp ops only in `_sync` form; the `_sync` variants are the current ones [S] — [Ginkgo paper, arXiv 2011.08879](https://arxiv.org/pdf/2011.08879).
- Traccc code uses popcount of the ballot result to count true lanes and mask to compute per-lane compacted indices [S] — [Traccc sync.cuh](https://eic-code-browser.sdcc.bnl.gov/lxr/source/acts/Traccc/device/cuda/src/utils/sync.cuh). This is a code reference, not a measurement.

### Inferences
- Packing 32 (ballot) or 16 (AVX-512 mask) decisions into one word cuts output stores by 32x or 16x versus one byte or word per decision; this follows arithmetically from word size and is not a measured result.

### Gaps
- No paper found measuring throughput or bytes-moved for ballot-packed or mask-packed decision outputs. Next queries to try: "warp ballot compaction throughput", "bitmask SIMD decision tree evaluation", "QuickScorer AVX bitvector tree ensemble" (QuickScorer uses bitvectors and is the closest known prior art to mask-based tree evaluation; not yet searched).

## Q2. Binarized and LUT network inference papers: hardware throughput and measurement

### Takeaway
LogicNets, NeuraLUT, and DWN all report FPGA latency or throughput; LUT-GEMM reports GPU latency speedup on an LLM. Only the LogicNets abstract gives numbers that I read directly. Hardware device names and clock rates were not in the abstract pages I could read.

### Cited Findings
- LogicNets (Umuroglu et al., 2020): quantized neurons are truth tables, so trained networks convert to a netlist of truth tables mapped to pipelined FPGA circuits; cost grows exponentially with neuron fan-in, so the authors combine sparsity with low-bit activations [F] — [arXiv 2004.03021](https://arxiv.org/abs/2004.03021). Reports "less than 15 ns of inference latency" and "throughput in the hundreds of millions of inferences per second" [F, abstract]. Evaluated on high-energy physics and network intrusion tasks. Does **not** state bit-exact equivalence between netlist and quantized software model on the abstract page [F].
- NeuraLUT (Andronic and Constantinides, Imperial; arXiv 2403.00849): maps whole sub-networks into one LUT; full-precision FC layers with skip connections inside partitions, sparsity and quantization between partitions [F] — [arXiv 2403.00849](https://arxiv.org/abs/2403.00849). Reports up to 4.3x lower latency at the same accuracy versus prior work, on jet substructure tagging and MNIST; FPGA device, LUT count, clock, and throughput not on abstract page [F]. Bit-exactness not discussed [F].
- NeuraLUT-Assemble (arXiv 2504.00592): assembles sub-networks in tree structures for accuracy; released as open-source toolflow [S] — [arXiv 2504.00592](https://arxiv.org/pdf/2504.00592).
- SparseLUT (arXiv 2503.12829): connectivity improvement for LUT networks, up to 2.13% MNIST accuracy gain over random sparsity [S] — [arXiv 2503.12829](https://arxiv.org/abs/2503.12829v1).
- Differentiable Weightless Neural Networks (DWN; Bacellar et al., arXiv 2410.11112, ICML 2024): networks of interconnected lookup tables trained with Extended Finite Difference; evaluated on FPGA accelerator, low-power MCU, and ultra-low-cost chips [F] — [arXiv 2410.11112](https://arxiv.org/abs/2410.11112). Abstract claims superior latency, throughput, energy, and area versus SOTA on FPGA, but gives **no numeric values** [F]. Bit-exact or training-to-hardware equivalence verification not described on abstract page [F]. Code: github.com/alanbacellar/DWN [S].
- LUT-GEMM (Park et al., POSTECH/NAVER; arXiv 2206.09557): LUT-based quantized GEMM avoiding dequantization; reports 2.1x token-generation latency improvement versus OPTQ for OPT-175B at 3-bit on a single GPU [F] — [arXiv 2206.09557](https://arxiv.org/abs/2206.09557). GPU model not named on the abstract page [F].
- A 2025 survey of LUT-based DNNs on FPGAs (arXiv 2506.07367) covers LogicNets and related work [S] — [arXiv 2506.07367](https://arxiv.org/pdf/2506.07367).
- XNOR-Net and BNN (Rastegari et al. 2016; Courbariaux et al. 2016): not separately opened in this pass. Foundational; not verified here.

### Inferences
- Across the FPGA LUT papers, the headline metrics are latency (ns) and throughput (inferences/s), and the hardware is an FPGA rather than a GPU. Reported comparisons are against prior LUT or quantized baselines, not against a shared reference.
- LUT-GEMM is a GPU LLM result and is not comparable to the FPGA numbers.

### Gaps
- Full-paper tables (LUT counts, clock frequency, device, batch size, measurement method, accuracy) were not read for LogicNets, NeuraLUT, or DWN. Needed to answer "how do they measure it."
- XNOR-Net and BNN throughput numbers were not verified from the papers.

## Q3. Is output width (bits per decision written to memory) a bottleneck in published GPU inference work?

### Takeaway
Partly answered. The sources found say bit-packing reduces memory traffic, but none of the snippets directly isolates output-write width as the bottleneck or quantifies its effect.

### Cited Findings
- Bit-packing 1-bit values into 32-bit words is the basic step in a CUDA BNN implementation [S] — [Binarized CNNs for Efficient Inference on GPUs, arXiv 1808.00209](https://arxiv.org/pdf/1808.00209).
- SBNN fuses all layers into one kernel to avoid launch and release overhead; it targets launch overhead, not write bandwidth [S] — [SBNN, PNNL / GitHub uuudown/SBNN](https://github.com/uuudown/SBNN). The abstract notes BNN memory-access and storage savings but that GPU speedup was hard to show at small batch sizes [S, from search summary].
- XNOR-convolution GPU optimization reports up to 42.61x speedup at 3x3 kernel size [S] — [arXiv 2007.14178](https://arxiv.org/pdf/2007.14178). Baseline and hardware not checked.
- BitGNN reports 8-22x over prior binary GNN implementations on GPUs [S] — [arXiv 2305.02522](https://ar5iv.labs.arxiv.org/html/2305.02522).
- A vendor toolkit page says binary nets are often slower than FP32 on commodity GPUs and that the 32x figure is usually compression, not end-to-end latency [S, opinion; vendor source] — [PNNL / bnn-lab](https://pypi.org/project/bnn-lab/).

### Inferences
- The 32x storage reduction in packed-binary work is a memory-footprint figure. Whether output write width is the limiting factor for end-to-end latency is not established by these sources.

### Gaps
- No source found that measures effect of output bit-width on a GPU kernel's write bandwidth (e.g., 1 bit vs 8 bit vs 32 bit per decision). Suggested next queries: "BNN GPU memory bandwidth roofline", "packed output store coalescing CUDA".
- Triton-specific guidance on block size and atomic contention was not searched in this pass.

## Q4. Bit-exact agreement between a compiled integer kernel and a float reference over an exhaustive input domain

### Takeaway
Not answered. None of the sources read claims exhaustive bit-exact verification between compiled integer kernels and float references. LogicNets is the closest, and its abstract does not claim it.

### Cited Findings
- LogicNets abstract does not claim bit-exact netlist-to-software equivalence [F] — [arXiv 2004.03021](https://arxiv.org/abs/2004.03021).
- DWN abstract does not describe equivalence verification between training model and hardware [F] — [arXiv 2410.11112](https://arxiv.org/abs/2410.11112).
- NeuraLUT abstract does not discuss bit-exactness [F] — [arXiv 2403.00849](https://arxiv.org/abs/2403.00849).

### Inferences
- In the LUT-network literature, correctness is generally reported as accuracy on test sets, not as exhaustive bit equivalence. Absence in abstracts is weak evidence; full papers were not read.

### Gaps
- Exhaustive-domain bit-exact verification (e.g., enumerating all 2^n inputs of a small decision function) was not found in any source. Suggested next queries: "exhaustive equivalence checking quantized neural network hardware", "formal verification LUT neural network netlist", "bit-exact integer inference reference". Also check LogicNets' full text for a functional test of the netlist against the software model.

## Other gaps and limits
- Only 10 search and fetch calls were made. Most claims above are from abstracts or search snippets.
- No full paper PDFs were read; hardware throughput tables are missing.
- The official NVIDIA CUDA Programming Guide and the current Intel Intrinsics Guide were not fetched directly.
- Triton papers and docs on block-size and atomic contention were not searched.
- QuickScorer (bitvector tree evaluation) and XNOR-Net/BNN full papers are high-value next reads.
