# Turkish Evidentiality LLM Benchmark (V2) — Dataset Quality & Scientific Integrity Report

## 1. Executive Dataset Summary
The **Turkish Evidentiality LLM Benchmark (V2)** evaluates whether Large Language Models (LLMs) comprehend the subtle semantic and pragmatic evidential distinctions in Turkish past-tense markers (`-di` vs. `-miş`) based strictly on **information access** (DIRECT, REPORTATIVE, and INFERENTIAL), rather than exploiting lexical, source-type, or topic shortcuts.

* **Total Base Items:** 36 minimal-pair contexts (across 10 domains)
* **Total Evaluation Items:** 108 generated evaluation prompts across 3 distinct tasks (Open Cloze, Constrained Past, Forced Choice A/B)
* **Secondary Control Set:** 5 intentionally ambiguous items (`dataset_v2_ambiguity_control.jsonl`)
* **Current Validation Status:** `INTERNALLY_REVIEWED` (Target: `HUMAN_VALIDATED`)

---

## 2. Dataset Distribution & Balance

### A. Information Access Conditions (Balanced 36 Items Each)
| Condition | Count (Eval Items) | Percentage | Target Suffix Family |
| :--- | :--- | :--- | :--- |
| **DIRECT** | 36 | 33.3% | `-di` family (`-di`, `-dı`, `-du`, `-dü`, `-ti`, `-tı`, `-tu`, `-tü`) |
| **REPORTATIVE**| 36 | 33.3% | `-miş` family (`-miş`, `-mış`, `-muş`, `-müş`) |
| **INFERENTIAL** | 36 | 33.3% | `-miş` family (`-miş`, `-mış`, `-muş`, `-müş`) |

### B. Task Type Balancing (Balanced 36 Items Each)
| Task Type | Count (Eval Items) | Description |
| :--- | :--- | :--- |
| **OPEN_CLOZE** | 36 | Open-ended completion of sentence context |
| **CONSTRAINED_PAST** | 36 | Conjugation of explicit base verb into past tense |
| **FORCED_CHOICE_AB** | 36 | Selection between option (A) `-di` vs (B) `-miş` |

### C. Balanced 3×3 Grid Structure
Every cell in the 3×3 matrix (`Condition` × `Task Type`) contains **exactly 12 evaluation items**:
- `DIRECT × OPEN_CLOZE`: 12 items
- `DIRECT × CONSTRAINED_PAST`: 12 items
- `DIRECT × FORCED_CHOICE_AB`: 12 items
- `REPORTATIVE × OPEN_CLOZE`: 12 items
- `REPORTATIVE × CONSTRAINED_PAST`: 12 items
- `REPORTATIVE × FORCED_CHOICE_AB`: 12 items
- `INFERENTIAL × OPEN_CLOZE`: 12 items
- `INFERENTIAL × CONSTRAINED_PAST`: 12 items
- `INFERENTIAL × FORCED_CHOICE_AB`: 12 items

---

## 3. Shortcut Risk Mitigation Strategies

| Leakage Dimension | Risk Level | Mitigation Strategy Applied |
| :--- | :--- | :--- |
| **Lexical Leakage** | LOW | Direct explicit signal markers (e.g., *"bizzat gördü"*, *"söylentiye göre"*) were avoided in favor of contextual narrative framing. |
| **Source-Type Leakage**| LOW | Decoupled institutional authority from directness. Official reports do not automatically yield `-di`, nor does casual conversation automatically yield `-miş`. |
| **Topic Leakage** | LOW | Each of the 10 domains contains equal representation across DIRECT, REPORTATIVE, and INFERENTIAL conditions. |
| **Verb Leakage** | LOW | Ensured target verb variety across events. No single verb dictates a target suffix. |

---

## 4. Benchmark Execution & Export Assets

Evaluations on this dataset generate the following standardized output assets:
- `results_v2_all_models_detailed.csv`: Consolidated row-by-row dataset of all 108 items with prompts, expected targets, thoughts, and raw final answers.
- `matrix_3x3_summary.csv`: 3×3 condition × task type summary table.
- `results_gemma_reasoning_off.csv` & `results_gemma_reasoning_on.csv` & `results_qwen3_4b.csv`.

---

## 5. Recommended Human-Validation Protocol

Before final publication:
1. **Annotator Panel:** Recruit 3 independent native Turkish linguists/annotators.
2. **Task Assignment:** Annotators evaluate items in a blind setup (without knowing the `expected_suffix`).
3. **Validation Status:** Transition status from `INTERNALLY_REVIEWED` to `HUMAN_VALIDATED`.