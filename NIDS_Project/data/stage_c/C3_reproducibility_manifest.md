# Stage C.3 — Reproducibility & Cryptographic Integrity Baseline Report

**Status:** COMPLETED & SEALED  
**Execution Timestamp:** 2026-09-12 21:46:08  
**Governing Protocol Authority:** `Documents/07_Evaluation_Protocol.md` (§5.6)  

---

## 1. Executive Summary & Verification Gates

| Verification Gate | Specification | Realized Status |
|---|---|---|
| **Artifact Coverage** | 10 critical pipeline artifacts | 10 artifacts fingerprinted & verified |
| **Cryptographic Standard** | SHA-256 (GNU coreutils format) | Baseline established & verified |
| **Bitwise Identity** | Repeated verification against baseline | **100% BITWISE MATCH (0 drifts)** |
| **Seed Governance** | Locked RNG seeds | Partition=42, CV=42, Sampling=42 |

---

## 2. Cryptographic Checksum Baseline (SHA-256)

| Relative Path | Size (Bytes) | SHA-256 Hash | Status |
|---|---|---|---|
| `data/cleaned/cleaned_dataset.parquet` | 320,259,825 | `ebddba31ad909ee41117254132409c3671f42b925c0af03bc7d142f17a887ac1` | **SEALED** |
| `data/stage_b/partitions/partition_manifest.parquet` | 22,560,787 | `31ee9a86e3722496d818fdce0d8b5e7948de96f2fa87b6855aa16c59551e79a9` | **SEALED** |
| `data/stage_b/partitions/cv_fold_manifest.parquet` | 15,957,980 | `5d90d180d8857782faeeedd02ac366633acd254eee15bc309e602f046932310f` | **SEALED** |
| `data/stage_b/stage_b_decision_record.json` | 7,194 | `3831710436411aa244f8dce315a935c962b3a2487040a6161b89fe89d6e450f6` | **SEALED** |
| `scripts/stage_b_utils.py` | 14,130 | `d3908260837459807442cf6fb60a310a3379e134522d96438d47e85765c97217` | **SEALED** |
| `scripts/stage_c_utils.py` | 12,100 | `8823037ccf27cd3ac6f140543e68402d1746d02627fd96bc5a717c667f5d42c7` | **SEALED** |
| `scripts/stage_c1_partition_audit.py` | 17,733 | `36f41dff01365e10c23a689b079492ea077c3059a0a386aab898860a6fe08723` | **SEALED** |
| `scripts/stage_c2_leakage_limitation.py` | 13,711 | `a0cc154338be54ec869b82ef9f7986b2494707a607d3c3f5ad77f00273b67184` | **SEALED** |
| `scripts/stage_c4_boundary_governance.py` | 9,825 | `91c4eabc01eaf88e7132ea4435290175a2ec4921073f7dbfc97155efcd480d1f` | **SEALED** |
| `scripts/stage_c5_handoff_package.py` | 18,372 | `b4d8941dac9dc69f848f11f1256537c4593942559b449ecb7849e788f848856e` | **SEALED** |

---

## 3. Environment Metadata & Dependencies

- **Operating System:** `Windows-11-10.0.26220-SP0`
- **Python Executable:** `<project_root>\NIDS_Project\.venv\Scripts\python.exe`
- **Python Version:** `3.12.10`

### Core Python Packages

| Package | Version |
|---|---|
| `numpy` | `2.5.2` |
| `pandas` | `3.0.5` |
| `pyarrow` | `25.0.1` |
| `scikit_learn` | `1.9.0` |
| `scipy` | `1.18.1` |

---

## 4. Random Seed Governance Protocol

Consistent with Chapter 5 §5.6:
- `partition_seed = 42`: Governs the 70/15/15 deterministic group partition.
- `cv_stratified_seed = 42`: Governs the 5-fold `StratifiedGroupKFold` split.
- `sample_seed = 42`: Governs Stage B proportional calibration and GA fitness subsampling.

---

## 5. Conclusion & Handoff

The cryptographic integrity baseline has been established and sealed in `data/stage_c/sha256_checksums.txt`. Any future phase or replication experiment can verify bitwise identity against this manifest.

**Sub-stage C.3 is formally SEALED. Ready to proceed to Sub-stage C.4.**
