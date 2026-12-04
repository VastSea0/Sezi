import json
import os
import sys
import argparse

def analyze_v2_results(results_file="results_v2.json", output_report="v2_diagnostic_report.json"):
    """Perform in-depth diagnostic analysis on V2 evaluation results."""
    if not os.path.exists(results_file):
        print(f"Hata: {results_file} bulunamadı.")
        return None

    with open(results_file, "r", encoding="utf-8") as f:
        data = json.load(f)

    if not data:
        print("Hata: Sonuç dosyası boş.")
        return None

    summary = data[0] if isinstance(data, list) else data
    dataset_name = summary.get("dataset_name", "V2 Benchmark")
    model_name = summary.get("model_name", "Unknown Model")
    details = summary.get("details", [])

    print(f"\n==========================================================================================")
    print(f"DIAGNOSTIC ANALYSIS REPORT: {dataset_name}")
    print(f"AI Model Evaluated: {model_name}")
    print(f"Total Evaluated Items: {len(details)}")
    print(f"==========================================================================================\n")

    conds = ["DIRECT", "REPORTATIVE", "INFERENTIAL"]
    tasks = ["OPEN_CLOZE", "CONSTRAINED_PAST", "FORCED_CHOICE_AB"]

    # 1. 3x3 Matrix Calculation
    matrix = {c: {t: {"correct": 0, "total": 0, "predicted_di": 0, "predicted_mis": 0} for t in tasks} for c in conds}
    category_map = {}
    verb_map = {}

    for item in details:
        c = item.get("condition") or item.get("confidence_level")
        t = item.get("test_type")
        cat = item.get("category", "general")
        resp = str(item.get("model_response", "")).lower()
        is_corr = item.get("is_correct", False)

        # Matrix stats
        if c in matrix and t in matrix[c]:
            matrix[c][t]["total"] += 1
            if is_corr:
                matrix[c][t]["correct"] += 1

            if any(x in resp for x in ["di", "dı", "du", "dü", "ti", "tı", "tu", "tü"]):
                matrix[c][t]["predicted_di"] += 1
            if any(x in resp for x in ["miş", "mış", "muş", "müş"]):
                matrix[c][t]["predicted_mis"] += 1

        # Category stats
        if cat not in category_map:
            category_map[cat] = {"correct": 0, "total": 0}
        category_map[cat]["total"] += 1
        if is_corr:
            category_map[cat]["correct"] += 1

        # Verb stats (extract verb from prompt or item if available)
        prompt = item.get("prompt", "")
        verb = None
        if "Fiil: " in prompt:
            verb = prompt.split("Fiil: ")[1].split("\n")[0].strip()
        
        if verb:
            if verb not in verb_map:
                verb_map[verb] = {"correct": 0, "total": 0}
            verb_map[verb]["total"] += 1
            if is_corr:
                verb_map[verb]["correct"] += 1

    # Print 3x3 Matrix Table
    print("------------------------------------------------------------------------------------------")
    print("1. CONDITION x TASK TYPE (3x3 MATRIX)")
    print("------------------------------------------------------------------------------------------")
    print(f"{'Condition':<15} | {'OPEN_CLOZE':<16} | {'CONSTRAINED_PAST':<18} | {'FORCED_CHOICE_AB':<18} | {'TOTAL':<14}")
    print("-" * 90)

    matrix_report = {}
    for c in conds:
        c_corr = sum(matrix[c][t]["correct"] for t in tasks)
        c_tot = sum(matrix[c][t]["total"] for t in tasks)
        c_acc = (c_corr / c_tot * 100) if c_tot > 0 else 0
        
        matrix_report[c] = {}
        row_str = f"{c:<15} | "
        for t in tasks:
            corr = matrix[c][t]["correct"]
            tot = matrix[c][t]["total"]
            acc = (corr / tot * 100) if tot > 0 else 0
            matrix_report[c][t] = {"correct": corr, "total": tot, "accuracy_percent": round(acc, 2)}
            row_str += f"{corr:2d}/{tot:2d} ({acc:5.1f}%)     | "
        
        matrix_report[c]["TOTAL"] = {"correct": c_corr, "total": c_tot, "accuracy_percent": round(c_acc, 2)}
        row_str += f"{c_corr:2d}/{c_tot:2d} ({c_acc:5.1f}%)"
        print(row_str)

    print("-" * 90)

    # Calculate overall task totals
    print(f"{'TOTAL':<15} | ", end="")
    for t in tasks:
        t_corr = sum(matrix[c][t]["correct"] for c in conds)
        t_tot = sum(matrix[c][t]["total"] for c in conds)
        t_acc = (t_corr / t_tot * 100) if t_tot > 0 else 0
        print(f"{t_corr:2d}/{t_tot:2d} ({t_acc:5.1f}%)     | ", end="")
    
    tot_corr = summary.get("correct_items", 0)
    tot_all = summary.get("total_items", len(details))
    tot_acc = summary.get("accuracy_percent", 0.0)
    print(f"{tot_corr:2d}/{tot_all:2d} ({tot_acc:5.1f}%)")
    print("------------------------------------------------------------------------------------------\n")

    # 2. Category Performance (Domains)
    print("------------------------------------------------------------------------------------------")
    print("2. DOMAIN / CATEGORY PERFORMANCE (10 DOMAINS)")
    print("------------------------------------------------------------------------------------------")
    category_report = {}
    for cat, stats in sorted(category_map.items(), key=lambda x: x[0]):
        acc = (stats["correct"] / stats["total"] * 100) if stats["total"] > 0 else 0
        category_report[cat] = {"correct": stats["correct"], "total": stats["total"], "accuracy_percent": round(acc, 2)}
        print(f" - {cat:<20}: {stats['correct']:2d}/{stats['total']:2d} ({acc:5.1f}%)")

    # 3. Verb Performance (if available)
    verb_report = {}
    if verb_map:
        print("\n------------------------------------------------------------------------------------------")
        print("3. TARGET VERB PERFORMANCE & SHORTCUT ASSESSMENT")
        print("------------------------------------------------------------------------------------------")
        for verb, stats in sorted(verb_map.items(), key=lambda x: x[0]):
            acc = (stats["correct"] / stats["total"] * 100) if stats["total"] > 0 else 0
            verb_report[verb] = {"correct": stats["correct"], "total": stats["total"], "accuracy_percent": round(acc, 2)}
            print(f" - {verb:<20}: {stats['correct']:2d}/{stats['total']:2d} ({acc:5.1f}%)")

    report_data = {
        "dataset_name": dataset_name,
        "model_name": model_name,
        "overall_accuracy_percent": tot_acc,
        "matrix_3x3": matrix_report,
        "category_performance": category_report,
        "verb_performance": verb_report
    }

    with open(output_report, "w", encoding="utf-8") as f:
        json.dump(report_data, f, ensure_ascii=False, indent=2)

    print(f"\nTeşhis Raporu kaydedildi: {output_report}")
    return report_data


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Analyze V2 Evidentiality Evaluation Results")
    parser.add_argument("--results", type=str, default="results_v2.json", help="Input results JSON file")
    parser.add_argument("--output", type=str, default="v2_diagnostic_report.json", help="Output report JSON file")
    args = parser.parse_args()

    analyze_v2_results(results_file=args.results, output_report=args.output)
