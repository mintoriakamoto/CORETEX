# Literature ledger (2026-10-21)

Status key: FULL = full text read by the agent; ABS = abstract only; PART = partial read; TODO = not read.
Relevance: H = directly bears on a hypothesis in AGENTS.md; C = context; X = low.

| id | paper | status | rel | what it bears on |
|---|---|---|---|---|
| 2505.19932 | Logic Gate NNs are good for verification (ISTA) | FULL | H | exact SAT verification of gate networks; closest prior art for the exact-check claim |
| 2605.29537 | Complexity of verifying quantized FNNs | FULL | H | complexity classes; corrects the 40-bit brute-force limit |
| 2609.33747 | Task-aware discretization of DLGNs | FULL (main text) | H | argmax vs task-aware selection; hardening gap (H1, H10) |
| 2610.21825 | Compiling multi-threshold operators (Paderborn) | FULL (main text) | H | learned thresholds as QAT; basis for H12 |
| 2610.01069 | Overcoming kernel redundancy for logic gate networks | PART (abstract, intro, results grep) | H | redundancy pruning; basis for item 3 |
| 2610.13018 | FlyHack: stress-testing connectome models | PART (abstract, intro) | H | controls for the connectome test |
| 2411.12091 | Homogenized C. elegans neural data | ABS (+ data audit) | H | data source; no behavior labels |
| 2412.14498 | Diverging connectome and signaling network | TODO | H | connectome vs signaling (worm test) |
| 2501.00278 | Biophysical network reproduces premotor dynamics | TODO | H | behavioral target for worm test |
| 2311.07117 | Olfactory learning navigation in C. elegans | TODO | C | behavior data source |
| 2609.09254 | DiffLUT-Net | ABS | H | LUT training with learnable connectivity |
| 2607.09399 | Fully trainable DLGNs and LUT networks | ABS | H | trains connections and tables |
| 2609.33747 companions: 2602.07400 BitLogic, 2604.22293 HGQ-LUT | ABS | H | LUT-aware training |
| 2412.18579 | ReducedLUT, don't-care decomposition | ABS | H | table compression test |
| 2503.12829 | SparseLUT | ABS | H | sparse connectivity for LUT nets |
| 2210.08277 | Deep differentiable logic gate networks | ABS | H | base method |
| 2004.03021 | LogicNets | ABS | C | FPGA latency reference |
| 2601.09773 | LUT-DNN architecture and connectivity | ABS | C | connectivity optimization |
| 2609.32854 | LGN / LUTN ECG classifiers | ABS | C | clinical-like real task |
| 2607.18149 | Diff-logic EEG on edge | ABS | C | real task |
| 2509.25933 | Scalability limits of DLGNs (MNIST to ImageNet) | ABS | H | where gate networks stop scaling |
| 2512.15251 | Thermometer encoding in DWN accelerators | ABS | C | input encoding |
| 2606.18918 | Robustness verification of BNNs complexity | ABS | H | complexity for binary nets |
| 2510.01525 | Integer programming for BNN verification | ABS | H | exact verification method |
| 2312.12679 | Efficient verification of quantized NNs | ABS | H | verification of integer nets |
| 2004.09602 | Integer quantization for inference | ABS | H | standard reference |
| 2510.23389 | Floating-point NN verification | ABS | C | float vs integer semantics |
| 2609.27242 | LLMs + genetic search for ARC-AGI-2 | ABS | H | genetic search (H11) |
| 2511.14761 | ARC is a vision problem | ABS | X | |
| 2606.12316 | Composable world models for ARC | ABS | X | |
| 2610.10014 | Drosophila whole-connectome learns tasks | ABS | C | connectome-trained model |
| 2610.25424 | C. elegans on Loihi-2 | ABS | C | hardware simulation |
| 2610.13660 | Pretraining and TTT budgets for ARC | ABS | C | fair-comparison protocol |
| 2603.13372 | Living survey of ARC (82 approaches) | ABS | C | survey |
| 2411.08706 | Searching latent program spaces | ABS | C | program search |

Not yet read in full (TODO for the next batch): 2610.10014, 2412.14498, 2501.00278, 2609.27242, and every ABS row marked H.
Reading the full set would take several more sessions; the next batch should be the H rows marked ABS, in order: 2609.09254, 2607.09399, 2412.18579, 2503.12829, 2509.25933, 2609.27242.
