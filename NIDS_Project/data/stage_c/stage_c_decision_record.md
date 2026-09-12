# Stage C Decision Record — Evaluation Protocol Verification, Formalisation & Sealing

**Status:** COMPLETED, VERIFIED & SIGNED OFF  
**Execution Timestamp:** 2026-09-12 21:50:58  
**Governing Authority:** `Documents/07_Evaluation_Protocol.md` (Chapter 5, RO3)  

---

## 1. Executive Summary & Sub-stage Outcomes

| Sub-stage | Focus | Outcome / Sealed Status | Primary Artifacts |
|---|---|---|---|
| **C.1 Partition Manifest Audit** | Verify B.1 manifests against cleaned data | **PASSED & SEALED**<br>• Row-to-group mapping verified 1-to-1<br>• 70/15/15 target row counts (1,764,535 / 378,116 / 378,112)<br>• Zero group overlap across splits<br>• 15/15 classes in all partitions and folds<br>• Exactly 352,907 val rows per fold | `C1_partition_audit_report.{md,json}` |
| **C.2 Leakage Boundary** | Formalize $N_{\text{groups}} = N_{\text{rows}}$ limitation | **COMPLETED & SEALED**<br>• Singleton grouping (2,520,763 groups) documented<br>• Root cause: lack of IP 5-tuple in CSVs<br>• Methodological claim boundary locked | `C2_leakage_claim_report.{md,json}` |
| **C.3 Reproducibility** | Cryptographic integrity baseline | **COMPLETED & SEALED**<br>• SHA-256 hashes generated and verified for 10 critical pipeline artifacts<br>• 100% bitwise identity verified<br>• Seeds locked: Partition=42, CV=42, Sampling=42 | `C3_reproducibility_manifest.{md,json}`, `sha256_checksums.txt` |
| **C.4 Boundary Governance** | Preprocessing & imbalance isolation | **COMPLETED & SEALED**<br>• 4 binding governance directives sealed<br>• Contract validator operational | `C4_boundary_governance_spec.{md,json}` |
| **C.5 Handoff Packaging** | Stage D contract assembly | **COMPLETED & SEALED**<br>• All 7 locked feature configurations packaged neutrally<br>• Metrics interface and Stage-E bridge formalized | `stage_d_handoff_contract.json`, `stage_c_decision_record.{md,json}` |

---

## 2. Locked Feature Configurations for Stage D (Neutral Handoff)

Stage C hands off all 7 locked feature configurations from Stage B without declaring a single winner across budgets. Stage-B scores are included for provenance only and do not constrain Stage D model evaluation.

| Configuration ID | Method | Budget $k$ | Feature Count | Stage B Seed | Stage B Ref Macro-F1 | Role in Stage D |
|---|---|---|---|---|---|---|
| `GA_subset_k10` | Genetic_Algorithm | 10 | 10 | Seed 0 | 0.81032 | Experimental / Baseline |
| `IG_subset_k10` | Information_Gain | 10 | 10 | N/A | 0.68280 | Experimental / Baseline |
| `GA_subset_k23` | Genetic_Algorithm | 23 | 23 | Seed 4 | 0.79933 | Experimental / Baseline |
| `IG_subset_k23` | Information_Gain | 23 | 23 | N/A | 0.70726 | Experimental / Baseline |
| `GA_subset_k40` | Genetic_Algorithm | 40 | 40 | Seed 2 | 0.78324 | Experimental / Baseline |
| `IG_subset_k40` | Information_Gain | 40 | 40 | N/A | 0.70630 | Experimental / Baseline |
| `Full_69` | Full_Feature_Baseline | 69 | 69 | N/A | 0.69610 | Experimental / Baseline |

---

## 3. Quarantined Test Set Evaluation Policy

> [!IMPORTANT]
> **Single Frozen-Model Test Evaluation Policy:**
> The quarantined test partition (378,112 rows) is used once to generate final frozen-model predictions after Stage D model selection is complete. Those frozen predictions are then reused for conventional and Stage-E severity-aware reporting; no test-based tuning or model selection is permitted.

---

## 4. Stage E Bridge & Severity Interface

- **15-Class $\to$ 5-Tier Severity Taxonomy:**
  - **Critical:** `Heartbleed`, `Infiltration`
  - **High:** `DoS Hulk`, `DoS GoldenEye`, `DoS slowloris`, `DoS Slowhttptest`, `DDoS`, `Bot`
  - **Moderate:** `FTP-Patator`, `SSH-Patator`, `Web Attack – Brute Force`, `Web Attack – XSS`, `Web Attack – Sql Injection`
  - **Low:** `PortScan`
  - **Reference:** `BENIGN`
- **Cost Matrix $W$ Structural Rules:** $W(\text{Reference}, \text{Reference}) = 0$, diagonal zeros, $FN > FP$, True-tier scaling, within-tier discount.
- **Boundary:** Numerical cost weights are deferred to Stage E.

---

## 5. Formal Sign-off & Stage D Authorization

Stage C has completed all five sub-stages. All evaluation protocol requirements (RO3) are formally verified, documented, and cryptographically sealed.

**STAGE C IS FULLY SEALED. STAGE D (MODEL DEVELOPMENT) IS AUTHORIZED TO PROCEED.**
