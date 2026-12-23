# Serial experiments

[Figure 5](../article/GenSMax.pdf) uses the **full** run in the padding study. It measures consecutive calls on the longest prefix of complete groups. The remaining runs explore sensitivity to changes in the implementation and measurement protocol.

| Experiment | What changes | Results |
| --- | --- | --- |
| [Timing methods](timing_methods/curves.svg) | Interleaved steady clock, RDTSC and RDTSCP | [Summary](../data/clock_summary.csv) |
| [Storage strategies](storage_strategies/curves.svg) | Interleaved byte routines, all partials versus selected partials with runtime or fixed group size | [Summary](../data/scan_summary.csv) |
| [Padding](padding/curves.svg) | GCC -O3, complete groups or right-edge replication | [Summary](padding/summary.csv) · [Direction counts](padding/directions.csv) |
| [Vectorization](vectorization/curves.svg) | Same source with -fno-tree-vectorize | [Summary](vectorization/summary.csv) · [Direction counts](vectorization/directions.csv) |
| [Optimization levels](optimization_levels/curves.svg) | GCC -O0 | [Summary](optimization_levels/summary.csv) · [Direction counts](optimization_levels/directions.csv) |
| [Compiler comparison](compiler_comparison/curves.svg) | Short GCC and MSVC trials | [Summary](compiler_comparison/summary.csv) · [Direction counts](compiler_comparison/directions.csv) |

## Read the archive

From the repository root run `python -B supplementary/analyze.py` with Python 3.12. It checks the raw consecutive measurements and regenerates Figure 5, the CSV summaries, direction counts and SVG plots. The first two rows also use the summaries rebuilt by scan.py and timers.py in the [main guide](../REPRODUCE.md). Their raw intervals and harnesses remain under data/ and cpu/. The new studies use [serial.cpp](serial.cpp) and [pilot.cpp](pilot.cpp).

In each consecutive run, a CSV row records window length n, stride s, number of computed outputs m, zero-based repetition and elapsed TSC ticks. Divide ticks by m before summarizing. The experimental unit is a call over the entire line. Each function is checked against direct window maxima before and after the timed block. The records contain elapsed intervals only. All calls are kept. TSC ticks are not core cycles or nanoseconds.

- The **full** routine uses 100,000 random bytes, seed 2027 and complete groups. With G = floor(n/s) + 1 and M = floor((100000 − n)/s) + 1, it computes G floor(M/G) outputs. The **pad** routine clamps each read to the final sample and computes G ceil((100000 − n + s)/(sG)) outputs, including the extension. This may add a group even when M is a multiple of G.
- For each stride from 1 to 5, windows increase from s to 90. Each pair has 10 warm-ups and 1,000 consecutive timed calls. The thread uses the first allowed logical CPU (mask 1 in the archive), with above-normal process priority. Measurements use fenced RDTSC. Output files are written after the sweep.
- The optimization-level study includes an extra **full_repeat** run because another process was active during part of **full**. Keep the runs separate. They were collected in the order full, pad, full_repeat. Background load was not controlled across sessions.
- The short pilot uses 100 timed calls per pair. It covers n up to 90 for s = 1 and up to 30 otherwise. Its plot uses the common range through 30. The CSV covers all 200 pairs. **baseline** uses GCC with std::max, **ternary** uses GCC with the conditional operator, and **trial** uses MSVC with the conditional operator. Both compilers had optimizations disabled. The pilot omits padding.
- Quantiles use linear interpolation at (N − 1)p. P05 describes faster calls. It was selected after inspecting the data. The trimmed mean removes 5% from each end. The direction statistic compares the sign of each one-step change to the sign of the exact change at the same stride. A timing tie counts as a miss. A flat theoretical step is excluded from both denominators. Equal direction does not establish proportionality.

## Collect new measurements

Use a fresh measurements directory on Windows x86-64. Commands below run from the repository root. Create just the subdirectories you need. The command with the measurements argument analyzes only the runs present there and writes outputs there. It does not overwrite the archive. Each CSV must be absent before collecting a run. Do not run the timing programs concurrently.

For Figure 5 alone follow the [main guide](../REPRODUCE.md). The optional runs below use MSYS2 UCRT64 GCC 15.2.0. In PowerShell:

```powershell
New-Item -ItemType Directory -Force measurements/padding, measurements/vectorization, measurements/optimization_levels, measurements/compiler_comparison
g++ -O3 -march=native -std=c++17 supplementary/serial.cpp -o measurements/base.exe
./measurements/base.exe full measurements/padding/full.csv
./measurements/base.exe pad measurements/padding/pad.csv
g++ -O3 -march=native -fno-tree-vectorize -std=c++17 supplementary/serial.cpp -o measurements/scalar.exe
./measurements/scalar.exe full measurements/vectorization/full.csv
./measurements/scalar.exe pad measurements/vectorization/pad.csv
g++ -O0 -march=native -std=c++17 supplementary/serial.cpp -o measurements/debug.exe
./measurements/debug.exe full measurements/optimization_levels/full.csv
./measurements/debug.exe pad measurements/optimization_levels/pad.csv
./measurements/debug.exe full measurements/optimization_levels/full_repeat.csv
g++ -O0 -march=native -std=c++17 supplementary/pilot.cpp -o measurements/std.exe
./measurements/std.exe measurements/compiler_comparison/baseline.csv
g++ -O0 -march=native -std=c++17 -DTERNARY supplementary/pilot.cpp -o measurements/ternary.exe
./measurements/ternary.exe measurements/compiler_comparison/ternary.csv
python -B supplementary/analyze.py measurements
```

To inspect the generated merge loop, compare `objdump -d -C -Mintel measurements/base.exe` and the corresponding scalar executable. Search within full and padded for vpmaxub. The recorded optimized build used 16-byte and 8-byte blocks at unit stride. A later compiler may emit different instructions.

For the MSVC pilot open an x64 Developer Command Prompt using v142 (recorded compiler 19.29.30159). From the repository root, after creating measurements/compiler_comparison:

```bat
cl /std:c++17 /EHsc /Od /RTC1 /MDd /Zi /DTERNARY /Fo:measurements/pilot.obj /Fd:measurements/pilot.pdb supplementary/pilot.cpp /Fe:measurements/trial.exe
measurements\trial.exe measurements\compiler_comparison\trial.csv
python -B supplementary/analyze.py measurements
```

The historical thesis PDF documents the original results. These experiments use independent implementations. They do not reconstruct the exact executable behind the thesis curves.