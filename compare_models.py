import json
import os
import glob
import argparse

def compare_model_results(result_files, output_report="multi_model_comparison.json"):
    """Compare evaluation results across multiple AI models & reasoning configurations."""
    all_reports = []

    for file_path in result_files:
        if not os.path.exists(file_path):
            continue

        with open(file_path, "r", encoding="utf-8") as f:
            data = json.load(f)

        summary = data[0] if isinstance(data, list) else data
        raw_name = summary.get("model_name", os.path.basename(file_path).replace(".json", ""))
        dataset_name = summary.get("dataset_name", "V2 Benchmark")
        tot_acc = summary.get("accuracy_percent", 0.0)
        details = summary.get("details", [])

        # Standardize reasoning mode label
        if "Reasoning ON" in raw_name or "reasoning_on" in file_path.lower():
            reasoning_label = "Düşünme Modu: AKTİF (Reasoning ON)"
        elif "Reasoning OFF" in raw_name or "reasoning_off" in file_path.lower():
            reasoning_label = "Düşünme Modu: KAPALI (Reasoning OFF)"
        else:
            reasoning_label = "Düşünme Modu: VARSAYILAN"

        model_display = f"{raw_name.split(' [')[0]} [{reasoning_label}]"

        conds = ["DIRECT", "REPORTATIVE", "INFERENTIAL"]
        tasks = ["OPEN_CLOZE", "CONSTRAINED_PAST", "FORCED_CHOICE_AB"]

        matrix = {c: {t: {"correct": 0, "total": 0} for t in tasks} for c in conds}

        for item in details:
            c = item.get("condition") or item.get("confidence_level")
            t = item.get("test_type")
            if c in matrix and t in matrix[c]:
                matrix[c][t]["total"] += 1
                if item.get("is_correct"):
                    matrix[c][t]["correct"] += 1

        all_reports.append({
            "file": file_path,
            "model_name": raw_name,
            "display_name": model_display,
            "reasoning_mode_label": reasoning_label,
            "dataset_name": dataset_name,
            "overall_accuracy": tot_acc,
            "matrix": matrix
        })


    if not all_reports:
        print("Hata: Karşılaştırılacak geçerli sonuç dosyası bulunamadı.")
        return

    print("\n==========================================================================================")
    print("MULTI-MODEL EVIDENTIALITY BENCHMARK COMPARISON (V2)")
    print("==========================================================================================")
    print(f"{'AI Model / Configuration':<48} | {'OPEN_CLOZE':<12} | {'CONSTRAINED':<12} | {'FORCED_CHOICE':<13} | {'OVERALL':<10}")
    print("-" * 105)

    for r in all_reports:
        m_name = r["display_name"][:48]
        mat = r["matrix"]
        
        # Calculate task totals across conditions
        oc_corr = sum(mat[c]["OPEN_CLOZE"]["correct"] for c in mat)
        oc_tot = sum(mat[c]["OPEN_CLOZE"]["total"] for c in mat)
        oc_acc = (oc_corr / oc_tot * 100) if oc_tot > 0 else 0

        cp_corr = sum(mat[c]["CONSTRAINED_PAST"]["correct"] for c in mat)
        cp_tot = sum(mat[c]["CONSTRAINED_PAST"]["total"] for c in mat)
        cp_acc = (cp_corr / cp_tot * 100) if cp_tot > 0 else 0

        fc_corr = sum(mat[c]["FORCED_CHOICE_AB"]["correct"] for c in mat)
        fc_tot = sum(mat[c]["FORCED_CHOICE_AB"]["total"] for c in mat)
        fc_acc = (fc_corr / fc_tot * 100) if fc_tot > 0 else 0

        ov_acc = r["overall_accuracy"]

        print(f"{m_name:<48} | {oc_acc:5.1f}%       | {cp_acc:5.1f}%       | {fc_acc:5.1f}%        | {ov_acc:5.1f}%")

    print("------------------------------------------------------------------------------------------\n")

    print("------------------------------------------------------------------------------------------")
    print("EVIDENTIAL CONDITION ACCURACY COMPARISON (DIRECT vs REPORTATIVE vs INFERENTIAL)")
    print("------------------------------------------------------------------------------------------")
    print(f"{'AI Model / Configuration':<48} | {'DIRECT (-di)':<14} | {'REPORTATIVE (-miş)':<18} | {'INFERENTIAL (-miş)':<18}")
    print("-" * 105)

    for r in all_reports:
        m_name = r["display_name"][:48]
        mat = r["matrix"]



        dir_corr = sum(mat["DIRECT"][t]["correct"] for t in mat["DIRECT"])
        dir_tot = sum(mat["DIRECT"][t]["total"] for t in mat["DIRECT"])
        dir_acc = (dir_corr / dir_tot * 100) if dir_tot > 0 else 0

        rep_corr = sum(mat["REPORTATIVE"][t]["correct"] for t in mat["REPORTATIVE"])
        rep_tot = sum(mat["REPORTATIVE"][t]["total"] for t in mat["REPORTATIVE"])
        rep_acc = (rep_corr / rep_tot * 100) if rep_tot > 0 else 0

        inf_corr = sum(mat["INFERENTIAL"][t]["correct"] for t in mat["INFERENTIAL"])
        inf_tot = sum(mat["INFERENTIAL"][t]["total"] for t in mat["INFERENTIAL"])
        inf_acc = (inf_corr / inf_tot * 100) if inf_tot > 0 else 0

        print(f"{m_name:<35} | {dir_acc:5.1f}%        | {rep_acc:5.1f}%             | {inf_acc:5.1f}%")

    print("------------------------------------------------------------------------------------------\n")

    with open(output_report, "w", encoding="utf-8") as f:
        json.dump(all_reports, f, ensure_ascii=False, indent=2)

    print(f"Çoklu Model Karşılaştırma Raporu kaydedildi: {output_report}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Multi-Model Evidentiality Benchmark Comparison")
    parser.add_argument("files", nargs="*", help="List of result JSON files to compare (or glob pattern)")
    parser.add_argument("--output", type=str, default="multi_model_comparison.json", help="Output comparison JSON report")
    args = parser.parse_args()

    files = args.files if args.files else glob.glob("results*.json")
    compare_model_results(files, output_report=args.output)
