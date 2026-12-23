# GenSMax · General-stride maximum filtering

**Joan Manuel Conza Mondragón** · [Research manuscript](article/GenSMax.pdf) · [2021 undergraduate thesis](docs/Undergraduate_Thesis_2021.pdf) · [Reproduce the experiments](REPRODUCE.md)

Two length-15 windows four positions apart share 11 samples. GenSMax reuses partial maxima instead of reducing each window from scratch. For width *n* and stride *s*, two scans yield **⌊n/s⌋ + 1 outputs** per complete group. Groups can run in parallel. GenSMax+ computes the shared core of the extreme windows once.

![Measured two-run performance versus the faster reference](docs/overview.svg)

## Results

On a GeForce RTX 2060, GenSMax had lower median GPU-resident FP32 forward time than both direct cuDNN and PyTorch in **47 of 88 configurations** in both runs. In 37 cases the reduction was at least 10%. Both libraries were faster in eight cases in both runs.

| NCHW input | Window / stride | vs. cuDNN | vs. PyTorch |
| --- | --- | ---: | ---: |
| 2 × 32 × 224 × 224 | 39 / 5 | 5.24× | 6.40× |
| 1 × 8 × 512 × 512 | 39 / 5 | 4.36× | 5.32× |
| 8 × 64 × 56 × 56 | 39 / 5 | 0.84× | 2.52× |

Each factor is the smaller of the two reference / GenSMax median time ratios. The first row is the best observed case. [All results](data/summary.csv) include losses and the historical exploratory control. No host transfers, backpropagation or training were timed.

In the separate [paired study](data/study_summary.csv), GenSMax+ improved on GenSMax in both runs for 26 of 30 CPU cases and 11 of 30 GPU cases with positive theoretical savings. Its sharp 25% upper bound applies to **comparisons saved**, independent of timing.

Figure 5 compares the exact count with the median and fifth percentile over 440 window/stride pairs. The median follows 104 of 109 predicted drops and 288 of 325 predicted rises. The [supplement](supplementary/README.md) includes the raw intervals, alternative builds and plots for each serial experiment.

## Use

From the project root after [installation](REPRODUCE.md), on Windows with CUDA 12.6:

```python
import torch
from gensmax import max_pool2d

x = torch.randn(2, 16, 224, 224, device="cuda", dtype=torch.float32)
y = max_pool2d(x, kernel_size=15, stride=2)
torch.testing.assert_close(y, torch.nn.functional.max_pool2d(x, 15, 2))
```

Use contiguous CUDA FP32 NCHW tensors without gradients, square valid windows, unit dilation, 1 ≤ s ≤ n ≤ min(H,W), floor(n/s) ≤ 8, B × C ≤ 65535 and H,W ≤ 1048576. Use `method="Plus"` only for a positive remainder. The first call compiles with NVRTC. The lower-level Plan reuses its output buffer on its creation stream.

## Implementation and provenance

- [Serial recurrence](cpu/algorithms.h) and [comparison counter](cpu/verify.cpp)
- [CUDA kernel](pool.cu) and [Python interface](gensmax.py)
- [LaTeX source](article/GenSMax.tex) and [measurement archive](data/)

In his [2021 undergraduate thesis](docs/Undergraduate_Thesis_2021.pdf), Joan Manuel Conza Mondragón developed GenSMax and GenSMax+, derived their recurrences, analyzed comparison counts and memory requirements, and extended the algorithms to two dimensions. He modeled the speedup from processing rows and columns in parallel, implemented and tested both algorithms on CPU and GPU, and proposed processing groups within each line in parallel.

The 2026 extension analyzes oscillations in comparison counts, bounds the relative savings of GenSMax+ and models group-level scheduling. AI tools assisted with these refinements, the new implementations, experimental validation, comparisons with contemporary libraries and manuscript preparation.

This is an author manuscript without peer review. See [citation metadata](CITATION.cff).



## Release and license

[Version 1.0.1](https://github.com/doopees/gensmax/releases/tag/v1.0.1) includes the manuscript, thesis and reproducibility archive.

The [MIT License](LICENSE) applies only to the software source code in `.py`, `.cpp`, `.h` and `.cu` files. The manuscript, LaTeX sources, thesis, data, figures, documentation and other materials are excluded from this license.
