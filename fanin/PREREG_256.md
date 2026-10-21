# Pre-registration: fan-in-16, 256 hidden neurons (2026-10-21)
Same gate as fanin/PREREG.md, width 256 instead of 128. Exhaustive per-neuron check over all 256 neurons
(256 x 65,536 = 16.8M patterns). PASS: 0 table mismatches, composition disagreement <= 1%, mean accuracy gap to
dense MLP-64 within 3 points. Must-fail as before. Width fixed before running.
