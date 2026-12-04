import json
import os
import re
import csv

def parse_answers_txt(txt_path):
    """Extract item details from an answers TXT log file."""
    if not os.path.exists(txt_path):
        return {}
    
    with open(txt_path, "r", encoding="utf-8") as f:
        content = f.read()
        
    blocks = content.split("============================================================")
    items_dict = {}
    
    for block in blocks:
        block = block.strip()
        if not block or "BENCHMARK RUN INITIALIZED" in block or "BENCHMARK EXECUTION SUMMARY" in block:
            continue
        
        lines = [l.strip() for l in block.split("\n") if l.strip()]
        if not lines:
            continue
            
        header_line = lines[0]
        prompt = ""
        response = ""
        evaluation = ""
        
        for l in lines[1:]:
            if l.startswith("Prompt:"):
                prompt = l.replace("Prompt:", "").strip()
            elif l.startswith("Response:"):
                response = l.replace("Response:", "").strip()
            elif l.startswith("Evaluation:"):
                evaluation = l.replace("Evaluation:", "").strip()
                
        m_id = re.search(r"ID:\s*(\S+)", header_line)
        item_id = m_id.group(1) if m_id else None
        
        m_type = re.search(r"Type:\s*(\S+)", header_line)
        test_type = m_type.group(1) if m_type else "OPEN_CLOZE"
        
        m_cond = re.search(r"Cond:\s*(\S+)", header_line)
        condition = m_cond.group(1) if m_cond else "DIRECT"
        
        is_correct = "CORRECT" in evaluation
        
        tokens = 0
        m_tok = re.search(r"Tokens:\s*(\d+)", evaluation)
        if m_tok:
            tokens = int(m_tok.group(1))

        m_num = re.search(r"Item\s*(\d+)/108", header_line)
        item_idx = int(m_num.group(1)) if m_num else None
        
        if item_idx:
            items_dict[item_idx] = {
                "item_idx": item_idx,
                "item_id": item_id,
                "scenario_id": item_id.split("_")[0] if (item_id and "_" in item_id) else item_id,
                "condition": condition,
                "confidence_level": condition,
                "test_type": test_type,
                "prompt": prompt,
                "expected_target": evaluation.split("(")[1].split(")")[0] if "(" in evaluation else "",
                "model_response": response,
                "is_correct": is_correct,
                "tokens_count": tokens
            }
            
    return items_dict


def rebuild_and_export_csv():
    """Build clean JSONs with condition/test_type stats, generate detailed CSV files, and export summary tables."""
    eval_dataset_path = "data/v2/dataset_v2_evaluation.jsonl"
    eval_items = []
    if os.path.exists(eval_dataset_path):
        with open(eval_dataset_path, "r", encoding="utf-8") as f:
            eval_items = [json.loads(line) for line in f]

    model_files = {
        "gemma_reasoning_off": ("answers_gemma_reasoning_off.txt", "results_gemma_reasoning_off.json", "google/gemma-4-e2b [Düşünme Modu: KAPALI]"),
        "gemma_reasoning_on": ("answers_gemma_reasoning_on.txt", "results_gemma_reasoning_on.json", "google/gemma-4-e2b [Düşünme Modu: AKTİF]"),
        "qwen3_4b": ("answers_qwen3_4b.txt", "results_qwen3_4b.json", "qwen/qwen3-4b-2507 [Standart / Non-Reasoning]")
    }

    all_model_parsed = {}

    for key, (txt_file, json_file, model_label) in model_files.items():
        parsed_map = parse_answers_txt(txt_file)
        
        if os.path.exists(json_file):
            try:
                with open(json_file, "r", encoding="utf-8") as jf:
                    jdata = json.load(jf)
                    jdetails = jdata[0].get("details", []) if isinstance(jdata, list) else jdata.get("details", [])
                    for idx, d in enumerate(jdetails, 1):
                        if idx not in parsed_map:
                            parsed_map[idx] = d
            except Exception as e:
                pass
                
        all_model_parsed[key] = parsed_map

        details_list = []
        correct_cnt = 0
        total_toks = 0

        condition_stats = {}
        test_type_stats = {}
        category_stats = {}

        for idx, base_item in enumerate(eval_items, 1):
            if idx in parsed_map:
                item_data = parsed_map[idx]
                item_data["item_id"] = base_item.get("item_id", item_data.get("item_id"))
                c = base_item.get("condition") or item_data.get("condition")
                t = base_item.get("test_type") or item_data.get("test_type")
                cat = base_item.get("category", "General")

                item_data["condition"] = c
                item_data["confidence_level"] = c
                item_data["test_type"] = t
                item_data["category"] = cat

                details_list.append(item_data)
                is_corr = item_data.get("is_correct", False)
                if is_corr:
                    correct_cnt += 1
                total_toks += item_data.get("tokens_count", 0)

                # Aggregate condition stats
                if c:
                    if c not in condition_stats:
                        condition_stats[c] = {"correct": 0, "total": 0}
                    condition_stats[c]["total"] += 1
                    if is_corr:
                        condition_stats[c]["correct"] += 1

                # Aggregate test_type stats
                if t:
                    if t not in test_type_stats:
                        test_type_stats[t] = {"correct": 0, "total": 0}
                    test_type_stats[t]["total"] += 1
                    if is_corr:
                        test_type_stats[t]["correct"] += 1

                # Aggregate category stats
                if cat:
                    if cat not in category_stats:
                        category_stats[cat] = {"correct": 0, "total": 0}
                    category_stats[cat]["total"] += 1
                    if is_corr:
                        category_stats[cat]["correct"] += 1

        tot_items = len(details_list)
        acc_pct = round((correct_cnt / tot_items * 100), 2) if tot_items > 0 else 0.0

        # Save updated JSON with condition_stats & test_type_stats
        json_obj = [{
            "dataset_name": "Turkish Evidentiality LLM Benchmark (V2 Evaluation)",
            "model_name": model_label,
            "version": "2.0.0",
            "total_items": tot_items,
            "correct_items": correct_cnt,
            "accuracy_percent": acc_pct,
            "total_predicted_tokens": total_toks,
            "condition_stats": condition_stats,
            "test_type_stats": test_type_stats,
            "category_stats": category_stats,
            "details": details_list
        }]

        with open(json_file, "w", encoding="utf-8") as jf:
            json.dump(json_obj, jf, ensure_ascii=False, indent=2)

        # Export individual model CSV
        csv_filename = json_file.replace(".json", ".csv")
        with open(csv_filename, "w", encoding="utf-8-sig", newline="") as cf:
            writer = csv.writer(cf)
            writer.writerow(["Index", "Item ID", "Category", "Condition", "Test Type", "Prompt", "Expected Target", "Model Response", "Is Correct", "Tokens"])
            for d in details_list:
                writer.writerow([
                    d.get("item_idx"),
                    d.get("item_id"),
                    d.get("category", "General"),
                    d.get("condition"),
                    d.get("test_type"),
                    d.get("prompt"),
                    d.get("expected_target"),
                    d.get("model_response"),
                    "DOĞRU" if d.get("is_correct") else "YANLIŞ",
                    d.get("tokens_count", 0)
                ])

        print(f"Model CSV oluşturuldu: {csv_filename} ({tot_items} İtem, Doğruluk: {acc_pct}%)")

    # 2. Export Master Consolidated CSV
    master_csv_path = "results_v2_all_models_detailed.csv"
    with open(master_csv_path, "w", encoding="utf-8-sig", newline="") as cf:
        writer = csv.writer(cf)
        writer.writerow([
            "Index", "Item ID", "Category", "Condition", "Test Type", "Prompt", "Expected Target",
            "Gemma OFF Response", "Gemma OFF Correct",
            "Gemma ON Response", "Gemma ON Correct",
            "Qwen3-4B Response", "Qwen3-4B Correct"
        ])

        for idx, base_item in enumerate(eval_items, 1):
            off_d = all_model_parsed["gemma_reasoning_off"].get(idx, {})
            on_d = all_model_parsed["gemma_reasoning_on"].get(idx, {})
            qwen_d = all_model_parsed["qwen3_4b"].get(idx, {})

            writer.writerow([
                idx,
                base_item.get("item_id"),
                base_item.get("category", "General"),
                base_item.get("condition"),
                base_item.get("test_type"),
                base_item.get("prompt_input"),
                base_item.get("expected_suffix") or base_item.get("correct_option"),
                off_d.get("model_response", "[Missing]"),
                "1" if off_d.get("is_correct") else "0",
                on_d.get("model_response", "[Missing]"),
                "1" if on_d.get("is_correct") else "0",
                qwen_d.get("model_response", "[Missing]"),
                "1" if qwen_d.get("is_correct") else "0"
            ])

    print(f"Birleşik Ana CSV oluşturuldu: {master_csv_path}")

    # 3. Export 3x3 Summary Matrix CSV
    matrix_csv_path = "matrix_3x3_summary.csv"
    with open(matrix_csv_path, "w", encoding="utf-8-sig", newline="") as cf:
        writer = csv.writer(cf)
        writer.writerow(["Model", "Condition", "Open Cloze", "Constrained Past", "Forced Choice A/B", "Condition Total Accuracy"])
        
        conds = ["DIRECT", "REPORTATIVE", "INFERENTIAL"]

        for key, (txt_file, json_file, model_label) in model_files.items():
            parsed_map = all_model_parsed[key]
            
            for c in conds:
                oc_corr = sum(1 for idx in parsed_map if parsed_map[idx].get("condition") == c and parsed_map[idx].get("test_type") == "OPEN_CLOZE" and parsed_map[idx].get("is_correct"))
                oc_tot = sum(1 for idx in parsed_map if parsed_map[idx].get("condition") == c and parsed_map[idx].get("test_type") == "OPEN_CLOZE")
                
                cp_corr = sum(1 for idx in parsed_map if parsed_map[idx].get("condition") == c and parsed_map[idx].get("test_type") == "CONSTRAINED_PAST" and parsed_map[idx].get("is_correct"))
                cp_tot = sum(1 for idx in parsed_map if parsed_map[idx].get("condition") == c and parsed_map[idx].get("test_type") == "CONSTRAINED_PAST")

                fc_corr = sum(1 for idx in parsed_map if parsed_map[idx].get("condition") == c and parsed_map[idx].get("test_type") == "FORCED_CHOICE_AB" and parsed_map[idx].get("is_correct"))
                fc_tot = sum(1 for idx in parsed_map if parsed_map[idx].get("condition") == c and parsed_map[idx].get("test_type") == "FORCED_CHOICE_AB")

                c_corr_tot = oc_corr + cp_corr + fc_corr
                c_tot_tot = oc_tot + cp_tot + fc_tot

                oc_str = f"{oc_corr}/{oc_tot} ({(oc_corr/oc_tot*100):.1f}%)" if oc_tot > 0 else "N/A"
                cp_str = f"{cp_corr}/{cp_tot} ({(cp_corr/cp_tot*100):.1f}%)" if cp_tot > 0 else "N/A"
                fc_str = f"{fc_corr}/{fc_tot} ({(fc_corr/fc_tot*100):.1f}%)" if fc_tot > 0 else "N/A"
                tot_str = f"{c_corr_tot}/{c_tot_tot} ({(c_corr_tot/c_tot_tot*100):.1f}%)" if c_tot_tot > 0 else "N/A"

                writer.writerow([model_label, c, oc_str, cp_str, fc_str, tot_str])

    print(f"3x3 Matris CSV Özet Raporu oluşturuldu: {matrix_csv_path}")


if __name__ == "__main__":
    rebuild_and_export_csv()
