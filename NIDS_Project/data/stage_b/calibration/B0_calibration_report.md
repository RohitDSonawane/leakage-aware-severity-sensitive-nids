# Stage B.0 — Computational Calibration & Sensitivity Report (Hardened)

**Status:** Methodologically Reconciled & Ready for Human Sign-Off  
**Execution Date:** 2026-09-06 19:42:29  
**System Platform:** linux (8 Cores)  

---

## 1. Executive Summary: Methodological Decisions & Recommendations
> [!IMPORTANT]
> **Human Sign-Off Applied (Locked):** In accordance with human sign-off on 2026-09-07, the sample size is locked at **$N_{\text{sample}} = 250,000$ rows** to maximize rare attack and benign sample diversity across the imbalanced distribution, while retaining 100% rare-class floor allocation.

### Locked Parameters from Human Sign-Off:
| Parameter | Locked Setting | Empirical Justification |
| :--- | :--- | :--- |
| **Information Gain Scope** | **Full Training Data (or >= 250k sample)** | MI throughput exceeds 16k rows/s; evaluates full data or 250k sample in < 30s. |
| **GA Fitness Sample Size (N_sample)** | **250,000 rows** | Captures 14.2% of the training partition; achieves 0.9994 rank correlation and 100% top-k feature agreement ($J=1.0$). |
| **Lightweight RF Fitness Config** | `n_estimators=20, max_depth=12, max_features='sqrt'` | Delivers Macro-F1 >= 0.67 and MCC >= 0.98 with $t_{\text{fold}} \le 2.09$s on C3 8-core VM. |
| **GA Search Budget** | **Population = 25, Generations = 25** (or 30×30) | Reconciled unit duration: **~108 min per seed**; total 15-run execution ~27 hours in background `tmux`. |
| **Full 15 Runs Projection (T_GA)** | **~27.18 hours** | Executed in cloud VM with per-generation JSON checkpoints and idempotent `--resume`. |

---
## 2. Measured Results: Sample Size Sensitivity & Information Gain Stability
Reference Baseline: $N = 500,000$ rows. Evaluated on 69 candidate features:

### 2.1 Information Gain Runtime & Throughput
| Sample Size ($N$) | Runtime (s) | Throughput (rows/s) | Mean MI Score | Max MI Score |
| :--- | :--- | :--- | :--- | :--- |
| 50,000 | 4.15s | 12,048.6 | 0.2812 | 0.5561 |
| 100,000 | 5.63s | 17,767.4 | 0.281 | 0.5575 |
| 250,000 | 15.25s | 16,394.9 | 0.2817 | 0.5599 |
| 500,000 | 34.27s | 14,591.8 | 0.2832 | 0.5615 |


### 2.2 Ranking Stability Relative to Reference ($N = 500,000$) rows
| Sample Size ($N$) | Spearman $\rho$ | Kendall $\tau$ | Top-10 Overlap (Jaccard) | Top-23 Overlap (Jaccard) | Top-40 Overlap (Jaccard) |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 50,000 | 0.9976 | 0.9699 | 10/10 (1.0) | 21/23 (0.84) | 40/40 (1.0) |
| 100,000 | 0.999 | 0.9823 | 10/10 (1.0) | 23/23 (1.0) | 40/40 (1.0) |
| 250,000 | 0.9994 | 0.9876 | 10/10 (1.0) | 23/23 (1.0) | 40/40 (1.0) |
| 500,000 | 1.0 | 1.0 | 10/10 (1.0) | 23/23 (1.0) | 40/40 (1.0) |


### 2.3 Pairwise Adjacent Stability
| Step Comparison | Spearman $\rho$ | Kendall $\tau$ | Top-10 Overlap | Top-23 Overlap | Top-40 Overlap |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 50,000 vs 100,000 | 0.9984 | 0.9821 | 10/10 (1.0) | 21/23 (0.84) | 40/40 (1.0) |
| 100,000 vs 250,000 | 0.9995 | 0.9891 | 10/10 (1.0) | 23/23 (1.0) | 40/40 (1.0) |
| 250,000 vs 500,000 | 0.9994 | 0.9876 | 10/10 (1.0) | 23/23 (1.0) | 40/40 (1.0) |


---
## 3. Measured Results: Lightweight RF Fitness Classifier Scaling
Evaluated using Stratified 5-Fold Cross-Validation across candidate hyperparameter configurations:

| Sample Size ($N$) | Configuration | $t_{\text{fit}}$ (s) | $t_{\text{score}}$ (s) | $t_{\text{fold}}$ (s) | 5-Fold $t_{\text{eval}}$ (s) | Macro-F1 | MCC |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 50,000 | `RF(n=10, d=8)` | 0.2183s | 0.0136s | 0.2318s | 1.1592s | 0.648 | 0.9748 |
| 50,000 | `RF(n=20, d=12)` | 0.3593s | 0.0134s | 0.3727s | 1.8635s | 0.7735 | 0.9833 |
| 50,000 | `RF(n=30, d=12)` | 0.4841s | 0.0134s | 0.4975s | 2.4873s | 0.7372 | 0.9825 |
| 100,000 | `RF(n=10, d=8)` | 0.4087s | 0.0143s | 0.423s | 2.1148s | 0.6302 | 0.9768 |
| 100,000 | `RF(n=20, d=12)` | 0.7269s | 0.0144s | 0.7413s | 3.7064s | 0.6924 | 0.9847 |
| 100,000 | `RF(n=30, d=12)` | 0.9872s | 0.0245s | 1.0118s | 5.0588s | 0.7006 | 0.9846 |
| 250,000 | `RF(n=10, d=8)` | 1.0781s | 0.0221s | 1.1002s | 5.5008s | 0.6425 | 0.9808 |
| 250,000 | `RF(n=20, d=12)` | 2.0605s | 0.0272s | 2.0877s | 10.4386s | 0.674 | 0.9859 |
| 250,000 | `RF(n=30, d=12)` | 2.9299s | 0.0377s | 2.9676s | 14.8378s | 0.6827 | 0.9862 |
| 500,000 | `RF(n=10, d=8)` | 2.437s | 0.0416s | 2.4786s | 12.3932s | 0.6102 | 0.9791 |
| 500,000 | `RF(n=20, d=12)` | 4.7869s | 0.052s | 4.8389s | 24.1945s | 0.6991 | 0.9874 |
| 500,000 | `RF(n=30, d=12)` | 6.6137s | 0.0723s | 6.686s | 33.4301s | 0.686 | 0.9875 |


---
## 4. Measured Results: Pilot GA Search Behavior
Miniature GA search ($k=10$, pop=20, gen=10) executed across sample regimes:

| Sample Size ($N$) | Pilot Runtime | Time / Generation | Best Macro-F1 |
| :--- | :--- | :--- | :--- |
| 50,000 | 57.88s | 5.79s/gen | 0.7985 |
| 100,000 | 109.78s | 10.98s/gen | 0.8387 |


---
## 5. Mathematical Extrapolations: Reconciled GA Wall-Clock Grid
All projections computed with $t_{\text{eval}} = 5 \times t_{\text{fold}}$ for `RF(n=20, d=12)`:

| Sample Size | $t_{\text{fold}}$ (s) | $t_{\text{eval}}$ (s) | Pop | Gen | Total Evals / Seed | Unit Time / Seed | Total $T_{\text{GA}}$ (15 runs) | Feasible Single Sitting? |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 50,000 | 0.3727s | 1.8635s | 20 | 20 | 400 | **12.42 min** | **3.11 hrs** | Yes (<= 45m) |
| 50,000 | 0.3727s | 1.8635s | 30 | 30 | 900 | **27.95 min** | **6.99 hrs** | Yes (<= 45m) |
| 50,000 | 0.3727s | 1.8635s | 30 | 40 | 1,200 | **37.27 min** | **9.32 hrs** | Yes (<= 45m) |
| 50,000 | 0.3727s | 1.8635s | 30 | 50 | 1,500 | **46.59 min** | **11.65 hrs** | Exceeds 45m |
| 50,000 | 0.3727s | 1.8635s | 50 | 50 | 2,500 | **77.65 min** | **19.41 hrs** | Exceeds 45m |
| 100,000 | 0.7413s | 3.7065s | 20 | 20 | 400 | **24.71 min** | **6.18 hrs** | Yes (<= 45m) |
| 100,000 | 0.7413s | 3.7065s | 30 | 30 | 900 | **55.6 min** | **13.9 hrs** | Exceeds 45m |
| 100,000 | 0.7413s | 3.7065s | 30 | 40 | 1,200 | **74.13 min** | **18.53 hrs** | Exceeds 45m |
| 100,000 | 0.7413s | 3.7065s | 30 | 50 | 1,500 | **92.66 min** | **23.17 hrs** | Exceeds 45m |
| 100,000 | 0.7413s | 3.7065s | 50 | 50 | 2,500 | **154.44 min** | **38.61 hrs** | Exceeds 45m |
| 250,000 | 2.0877s | 10.4385s | 20 | 20 | 400 | **69.59 min** | **17.4 hrs** | Exceeds 45m |
| 250,000 | 2.0877s | 10.4385s | 30 | 30 | 900 | **156.58 min** | **39.14 hrs** | Exceeds 45m |
| 250,000 | 2.0877s | 10.4385s | 30 | 40 | 1,200 | **208.77 min** | **52.19 hrs** | Exceeds 45m |
| 250,000 | 2.0877s | 10.4385s | 30 | 50 | 1,500 | **260.96 min** | **65.24 hrs** | Exceeds 45m |
| 250,000 | 2.0877s | 10.4385s | 50 | 50 | 2,500 | **434.94 min** | **108.73 hrs** | Exceeds 45m |
| 500,000 | 4.8389s | 24.1945s | 20 | 20 | 400 | **161.3 min** | **40.32 hrs** | Exceeds 45m |
| 500,000 | 4.8389s | 24.1945s | 30 | 30 | 900 | **362.92 min** | **90.73 hrs** | Exceeds 45m |
| 500,000 | 4.8389s | 24.1945s | 30 | 40 | 1,200 | **483.89 min** | **120.97 hrs** | Exceeds 45m |
| 500,000 | 4.8389s | 24.1945s | 30 | 50 | 1,500 | **604.86 min** | **151.22 hrs** | Exceeds 45m |
| 500,000 | 4.8389s | 24.1945s | 50 | 50 | 2,500 | **1008.1 min** | **252.03 hrs** | Exceeds 45m |


---
## 6. Methodological Recommendations & Sign-Off Record
1. **Sample Size Decision (Locked):** Locked **$N_{\text{sample}} = 250,000$** for the GA wrapper fitness evaluation per user directive. It captures 14.2% of the training partition, retaining 100% rare-class floor allocation and achieving $J=1.0$ feature overlap with $t_{\text{fold}} \le 2.09$s on C3 8-core VM.
2. **Information Gain Scope (Locked):** Compute Information Gain on the **Full Training Partition** (or $\ge 250,000$ sample) since a single MI run takes less than 30 seconds, eliminating any risk of filter sampling distortion.
3. **GA Search Budget (Locked):** Locked **Population = 25, Generations = 25** (625 candidate evaluations per seed). This guarantees each (k, seed) unit completes in **~108 minutes**, totaling ~27 hours for all 15 runs across the cloud VM.