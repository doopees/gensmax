# Change notes

## 1.0.1

- Clarified the mathematical contributions, original implementations and proposed group parallelism in the 2021 thesis. Specified the scope of AI assistance in the follow-up work. The algorithms, data and reported results are unchanged.

## 1.0.0

- Aligned the CPU and GPU panels of Figure 6 by comparison saving and included both runs in the figure data.

- Derived the exact change in comparisons at stride boundaries and revised the serial interpretation.
- Rebuilt Figure 5 from archived consecutive calls. Added the fifth percentile alongside the median, the sign comparison, and sensitivity studies for compiler options, padding and storage.
- Preserved the thesis PDF, GPU code, paired data and library measurements from 0.5.0. This release reports existing experiments.

## 0.5.0

- Focused Figure 5 on the comparison model and a uniform serial scan. The supplementary table and implementation comparisons remain reproducible from the same archived measurements.
- No new benchmarks. All timing data are unchanged from 0.4.0.

## 0.4.0

- Reconstructed the full running-maximum storage strategy independently. Compared it with runtime and compile-time group sizes using the same byte representation, complete groups and counter.
- Added 1,320,000 raw measurements, per-case summaries and reproducible Figure 5 panels. Previous timer and library data remain available.
- No legacy executable or GPU benchmark was run for this revision.

## 0.3.0

- Added a controlled CPU comparison across three clocks and two implementations, including compressed raw intervals and quartiles.
- Revised the work and span model, relative savings bound, and semilattice discussion. The paired figure now shows mean savings and run-to-run range.
- Retained all earlier timing data. No new GPU measurements.

## 0.2.0

- Added a 440-case serial sweep and matched CPU and GPU studies of 45 pairs.
- Included the revised manuscript, plots and the locally compiled 2021 thesis.
- Preserved original library timings and separated the new experiments.
