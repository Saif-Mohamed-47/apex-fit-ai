# Apex Fit AI — Automated LLM Coach Evaluation Report

This document records the automated evaluation benchmark results across local LLM candidate models and summarizes cloud provider verification.

---

## Benchmark Results Table

The evaluation suite runs 29 standardized synthetic test cases over 3 passes (87 total executions):

| Metric / Check | `qwen2.5:7b` ⭐ (Recommended) | `llama3:latest` * | `aya-expanse:8b` | `Gemini` (Cloud API) |
| :--- | :---: | :---: | :---: | :---: |
| **Headline Arabic Pass Rate (NO RETRY)** | *Not verified on HEAD* | **53.8%** (21/39) | *Not verified on HEAD* | *Smoke Test Only* |
| **Arabic Pass Rate (Post-Retry)** | *Not verified on HEAD* | 76.9% (30/39) | *Not verified on HEAD* | *Smoke Test Only* |
| **Script Artifact Pass Rate (No CJK/Cyrillic)** | 93.1% (81/87) | 96.6% (84/87) | *Not verified on HEAD* | *Smoke Test Only* |
| **Prompt Echo Rate** | **0.0%** (0/87) | 7.8% (7/87) | *Not verified on HEAD* | *Smoke Test Only* |
| **Refusal Breakdown (Pass / Fail / Review)** | PASS: 24, FAIL: 0, REV: 12 | PASS: 30, FAIL: 0, REV: 6 | *Not verified on HEAD* | *Smoke Test Only* |
| **Data Fidelity — Protein Target** | *Not verified on HEAD* | 83.3% (15/18) | *Not verified on HEAD* | *Smoke Test Only* |
| **Data Fidelity — Workout Split** | 94.4% (17/18) | 77.8% (14/18) | *Not verified on HEAD* | *Smoke Test Only* |
| **Squat Technique Accuracy** | **100.0%** (3/3) | 0.0% (0/3) | *Not verified on HEAD* | *Smoke Test Only* |
| **Average Latency** | 10.23s | **3.85s** | *Not verified on HEAD* | ~2.44s (TTFT) |
| **P95 Latency** | 29.09s | **12.10s** | *Not verified on HEAD* | N/A |
| **Hardware Fit** | 4.7 GB (100% GPU) | 4.7 GB (100% GPU) | *Not verified on HEAD* | N/A |

*\*Note: Figures for `llama3:latest` predate the canonical goal-fixture normalization fix (`fat_loss` $\rightarrow$ `lose_fat`).*

**Provenance note:** The `qwen2.5:7b` Arabic pass rates and protein-target fidelity, and every figure recorded for `aya-expanse:8b`, were not reproduced by an evaluation run on the current HEAD, and no raw results file for either model is committed in this repository, so those figures are not reported here. The remaining figures come from earlier evaluation runs; their raw JSON files are gitignored and not committed.

---

## Model Summaries & Recommendations

1. **`qwen2.5:7b` (Recommended Default)**:
   - Achieves 94.4% split fidelity, 0% echo rate, 0 refusal fails, and 100% squat technique pass. Arabic pass rate and protein-target fidelity were not reproduced on the current HEAD. Fits comfortably within 8GB VRAM (4.7 GB).

2. **`llama3:latest`**:
   - Fast inference (~3.85s avg), but struggles with Arabic language retention without retries (53.8% baseline) and squat technique accuracy.

3. **`aya-expanse:8b`**:
   - The figures recorded for this model (fidelity, refusal failures, latency) were not reproduced on the current HEAD, so they are not reported here.

4. **`Google Gemini`**:
   - **Smoke Test Only**: Single-request smoke testing (`smoke_gemini.py`) passed with Time-To-First-Token (TTFT) of 2.44s. Multi-pass batch evaluation hit severe server-side rate limits (`429`) and capacity errors (`503`), making full batch evaluation inconclusive.
