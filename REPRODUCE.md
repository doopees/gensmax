# Reproducibility guide

Run commands from the repository root. Use Python 3.12 without the -O switch. Preserve the raw data. The scripts regenerate derived summaries and figures.

## 1. Audit archived measurements without a GPU

Only the Python standard library is required.

```powershell
python audit.py
python studies.py
python scan.py
python timers.py
python -B supplementary/analyze.py
python article/figures.py
python overview.py
```

- audit.py checks all archived library medians against data/A_samples.csv and B_samples.csv using each run's zero-based configuration list in the matching meta.json. Expect 5,736 observations per run, 49 and 61 wins against individual references, 47 against both and 37 at the 10% margin. The metadata hashes describe the original measurement scripts.
- studies.py checks 12 repetitions for each case, run and method, writes data/study_summary.csv, and regenerates the serial, paired and theoretical parallelism plots. Curve values are comparisons and ns per output. Saving values are percentages. Seeds 2027 and 9041 identify the two new runs. Within each run take the median, then average the two medians for serial curves or take the smaller time saving for paired results.
- scan.py checks the earlier interleaved storage experiment and regenerates its summary, table and supplemental plots. Figure 5 uses the consecutive-call study described below.
- supplementary/analyze.py checks 3,140,000 consecutive calls across all studies and regenerates Figure 5, the direction counts and the [supplementary plots](supplementary/README.md).
- timers.py analyzes the earlier three-clock control independently. Its summaries and figures are supplemental.
- article/figures.py rebuilds the library tables and plots. overview.py makes the README grid. The window diagram and tile drawing are inline TikZ. Narrative results and illustrative table entries are typeset in the manuscript.
- For the PDF, open article/GenSMax.tex with XeLaTeX in MiKTeX or TeX Live. Run from article/ three times to resolve references, or run `tectonic GenSMax.tex` there. Dependencies include IEEEtran, fontspec, TeX Gyre Termes, Latin Modern, TikZ, booktabs, amsmath, amssymb, cite and hyperref. No Python or GPU is needed to compile the supplied TeX files.

## 2. New serial measurements

Tested in Windows PowerShell with MSYS2 UCRT64 GCC 15.2.0 on a Ryzen 5 3400G. Add the UCRT64 bin directory to PATH. The serial harness uses GNU compiler barriers and native optimization. Use a fresh directory for each independent run.

```powershell
New-Item -ItemType Directory measurements
g++ -std=c++17 -O2 cpu/verify.cpp -o verify.exe
./verify.exe
g++ -O3 -march=native -std=c++17 cpu/serial.cpp -o serial.exe
./serial.exe measurements/serial.csv
```

Expect 110,000 correctness checks and 12,720 timed observations. The initial sweep and paired CPU study use random unsigned bytes and signed integer accumulators. The executable refuses an existing output file. Do not use -DNDEBUG.

### Serial cost model (Figure 5)

The archived input is [full.csv.gz](supplementary/padding/full.csv.gz). For each of 440 (n,s) pairs we record 1,000 consecutive calls after ten warm-ups. The program verifies outputs before and after each block. For panels (b) and (c) take the median and fifth percentile of ticks per output. Expect 288 of 325 increases and 104 of 109 decreases for the median, and 310 and 108 for the fifth percentile. One flat theoretical step is excluded.

For a fresh run, create measurements/ if needed. From the repository root:

```powershell
New-Item -ItemType Directory -Force measurements/padding
g++ -O3 -march=native -std=c++17 supplementary/serial.cpp -o measurements/base.exe
./measurements/base.exe full measurements/padding/full.csv
python -B supplementary/analyze.py measurements
```

The new fig5_*.tex panels go to measurements/. The supplied article uses the archived panels. For the other builds and the padding control see the [supplement](supplementary/README.md).

### Supplemental interleaved storage comparison

With the measurements directory created above, use a Windows x86-64 CPU supporting RDTSC. To run just this study, create the directory first and skip serial.cpp.

```powershell
g++ -O3 -march=native -std=c++17 cpu/scan.cpp -o scan.exe
./scan.exe measurements/scan.csv
python scan.py measurements
```

The optional directory argument keeps new summaries and TeX panels in measurements/. Without an argument, scan.py uses data/ and rebuilds the supplied panels under article/. Use the same compiler and standard library for the same shuffle sequence. Seed 2027 controls the fixed random line, ordering of cases and per-round ordering of functions. A thread pinned to the first available logical CPU (mask 1 here) executes ten warm-up rounds and 1,000 measured rounds per case. Each recorded row covers one call. No timer offset is subtracted.

| ID | Label | Partial maxima stored | Group size |
| --- | --- | --- | --- |
| 0 | full | All scan lengths | Runtime |
| 1 | runtime | Stride boundaries | Runtime |
| 2 | fixed | Stride boundaries | Compile time |

All three use unsigned bytes throughout. For each of 440 pairs, the valid output count is floor((100000 − n)/s) + 1. Round this count down to a multiple of G = floor(n/s) + 1 to obtain m. Only that prefix is benchmarked. Before each call the output is filled with the bitwise complement of the reference. Every output must equal the direct maximum after the call. A failure stops collection. Implementations share the same work per group but differ in loop structure and storage. These are serial study routines limited to the stated grid.

The full-storage routine reconstructs a strategy observed in 2021 sources. It includes the one-sample partials, uses lengths with safe indices, and omits padding and clamping for complete groups. The historical executable that produced the thesis curves has not been identified. The new plots use only new measurements. No historical speedup is inferred.

### Supplemental CPU timer comparison

Use the same Windows x86-64 GCC environment with RDTSC and RDTSCP support. The analysis command above reads the archived gzip file directly. To collect fresh data after creating measurements/:

```powershell
g++ -O3 -march=native -std=c++17 cpu/clocks.cpp -o clocks.exe
./clocks.exe measurements/clocks.csv
python timers.py measurements
```

The harness selects the first allowed logical CPU (mask 1 on the recorded system). Seed 2027 controls input, case and slot order. Each shuffled round has six slots. Implementation 0 is generic and 1 is specialized. Clock 0 is steady_clock (ns), 1 is RDTSC and 2 is RDTSCP (both TSC ticks). Raw elapsed intervals cover one call per row. Divide by m for per-output statistics. Empty interval medians printed at startup were 100 ns, 148 ticks and 148 ticks. No subtraction or nominal CPU frequency conversion is applied. Do not combine units. The harness fixes affinity only for its own thread. This experiment uses 8192 target outputs versus 32768 in the initial sweep. Figure 6 and the paired tables use the lower time saving across the two runs. Run `python studies.py` to regenerate [the plotted values](data/figure6.csv), including the mapping from each index to (n, s), the comparison saving and both individual time savings in percent for each device.

## 3. GPU setup and paired measurements

Tested on 64-bit Windows, Python 3.12.16, GeForce RTX 2060, driver 621.24, CUDA 12.6, PyTorch 2.6.0+cu126 with cuDNN 9.5.1, NumPy 2.3.5 and NVRTC 12.6.85. The Python wrappers load Windows DLLs. Use a clean environment with an NVIDIA driver supporting CUDA 12.6.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pip install torch==2.6.0 --index-url https://download.pytorch.org/whl/cu126
$env:GENSMAX_NVRTC = "$env:VIRTUAL_ENV\Lib\site-packages\nvidia\cuda_nvrtc\bin"
python test_fp32.py
python paired.py measurements/paired.csv
python studies.py measurements
```

Alternatively set GENSMAX_NVRTC to a CUDA 12.6 bin folder containing nvrtc64_120_0.dll and nvrtc-builtins64_126.dll. The paired study expects the directory created in step 2. It checks all 45 cases against NumPy for each seed, generating 2,160 observations. The last command requires both new CSVs and places the new summary and plots in measurements/ without replacing archived plots. The article axes are sized for the archived data. Adjust the plotting limits if your timings differ substantially.

## 4. Optional new library comparison

```powershell
python sweep.py runA 2027 2027
python sweep.py runB 8329 9041
python audit.py runA runB
```

These folders must not exist yet. The archived observations include an exploratory V2 control. Its implementation is excluded from the distribution and it never enters the GenSMax ratios. The reduced sweep has 9 or 12 observations per method instead of 12 or 15. It is a new comparison using the same cases, not an exact replay of the original rotation. The archived analysis remains fully available via step 1. The two new studies in steps 2–3 have no V2 dependency.

Close competing workloads and record device, driver and software versions. GPU graph measurements exclude host transfers and startup. Clocks were not locked. Different hardware, compilers and system load can change timings.
