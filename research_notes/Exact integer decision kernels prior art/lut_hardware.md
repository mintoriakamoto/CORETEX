# LUT-based and table-based inference hardware and systems: prior art

Verification labels: **[V]** = read the source page (abstract or body). **[S]** = search-result snippet or secondary aggregator only, not opened. **[U]** = unverified recollection, no source retrieved.

Search tool rate-limited twice (Firecrawl 429), so coverage is partial. Gaps are listed per section.

## 1. FPGA LUT networks (neurons mapped directly to LUTs)

### Takeaway
Published FPGA LUT-network work reports sub-20 ns latency and hundreds of millions of inferences per second for small jet-tagging / intrusion-detection MLPs. Results are for small networks on Xilinx/AMD parts, and the cited numbers come from different papers and setups, so they are not directly comparable.

### Cited Findings
- LogicNets (Umuroglu et al., arXiv 2004.03021, 2020): quantized neurons with low-bit activations are converted to netlists of truth tables, one per neuron, and placed on one FPGA. Reports "less than 15 ns of inference latency and throughput in the hundreds of millions of inferences per second" on high-energy-physics jet and network intrusion tasks. The abstract names the LUT cost trade-off: truth-table size grows exponentially with neuron fan-in, so the method limits fan-in with sparsity and low-bit activations. [V] — [LogicNets arXiv abstract](https://arxiv.org/abs/2004.03021)
- PolyLUT (Andronic and Constantinides, arXiv 2309.02334; ICFPT 2023): each neuron is a multivariate polynomial evaluated inside LUTs. The paper claims the same accuracy with fewer layers of soft logic, and "significant latency and area improvements" on intrusion detection, CERN jet identification, and MNIST. The abstract gives no numeric latency. [V] — [PolyLUT arXiv abstract](https://arxiv.org/abs/2309.02334)
- PolyLUT vs LogicNets: 1.44x and 2x latency reduction (intrusion detection), and 19.38x vs FINN on MNIST. [S] — [PolyLUT arXiv](https://arxiv.org/pdf/2309.02334) (search snippet; figures not checked in the body)
- PolyLUT-Add (arXiv 2406.04910): LUT reduction 1.3-7.7x and latency reduction 1.2-2.2x at similar accuracy. [S] — [PolyLUT-Add](https://arxiv.org/html/2406.04910v1)
- NeuraLUT (Andronic and Constantinides, 2024): absorbs small sub-networks into larger L-LUTs. Original paper not retrieved. [S] only that it exists and what it claims, via a citing source.
- Secondary comparison, jet-substructure-style MLPs (FPGN paper, arXiv 2607.08427): PolyLUT 75.1% accuracy, 236,541 LUTs, 235 MHz, 21.0 ns; NeuraLUT 75.0%, 92,357 LUTs, 368 MHz, 14.0 ns. Recent preprint, not checked against the original NeuraLUT paper. [S] — [FPGN arXiv](https://arxiv.org/pdf/2607.08427)
- NeuraLUT-Assemble (arXiv 2504.00592): reported as 98.6% MNIST, 5,037 LUTs, 2.2 ns, vs PolyLUT (D=4) 96%, 70,673 LUTs, 16 ns. Figures come from an aggregator summary, not the paper. [S] — [NeuraLUT-Assemble](https://arxiv.org/pdf/2504.00592)
- Differentiable LUT training with learnable connectivity (arXiv 2609.09254) and CascadeLUT (arXiv 2608.00720) exist as recent follow-ups. Not read. [S]

### Inferences
- In these systems the "table" is the neuron itself, so memory footprint is the LUT count, not stored weights. Scaling to large networks is limited by LUT count (exponential in fan-in), which is why the papers add sparsity and fan-in control.
- The sub-20 ns latency figures come from a few pipeline stages of LUT and routing delay on a fully unrolled datapath. They are not a per-batch throughput for large models.

### Gaps
- No NeuraLUT body or table was read, so NeuraLUT's own latency and LUT numbers are unverified.
- No ASIC LUT-network results were found (for example, LUT-based neural processors or table-based ASICs). Not searched.
- No energy numbers for FPGA LUT networks were found.

## 2. Table-based (LUT-GEMM / table-lookup) inference on CPUs, NPUs and caches

### Takeaway
Table-lookup kernels for low-bit LLM matmul (T-MAC, T-MAN, Vec-LUT) and cache-level LUT designs (LUT-NN, LUTIN, processing-in-cache) report speedups of 1.4x to 4x, and up to ~70-84% energy reduction, against optimized baselines on edge devices. The energy and speedup claims come from different hardware and baselines.

### Cited Findings
- T-MAC (Microsoft, arXiv 2407.00088; ACM DOI 10.1145/3689031.3696099, venue not checked): table lookup for bit-serial low-bit LLM weights on CPU. Reports 30 tok/s single-core and 71 tok/s eight-core for BitNet-b1.58-3B on M2-Ultra, 11 tok/s on Raspberry Pi 5, up to 4x throughput and 70% lower energy vs llama.cpp. [S] — [T-MAC arXiv](https://arxiv.org/abs/2407.00088)
- T-MAC repo: on Surface Laptop 7, 3B BitNet reaches 20 tok/s single core and 48 tok/s on four cores, 4-5x over llama.cpp; figures are from a newer llama.cpp. [S] — [microsoft/T-MAC](https://github.com/microsoft/T-MAC)
- Independent survey numbers for Llama2-7B 4-bit on M2-Ultra: 10 tok/s single core, 38 tok/s eight cores, 3 tok/s on Raspberry Pi 5 (lower than the T-MAC paper's Llama figures). [S] — [arXiv 2410.04466](https://arxiv.org/html/2410.04466v3)
- LUT-NN (arXiv 2302.03213; MSR): codebooks at KB scale (can sit in L2 on mobile), precomputed tables at MB scale (L3). Reports cut FLOPs, model size, latency, memory and power, power reduced up to 41.7%. [S] — [LUT-NN arXiv](https://arxiv.org/pdf/2302.03213)
- LUTIN (Shi-Zhe Lin et al., ACM DOI 10.1145/3665314.3670804): restricts LUT size and lower bit-widths to fit end-user CPU caches; up to 2.34x latency and 2.04x energy efficiency vs full-precision. [S] — [LUTIN ACM DL](https://dl.acm.org/doi/pdf/10.1145/3665314.3670804)
- Look-up-table based processing-in-cache (Ramanathan, Kalsi et al.; MICRO-53 paper and IEEE 9251975): a LUT-based in-cache design avoids repeated bitline access; 1.72x performance and 3.14x lower energy than a prior processing-in-cache design. [S] — [IEEE Xplore 9251975](https://ieeexplore.ieee.org/document/9251975/)
- T-MAN (arXiv 2511.11248): table lookup on mobile NPUs; 1.4x (prefill) and 3.1x (decode) speedup, 84% energy saving vs baseline NPU methods. [S] — [T-MAN](https://arxiv.org/html/2511.11248)
- Vec-LUT (arXiv 2512.06443): notes that scalar LUT underuses memory bandwidth in parallel inference, and that tile sizes should keep the table under L1 size. [S] — [Vec-LUT](https://arxiv.org/pdf/2512.06443)
- A single secondhand reference puts an L1-resident lookup at under 0.5 mW per lookup vs 1 mW for specialized circuits. Unverified. [S] — [ResearchGate listing](https://www.researchgate.net/publication/346863986_Look-Up_Table_based_Energy_Efficient_Processing_in_Cache_Support_for_Neural_Network_Acceleration)

### Inferences
- The cache-residency argument in the papers is about table size vs cache level (KB in L1/L2, MB in L3), not a measured latency cliff. No paper found measures L1/L2 latency cliffs for table-based inference directly. That remains a gap.

### Gaps
- No paper found that measures L1, L2 or L3 latency cliffs for lookup-based inference with cycle counts. Searches returned none. The claim that tables should fit L1 is a design rule from these papers, not a measurement.
- Horowitz (ISSCC 2014) energy-per-operation table (memory access vs arithmetic energy) was not retrieved in this session. Not cited here as verified.

## 3. Processing-in-memory: UPMEM

### Takeaway
UPMEM's real hardware is memory-rich and compute-weak. The PrIM study reports that the DPUs are fundamentally compute-bound, which cuts against a simple "PIM fixes memory-bound inference" story for arithmetic-heavy kernels, and supports it only for low-precision, low-arithmetic workloads.

### Cited Findings
- PrIM (Gómez-Luna et al., arXiv 2105.03814; v7 May 2022; venue not checked): first characterization of real UPMEM hardware. Microbenchmarks cover compute throughput and memory bandwidth; PrIM is 16 workloads including neural networks. The abstract frames neural networks as memory-bound, with data movement the bottleneck. [V] — [PrIM arXiv abstract](https://arxiv.org/abs/2105.03814)
- Search snippet from the PrIM paper: 2,556-DPU system with each DPU at 267 MHz; ~700 MB/s per DPU (534 MB/s in a 640-DPU system); ~1.7 TB/s aggregate across 2,556 DPUs. Snippet says PrIM finds the architecture compute-bound, with 10 of 16 kernels beating a Titan V GPU by 2.54x on average under memory-bound, low-precision conditions. Figures are not checked in the body; treat as [S]. — [PrIM PDF](https://arxiv.org/pdf/2105.03814)
- Integer add is one cycle per DPU; integer multiply and divide take up to 32 cycles; floating point is software-emulated (tens to ~2,000 cycles). [S] — same search result.
- Clock rates in other summaries vary (267, 350, 400, 450 MHz) by configuration. [S]

### Inferences
- The UPMEM result supports a narrower claim: PIM helps when arithmetic per byte is low (GEMV at low precision, lookups), and fails for arithmetic-heavy kernels. It does not show that all inference is bandwidth-bound.

### Gaps
- No verified peak GOPS or measured LLM-inference numbers on UPMEM were retrieved.
- Newer UPMEM software work (arXiv 2510.15927, "UPMEM Unleashed") was seen only as a title. Not read.

## 4. Processing-in-memory: Samsung HBM-PIM and related

### Takeaway
Samsung's HBM2-PIM (Aquabolt-XL) reports large gains on memory-bound GEMV and speech workloads on a GPU system, with energy reductions over 60%. The numbers come from Samsung and collaborators and were not checked against the full papers.

### Cited Findings
- "Hardware Architecture and Software Stack for PIM Based on Commercial DRAM Technology" (ISCA 2021, DOI 10.1109/ISCA52012.2021.00013; authors not confirmed in snippet): snippet says PIM cuts energy per bit transferred by 3.5x. [S] — [ACM DL](https://dl.acm.org/doi/10.1109/ISCA52012.2021.00013)
- Kim et al., IEEE Micro 2022 (Aquabolt-XL HBM2-PIM with GPU): microkernel GEMV improved 8.9x and speech recognition 3.5x, energy reduced by over 60%. Simulated LP5-PIM transformer speech: 2.3x speedup, 86% energy reduction. AXDIMM: 80% performance gain, 42.6% energy saving. Read from a summary page (FAST lab), not the paper. [S] — [IEEE Micro DOI 10.1109/MM.2022.3164651](https://doi.org/10.1109/MM.2022.3164651)
- Samsung press release: HBM-PIM with Xilinx Alveo accelerator boosts overall system performance 2.5x and reduces energy. [S] — [Samsung news](https://news.samsung.com/us/samsung-hbm-pim-in-memory-processing-wider-range-applications/)

### Inferences
- Reported PIM gains for memory-bound kernels (GEMV, 8.9x kernel-level) are much larger than end-to-end gains (2.5x to 3.5x). The gap is what the bandwidth-bound claim should be checked against: kernel speedups are measured on memory-bound kernels, end-to-end gains dilute them.

### Gaps
- No verified LLM end-to-end numbers on HBM-PIM were retrieved.
- Samsung HBM-PIM benchmarks versus GPUs were not checked against the papers' baseline configurations.

## 5. Does PIM evidence support "inference is bandwidth-bound"?

### Takeaway
Partially. PIM papers and the T-MAC/T-MAN results support memory-bound behaviour for low-bit and GEMV inference. UPMEM's PrIM results show compute limits, so the bound depends on precision and arithmetic intensity.

### Inferences
- The claim holds for batch-1 decode with GEMV at low precision. It does not hold for high-batch prefill or arithmetic-heavy kernels, where the PrIM results show UPMEM is compute-limited.

### Gaps
- Energy numbers for table vs arithmetic inference were only partly found (secondhand 0.5 mW vs 1 mW, and the T-MAC/T-MAN energy claims). No head-to-head study of table vs arithmetic energy on the same silicon was found.

## 6. Source notes and limits
- Sources read in full or in abstract: LogicNets arXiv abstract, PolyLUT arXiv abstract, PrIM arXiv abstract.
- All other numeric claims are [S] (search snippets or secondary summaries).
- Not searched: ASIC LUT or table accelerators beyond the snippets above, Horowitz energy table, the NeuraLUT original, and HBM-PIM and T-MAC primary papers in full.
- Follow-up: fetch arXiv 2407.00088 (T-MAC), 2302.03213 (LUT-NN), 2309.02334 body (PolyLUT numbers), and the NeuraLUT paper; search for cycle-level L1/L2 latency measurements of table lookup; retrieve Horowitz ISSCC 2014.
