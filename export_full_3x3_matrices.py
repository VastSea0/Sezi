import json
import os
import argparse

def extract_3x3_matrix_for_result_file(file_path):
    """Extract full 3x3 (Condition x Task Type) matrix from a result JSON file."""
    if not os.path.exists(file_path):
        return None

    with open(file_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    summary = data[0] if isinstance(data, list) else data
    raw_model_name = summary.get("model_name", os.path.basename(file_path).replace(".json", ""))
    dataset_name = summary.get("dataset_name", "V2 Benchmark")
    details = summary.get("details", [])

    conds = ["DIRECT", "REPORTATIVE", "INFERENTIAL"]
    tasks = ["OPEN_CLOZE", "CONSTRAINED_PAST", "FORCED_CHOICE_AB"]

    matrix_raw = {c: {t: {"correct": 0, "total": 0} for t in tasks} for c in conds}

    for item in details:
        c = item.get("condition") or item.get("confidence_level")
        t = item.get("test_type")
        if c in matrix_raw and t in matrix_raw[c]:
            matrix_raw[c][t]["total"] += 1
            if item.get("is_correct"):
                matrix_raw[c][t]["correct"] += 1

    formatted_matrix = {}
    for c in conds:
        formatted_matrix[c] = {}
        c_corr_total = 0
        c_tot_total = 0
        for t in tasks:
            corr = matrix_raw[c][t]["correct"]
            tot = matrix_raw[c][t]["total"]
            acc = round((corr / tot * 100), 2) if tot > 0 else 0.0
            formatted_matrix[c][t] = {
                "correct": corr,
                "total": tot,
                "accuracy_percent": acc
            }
            c_corr_total += corr
            c_tot_total += tot
        
        c_acc_total = round((c_corr_total / c_tot_total * 100), 2) if c_tot_total > 0 else 0.0
        formatted_matrix[c]["TOTAL"] = {
            "correct": c_corr_total,
            "total": c_tot_total,
            "accuracy_percent": c_acc_total
        }

    # Add task totals row
    formatted_matrix["TOTAL"] = {}
    tot_corr_overall = 0
    tot_tot_overall = 0
    for t in tasks:
        t_corr = sum(matrix_raw[c][t]["correct"] for c in conds)
        t_tot = sum(matrix_raw[c][t]["total"] for c in conds)
        t_acc = round((t_corr / t_tot * 100), 2) if t_tot > 0 else 0.0
        formatted_matrix["TOTAL"][t] = {
            "correct": t_corr,
            "total": t_tot,
            "accuracy_percent": t_acc
        }
        tot_corr_overall += t_corr
        tot_tot_overall += t_tot

    overall_acc = round((tot_corr_overall / tot_tot_overall * 100), 2) if tot_tot_overall > 0 else 0.0
    formatted_matrix["TOTAL"]["OVERALL"] = {
        "correct": tot_corr_overall,
        "total": tot_tot_overall,
        "accuracy_percent": overall_acc
    }

    return {
        "file_path": file_path,
        "model_name": raw_model_name,
        "dataset_name": dataset_name,
        "total_items": tot_tot_overall,
        "overall_accuracy_percent": overall_acc,
        "matrix_3x3": formatted_matrix
    }


def generate_all_matrices(files_map, output_json="all_models_3x3_matrices.json"):
    """Extract and export 3x3 matrices for all specified models."""
    results = {}

    for key, path in files_map.items():
        extracted = extract_3x3_matrix_for_result_file(path)
        if extracted:
            results[key] = extracted

    if not results:
        print("Hata: Hiçbir sonuç dosyası işlenemedi.")
        return

    # Print nicely formatted ASCII tables for each model
    print("\n==========================================================================================")
    print("ALL MODELS 3x3 MATRICES (CONDITION x TASK TYPE)")
    print("==========================================================================================\n")

    conds = ["DIRECT", "REPORTATIVE", "INFERENTIAL"]
    tasks = ["OPEN_CLOZE", "CONSTRAINED_PAST", "FORCED_CHOICE_AB"]

    for key, m_data in results.items():
        m_name = m_data["model_name"]
        m_tot = m_data["total_items"]
        m_acc = m_data["overall_accuracy_percent"]
        mat = m_data["matrix_3x3"]

        print(f"------------------------------------------------------------------------------------------")
        print(f"MODEL: {m_name} (Total Items: {m_tot}, Overall Accuracy: {m_acc}%)")
        print(f"------------------------------------------------------------------------------------------")
        print(f"{'Condition':<15} | {'Open Cloze':<16} | {'Constrained Past':<18} | {'Forced Choice A/B':<18} | {'TOTAL':<14}")
        print("-" * 90)

        for c in conds:
            oc = mat[c]["OPEN_CLOZE"]
            cp = mat[c]["CONSTRAINED_PAST"]
            fc = mat[c]["FORCED_CHOICE_AB"]
            tot = mat[c]["TOTAL"]

            oc_str = f"{oc['correct']:2d}/{oc['total']:2d} ({oc['accuracy_percent']:5.1f}%)"
            cp_str = f"{cp['correct']:2d}/{cp['total']:2d} ({cp['accuracy_percent']:5.1f}%)"
            fc_str = f"{fc['correct']:2d}/{fc['total']:2d} ({fc['accuracy_percent']:5.1f}%)"
            tot_str = f"{tot['correct']:2d}/{tot['total']:2d} ({tot['accuracy_percent']:5.1f}%)"

            print(f"{c:<15} | {oc_str:<16} | {cp_str:<18} | {fc_str:<18} | {tot_str:<14}")

        print("-" * 90)
        t_oc = mat["TOTAL"]["OPEN_CLOZE"]
        t_cp = mat["TOTAL"]["CONSTRAINED_PAST"]
        t_fc = mat["TOTAL"]["FORCED_CHOICE_AB"]
        t_ov = mat["TOTAL"]["OVERALL"]

        t_oc_str = f"{t_oc['correct']:2d}/{t_oc['total']:2d} ({t_oc['accuracy_percent']:5.1f}%)"
        t_cp_str = f"{t_cp['correct']:2d}/{t_cp['total']:2d} ({t_cp['accuracy_percent']:5.1f}%)"
        t_fc_str = f"{t_fc['correct']:2d}/{t_fc['total']:2d} ({t_fc['accuracy_percent']:5.1f}%)"
        t_ov_str = f"{t_ov['correct']:2d}/{t_ov['total']:2d} ({t_ov['accuracy_percent']:5.1f}%)"

        print(f"{'TOTAL':<15} | {t_oc_str:<16} | {t_cp_str:<18} | {t_fc_str:<18} | {t_ov_str:<14}")
        print("------------------------------------------------------------------------------------------\n")

    with open(output_json, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)

    print(f"Tüm 3x3 matrisler JSON olarak kaydedildi: {output_json}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Export Full 3x3 Matrices JSON for V2 Benchmark Models")
    parser.add_argument("--output", type=str, default="all_models_3x3_matrices.json", help="Output JSON file path")
    args = parser.parse_args()

    files_to_process = {
        "gemma_reasoning_off": "results_gemma_reasoning_off.json",
        "gemma_reasoning_on": "results_gemma_reasoning_on.json",
        "qwen3_4b_reasoning_off": "results_qwen3_4b.json"
    }

    generate_all_matrices(files_to_process, output_json=args.output)
