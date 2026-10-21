# Verification and Synthesis of Small Decision Rules and Lookup Tables: Prior Art

Marking convention: **[R]** = read in a fetched page or full search excerpt this session. **[S]** = search snippet or abstract-level metadata only. **[K]** = background knowledge, not checked this session.

Coverage note: Firecrawl hit its rate limit after about 13 calls, so several planned checks (Bryant 1986, exhaustive-enumeration tools for threshold rules, Cedar SMT-compiler paper body, OPA/Rego formal-verification work beyond docs) were not completed. These are listed under Gaps.

## Q1. Tools or papers that verify integer linear threshold rules over bounded inputs (exhaustive enumeration, BDD, SAT)

### Takeaway
The closest published work is on compiling linear threshold functions (LTFs) into BDDs for verification, not on checking production rules. I found no dedicated tool this session that exhaustively verifies integer threshold rules against a spec at a stated input size.

### Cited Findings
- Boosting-based construction of BDDs for LTFs, with an application to verifying neural networks. Converting an n-variable LTF to an ordered BDD by the prior method takes O(n·2^(n²)) time and yields a BDD of size O(2^(n²)); the new method takes O(2^n · poly(1/ρ)) time and yields size O(n²ρ⁻⁴·…) for margin ρ. [S] arXiv:2306.05211 (Boosting-based Construction of BDDs for Linear Threshold Functions and Its Application to Verification of Neural Networks). The abstract snippet is partly garbled in the exponents; treat exact bounds as needing the PDF. The paper's stated use is verification of neural networks by converting each neuron to a BDD.
- Enumeration of linear threshold functions and threshold-function encoding: "Enumeration of linear threshold functions from the lattice of hyperplane intersections" [S] PubMed ID 18249812, and "On encoding and enumerating threshold functions" [S] PubMed ID 15384519. Authors and venues were not retrieved; these are enumeration methods over binary inputs, not verifiers.
- "Implementations of two Algorithms for the Threshold Synthesis Problem" [S] arXiv:2301.03667. Targets linear pseudo-Boolean constraints a₁ℓ₁+…+aₘℓₘ ≥ d over literals, i.e., integer threshold rules over Boolean inputs. Abstract not read.
- "Specifying a positive threshold function via extremal points" [S] arXiv:1706.01747. Theory of minimal specifying sets for threshold functions.
- Verification of threshold-guarded distributed algorithms (parameterized, SMT-based): "Para²" [S] PMC6959411; TACO toolsuite for threshold automata [S] arXiv:2605.06118. These verify threshold conditions in protocols, a different problem from bounded decision rules.

### Inferences
- Exact checking of an integer threshold rule over bounded inputs is straightforward by enumeration or by building a BDD, and the LTF-to-BDD literature gives the size/time tradeoff. For small inputs (say ≤ 2^20 points) enumeration is the simplest exhaustive check. This inference is mine, not from a source.
- For the decision-kernel use case, the relevant prior art is the LTF-to-BDD line plus the threshold-synthesis line (2301.03667), not the protocol verifiers.

### Gaps
- No tool was found this session that states a verified input size for integer threshold rules. Not checked: SAT-based pseudo-Boolean verifiers (e.g., PB encoders in SAT competitions), Z3/CVC5 linear arithmetic benchmarks, and the full text of 2306.05211 for measured runtimes.

## Q2. Standard prior art for compiling decision tables or threshold functions to BDDs or LUT networks

### Takeaway
Bryant's BDD work is the standard reference [K, not re-verified]. The recent FPGA LUT-mapping literature is active, and the LUT-table compression papers are the closest to decision tables. I did not get size or speed figures from a primary source for decision tables specifically.

### Cited Findings
- Bryant, "Graph-based algorithms for Boolean function manipulation," IEEE Transactions on Computers, 1986 [K]. The search for a confirming source was rate-limited and not completed.
- Compressing ACAS-Xu lookup tables with BDDs. [R, abstract page] arXiv:2604.27008. Claims the BDD form is "canonical, deterministic, and fully equivalent to the original tables," that verification is cast as BDD operations and emptiness checks, and that counterexamples are produced when a property fails. Reports "significantly reduced" memory and "predictable, low-latency" execution. Gives **no numbers** in the abstract. Does not say whether equivalence was checked exhaustively against the original tables. This is the closest match to a certified LUT with a BDD artifact.
- ReducedLUT: table decomposition with "don't care" conditions for LUTs in neural networks [S] arXiv:2412.18579.
- Ashenhurst–Curtis decomposition for delay-driven LUT mapping [S] arXiv:2406.06241.
- Fast iterative dual-output-aware LUT mapping for fracturable FPGA architectures [S] arXiv:2607.22756. Reports 34.96% and 23.39% LUT-area reductions versus vanilla ABC on the EPFL benchmarks under two architecture models; 15.8× speedup over the best prior method. Benchmark-level figures, not decision-table figures.
- Lookup-table-based neural networks on FPGAs (NeuraLUT, LUTNet, PolyLUT-Add) [S] arXiv:2403.00849, arXiv:1910.12625, arXiv:2406.04910. These compile truth tables of neurons to LUTs; the survey is arXiv:2506.07367 [S].
- Boosting-based BDD for LTFs [S] arXiv:2306.05211 (see Q1).

### Inferences
- The standard flow for a small threshold or decision table is: enumerate or BDD-construct the truth table, then map to LUTs with ABC-style mapping. The LUT-mapping papers report results on EPFL benchmarks, not on decision tables.
- ACAS-Xu lookup-table compression with BDDs is the nearest precedent for "a compiled decision table with an equivalence claim." Its verification method is the point to check in the full PDF.

### Gaps
- No size or speed numbers for compiling integer decision tables or threshold rules to BDD or LUT in a primary source this session.
- Bryant 1986 and Knuth's TAOCP volume 4A BDD discussion were not verified.

## Q3. Published systems that pair a compiled decision artifact with a shipped exhaustive proof log that a third party can re-run

### Takeaway
I found no system this session that ships a re-runnable exhaustive proof log for a compiled decision artifact. The closest items certify SAT or model-checking results, not decision tables.

### Cited Findings
- Generating extended resolution proofs with a BDD-based SAT solver. [S] arXiv:2105.00885 (Biere, Jussila, Sinz 2006 observation extended). BDD construction steps are encoded as extended-resolution steps, so an UNSAT claim comes with a checkable proof that does not require trusting the BDD package. Demonstrated on parity, Urquhart, mutilated chessboard, and pigeonhole formulas.
- iSMC: BDD-based symbolic model checker with interactive certification [S] arXiv:2605.03705. Certification is probabilistic (interactive proof system), guaranteeing correctness "with high probability chosen by the user," not an exhaustive log.
- AWS Cedar: the Lean model and proofs are checkable by anyone with Lean, so the proofs are re-runnable, but they cover the Cedar engine, not a compiled policy artifact. [R] arXiv:2407.01688 (How We Built Cedar: A Verification-Guided Approach, Cutler et al.). Reports the Lean proofs take "about 3 minutes" to check all proofs and compile models; four bugs found during validator soundness work; Lean models ~10× smaller than Rust production code (AWS blog [S]).

### Inferences
- The re-runnable-proof pattern exists (Lean for Cedar; extended-resolution certificates for BDD-based SAT). Pairing that pattern with a compiled decision table is not shown in any source I read.

### Gaps
- Search for "certified LUT", "proof-carrying decision table", and "FPGA bitstream equivalence proof" was not completed. Check LEC/miter work (e.g., arXiv:2607.07164 Miter-Aware LUT Mapping [S]) as a possible source of checkable equivalence logs.

## Q4. Where OPA (Rego), AWS Cedar, and DMN stop short of exhaustive checking

### Cedar
- [R] Cedar's design "has been finely balanced to allow for a sound and complete logical encoding, which enables precise policy analysis" (arXiv:2403.04651, Cutler et al., cs.PL, March 2024, 15 authors). Cedar's symbolic compiler encodes policies to SMT-LIB, and an UNSAT answer proves two policy sets equivalent [R, arXiv:2407.01688]. This is exhaustive over the encoded semantics, not over concrete inputs.
- [R] The validator checks policies against a schema statically; if it accepts, evaluation will not raise type errors for conforming requests [arXiv:2407.01688].
- Stops short: the Lean proofs cover the engine and validator, not a particular policy set, and the SMT encoding is an analysis tool, not a shipped artifact.

### OPA / Rego
- [S] OPA's policy-testing docs describe example-based unit tests (`opa test`), with a coverage flag and mocking [openpolicyagent.org/docs/policy-testing]. These are not exhaustive checks.
- [S] Rego's policy-language docs note that variables are existentially quantified and that "for all" needs an explicit construct [openpolicyagent.org/docs/policy-language]. This is a semantics gotcha, not a verification tool.
- [S] AWS migration guidance compares Rego and Cedar rules [aws.amazon.com/blogs/security] and does not describe verification.
- Stops short: no exhaustive or SMT-based checker for Rego was found this session.

### DMN decision tables
- [R] Calvanese, Dumas, Laurson, Maggi, Montali, Teinemaa, "Semantics and Analysis of DMN Decision Tables," arXiv:1603.07466 (cs.SE, March 2016; submitted to BPM 2016). Gives formal semantics and scalable algorithms for detecting overlapping and missing rules, using a geometric interpretation of tables. Implemented in an open-source DMN editor and tested on large credit-lending tables. Complexity bounds not stated in the page read.
- [S] Same authors, "Semantics, Analysis and Simplification of DMN Decision Tables," ScienceDirect (pii S0306437916306330). The journal version. Venue not confirmed; the pii prefix suggests Information Systems.
- [S] Trisotech: completeness holds only if input domains are enumerated or constrained (hit policy docs).
- [S] Enterprise Architect validation: reports overlaps and missing rules in a table [modeler.org.cn].
- Stops short: analysis covers hit-policy consistency of rules, not arbitrary integer thresholds, and gives no proof artifact.

### Inferences
- All three stop at either example-based tests (OPA), SMT analysis without a shipped proof (Cedar), or geometric overlap/gap detection without a re-runnable certificate (DMN).

### Gaps
- Could not read the DMN paper's complexity results or the Cedar SMT-compiler paper body.
- Did not check OPA's roadmap for SMT-based verification, nor the Regorus/Rust Rego implementations.

## Source list (for the report writer)
- arXiv:2306.05211 Boosting-based BDD for LTFs [S]
- arXiv:2301.03667 Threshold synthesis implementations [S]
- arXiv:2604.27008 Compressing ACAS-Xu LUTs with BDDs [R, abstract]
- arXiv:2105.00885 BDD-based extended-resolution proofs [S]
- arXiv:2605.03705 iSMC interactive certification [S]
- arXiv:2407.01688 How We Built Cedar [R]
- arXiv:2403.04651 Cedar language paper, Cutler et al. [R, abstract]
- arXiv:1603.07466 DMN decision table semantics, Calvanese et al. [R, abstract]
- arXiv:2607.22756 Dual-output LUT mapping [S]
- arXiv:2412.18579 ReducedLUT [S]
- openpolicyagent.org/docs/policy-testing and /policy-language [S]
- lean-lang.org/use-cases/cedar [S]

## Top gaps to fill next
1. Bryant 1986 and a primary source for BDD size/time on threshold functions.
2. Measured runtimes or sizes for LTF-to-BDD (full text of 2306.05211) and for ACAS-Xu LUT BDDs (full text of 2604.27008), including how equivalence was checked.
3. Exhaustive or SAT/pseudo-Boolean verifiers for integer threshold rules, with stated input sizes.
4. Any published decision artifact shipped with a re-runnable proof log (search: "proof-carrying", "certified LUT", "certificate checker equivalence").
