# C. elegans data audit (2026-10-21), before any pre-registration

Sources checked (no data committed to this repo):

- 2411.12091, Simeon et al., "Homogenized C. elegans Neural Activity and Connectivity Data". Preprint; data on HuggingFace.
- HuggingFace qsimeon/celegans_neural_data: license MIT. File worm_data_short.parquet, 42,798 rows, 577 worms, 12 source studies (Leifer2023, Flavell2023, Yemini2021, Lin2023, Nichols2017, Venkatachalam2024, Nejatbakhsh2020, Kaplan2020, Skora2018, Kato2015, Dag2023, Uzel2022).
- Columns: calcium traces (original and resampled), neuron labels, time, worm id, labeled-neuron flag, preprocessing methods. No behavior column.
- Dataset card: no mention of behavior, locomotion, velocity or stimulus. Behavior is not in the homogenized file.
- HuggingFace qsimeon/celegans_connectome_data: license MIT. Connectome matrices (consensus, several annotation sources), includes graph tensors.

Finding: the pre-registered behavior target (forward-reversal switching) cannot be tested from the homogenized file. Behavior labels, if any exist, are in the original source studies (for example Kato2015 and Flavell2023 are behavior-related), not in this compilation.

Consequence: the test needs one of
(a) the original behavior-linked studies with labeled locomotion, or
(b) a behavior-free target, such as predicting a neuron's calcium response from the connectome and a stimulus (a neural-prediction test, which the data does support).

Not yet decided. No pre-registration written.
