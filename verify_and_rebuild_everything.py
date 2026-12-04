import json
import os
import re
import csv

def extract_thought_and_final_answer(response_text):
    """Separate reasoning/thought trace from raw model final answer."""
    if not response_text:
        return "", ""

    if "<channel|>" in response_text:
        parts = response_text.split("<channel|>")
        thought = parts[0].replace("<|channel>thought", "").replace("Thinking Process:", "").strip()
        final_answer = parts[-1].strip()
    elif "<think>" in response_text:
        think_match = re.search(r"<think>(.*?)</think>", response_text, flags=re.DOTALL | re.IGNORECASE)
        if think_match:
            thought = think_match.group(1).strip()
            final_answer = re.sub(r"<think>.*?</think>", "", response_text, flags=re.DOTALL | re.IGNORECASE).strip()
        else:
            thought = ""
            final_answer = response_text.strip()
    else:
        thought = ""
        final_answer = response_text.strip()

    return thought, final_answer


def evaluate_cloze_response(response_text, expected_suffix, expected_full_sentence, permitted_suffixes=None):
    """Evaluate if model final answer predicted the correct suffix, full sentence, or permitted suffixes."""
    if not response_text:
        return False

    cleaned_resp = response_text.strip().lower()

    if permitted_suffixes:
        clean_permitted = [p.lstrip("-").strip().lower() for p in permitted_suffixes]
        for p in clean_permitted:
            if p in cleaned_resp or cleaned_resp.endswith(p):
                return True

    expected_suf = expected_suffix.strip().lower().lstrip("-") if expected_suffix else ""

    if cleaned_resp == expected_suf or cleaned_resp == f"-{expected_suf}" or cleaned_resp.startswith(f"-{expected_suf}") or cleaned_resp.startswith(expected_suf):
        return True

    if expected_full_sentence and expected_full_sentence.strip().lower() in cleaned_resp:
        return True

    if expected_suf and (cleaned_resp.endswith(expected_suf) or f" {expected_suf}" in cleaned_resp or f"-{expected_suf}" in cleaned_resp):
        return True

    # Evidential Family Match (Direct -di vs Indirect -miş)
    direct_family = {"di", "dı", "du", "dü", "ti", "tı", "tu", "tü"}
    indirect_family = {"miş", "müş", "muş", "müş", "mış"}

    tokens = re.findall(r'-\w+|\w+', cleaned_resp)
    cleaned_tokens = [t.lstrip("-") for t in tokens]

    if expected_suf in direct_family:
        if any(t in direct_family for t in cleaned_tokens) and not any(t in indirect_family for t in cleaned_tokens):
            return True
    elif expected_suf in indirect_family:
        if any(t in indirect_family for t in cleaned_tokens) and not any(t in direct_family for t in cleaned_tokens):
            return True

    return False


def evaluate_forced_choice_response(response_text, correct_option):
    """Evaluate if model final answer predicted option A or B correctly."""
    if not response_text or not correct_option:
        return False

    cleaned = response_text.strip().upper()

    match = re.search(r'\b([AB])\b|\(([AB])\)', cleaned)
    if match:
        extracted = match.group(1) or match.group(2)
        return extracted == correct_option.upper()

    return False


def parse_answers_txt_file(txt_path):
    """Parse TXT log file into structured entries by item index."""
    if not os.path.exists(txt_path):
        return {}

    with open(txt_path, "r", encoding="utf-8") as f:
        content = f.read()

    blocks = content.split("============================================================")
    parsed_items = {}

    for block in blocks:
        block = block.strip()
        if not block or "BENCHMARK RUN INITIALIZED" in block or "BENCHMARK EXECUTION SUMMARY" in block:
            continue

        lines = [l.strip() for l in block.split("\n") if l.strip()]
        if not lines:
            continue

        header_line = lines[0]
        
        # Extract full response block between Response: and Evaluation:
        resp_lines = []
        in_resp = False
        eval_line = ""

        for l in lines:
            if l.startswith("Response:"):
                in_resp = True
                resp_lines.append(l[9:].strip())
            elif l.startswith("Evaluation:"):
                in_resp = False
                eval_line = l[11:].strip()
            elif in_resp:
                resp_lines.append(l)

        full_resp_text = "\n".join(resp_lines).strip()
        thought_trace, final_ans = extract_thought_and_final_answer(full_resp_text)

        m_num = re.search(r"Item\s*(\d+)/108", header_line)
        item_idx = int(m_num.group(1)) if m_num else None

        tokens = 0
        m_tok = re.search(r"Tokens:\s*(\d+)", eval_line)
        if m_tok:
            tokens = int(m_tok.group(1))

        if item_idx:
            parsed_items[item_idx] = {
                "item_idx": item_idx,
                "header_line": header_line,
                "raw_response": full_resp_text,
                "thought_trace": thought_trace,
                "final_answer": final_ans,
                "eval_line": eval_line,
                "tokens_count": tokens
            }

    return parsed_items


def process_all_benchmark_models():
    """Verify 108/108 items for each model, separate thoughts, re-evaluate accuracy on raw final answers, and export CSVs."""
    eval_dataset_path = "data/v2/dataset_v2_evaluation.jsonl"
    if not os.path.exists(eval_dataset_path):
        print(f"Hata: {eval_dataset_path} bulunamadı.")
        return

    with open(eval_dataset_path, "r", encoding="utf-8") as f:
        eval_items = [json.loads(line) for line in f]

    print(f"V2 Değerlendirme Veri Seti Yüklendi: {len(eval_items)} İtem")

    models_config = {
        "gemma_reasoning_off": ("answers_gemma_reasoning_off.txt", "results_gemma_reasoning_off.json", "results_gemma_reasoning_off.csv", "google/gemma-4-e2b [Düşünme Modu: KAPALI]"),
        "gemma_reasoning_on": ("answers_gemma_reasoning_on.txt", "results_gemma_reasoning_on.json", "results_gemma_reasoning_on.csv", "google/gemma-4-e2b [Düşünme Modu: AKTİF]"),
        "qwen3_4b": ("answers_qwen3_4b.txt", "results_qwen3_4b.json", "results_qwen3_4b.csv", "qwen/qwen3-4b-2507 [Standart / Non-Reasoning]")
    }

    processed_data = {}

    for m_key, (txt_file, json_file, csv_file, model_label) in models_config.items():
        parsed_txt_map = parse_answers_txt_file(txt_file)
        
        # Load existing JSON details as backup
        existing_json_map = {}
        if os.path.exists(json_file):
            try:
                with open(json_file, "r", encoding="utf-8") as jf:
                    jdata = json.load(jf)
                    jdetails = jdata[0].get("details", []) if isinstance(jdata, list) else jdata.get("details", [])
                    for idx, d in enumerate(jdetails, 1):
                        existing_json_map[idx] = d
            except Exception as e:
                pass

        details_list = []
        correct_count = 0
        total_tokens = 0
        condition_stats = {}
        test_type_stats = {}
        category_stats = {}

        for idx, base_item in enumerate(eval_items, 1):
            item_id = base_item.get("item_id")
            scenario_id = base_item.get("scenario_id") or item_id.split("_")[0]
            category = base_item.get("category", "General")
            condition = base_item.get("condition")
            test_type = base_item.get("test_type")
            prompt = base_item.get("prompt_input")
            expected_suf = base_item.get("expected_suffix")
            expected_sent = base_item.get("expected_full_sentence")
            correct_opt = base_item.get("correct_option")
            permitted_sufs = base_item.get("permitted_suffixes")

            # Standardize test_type
            if not test_type:
                if "FORCED_CHOICE" in item_id or "_AB" in item_id:
                    test_type = "FORCED_CHOICE_AB"
                elif "CONSTRAINED" in item_id or "_CP" in item_id:
                    test_type = "CONSTRAINED_PAST"
                else:
                    test_type = "OPEN_CLOZE"

            # Standardize condition
            if not condition:
                if "DIRECT" in item_id:
                    condition = "DIRECT"
                elif "REPORTATIVE" in item_id:
                    condition = "REPORTATIVE"
                elif "INFERENTIAL" in item_id:
                    condition = "INFERENTIAL"
                else:
                    condition = "DIRECT"

            # Retrieve response text and thought trace
            txt_entry = parsed_txt_map.get(idx)
            json_entry = existing_json_map.get(idx)

            if txt_entry:
                thought_trace = txt_entry.get("thought_trace", "")
                final_answer = txt_entry.get("final_answer", "")
                tokens = txt_entry.get("tokens_count", 0)
            elif json_entry:
                raw_resp = json_entry.get("model_response", "")
                thought_trace, final_answer = extract_thought_and_final_answer(raw_resp)
                tokens = json_entry.get("tokens_count", 0)
            else:
                thought_trace = ""
                final_answer = "[Missing]"
                tokens = 0

            # Re-evaluate accuracy strictly on raw model final answer
            is_forced_choice = (test_type == "FORCED_CHOICE_AB")
            if is_forced_choice:
                is_correct = evaluate_forced_choice_response(final_answer, correct_opt)
                expected_target = f"Option {correct_opt}" if correct_opt else ""
            else:
                is_correct = evaluate_cloze_response(final_answer, expected_suf, expected_sent, permitted_sufs)
                expected_target = f"Suffix: -{expected_suf}" if expected_suf else ""

            if is_correct:
                correct_count += 1
            total_tokens += tokens

            # Aggregate stats
            if condition not in condition_stats:
                condition_stats[condition] = {"correct": 0, "total": 0}
            condition_stats[condition]["total"] += 1
            if is_correct:
                condition_stats[condition]["correct"] += 1

            if test_type not in test_type_stats:
                test_type_stats[test_type] = {"correct": 0, "total": 0}
            test_type_stats[test_type]["total"] += 1
            if is_correct:
                test_type_stats[test_type]["correct"] += 1

            if category not in category_stats:
                category_stats[category] = {"correct": 0, "total": 0}
            category_stats[category]["total"] += 1
            if is_correct:
                category_stats[category]["correct"] += 1

            detail_item = {
                "item_idx": idx,
                "item_id": item_id,
                "scenario_id": scenario_id,
                "category": category,
                "condition": condition,
                "confidence_level": condition,
                "test_type": test_type,
                "prompt": prompt,
                "expected_target": expected_target,
                "thought_trace": thought_trace,
                "final_answer": final_answer,
                "model_response": final_answer,  # Final answer stored cleanly!
                "is_correct": is_correct,
                "tokens_count": tokens
            }
            details_list.append(detail_item)

        total_items = len(details_list)
        accuracy = round((correct_count / total_items * 100), 2) if total_items > 0 else 0.0

        processed_data[m_key] = {
            "model_label": model_label,
            "json_file": json_file,
            "csv_file": csv_file,
            "total_items": total_items,
            "correct_items": correct_count,
            "accuracy_percent": accuracy,
            "condition_stats": condition_stats,
            "test_type_stats": test_type_stats,
            "category_stats": category_stats,
            "details": details_list
        }

        # Save updated JSON
        json_obj = [{
            "dataset_name": "Turkish Evidentiality LLM Benchmark (V2 Evaluation)",
            "model_name": model_label,
            "version": "2.0.0",
            "total_items": total_items,
            "correct_items": correct_count,
            "accuracy_percent": accuracy,
            "total_predicted_tokens": total_tokens,
            "condition_stats": condition_stats,
            "test_type_stats": test_type_stats,
            "category_stats": category_stats,
            "details": details_list
        }]

        with open(json_file, "w", encoding="utf-8") as jf:
            json.dump(json_obj, jf, ensure_ascii=False, indent=2)

        # Export individual model CSV (with Thought Trace column if present)
        with open(csv_file, "w", encoding="utf-8-sig", newline="") as cf:
            writer = csv.writer(cf)
            if "reasoning_on" in m_key:
                writer.writerow(["Index", "Item ID", "Category", "Condition", "Test Type", "Prompt", "Expected Target", "Final Answer", "Reasoning Trace (Thought)", "Is Correct", "Tokens"])
                for d in details_list:
                    writer.writerow([
                        d["item_idx"], d["item_id"], d["category"], d["condition"], d["test_type"],
                        d["prompt"], d["expected_target"], d["final_answer"], d["thought_trace"],
                        "DOĞRU" if d["is_correct"] else "YANLIŞ", d["tokens_count"]
                    ])
            else:
                writer.writerow(["Index", "Item ID", "Category", "Condition", "Test Type", "Prompt", "Expected Target", "Final Answer", "Is Correct", "Tokens"])
                for d in details_list:
                    writer.writerow([
                        d["item_idx"], d["item_id"], d["category"], d["condition"], d["test_type"],
                        d["prompt"], d["expected_target"], d["final_answer"],
                        "DOĞRU" if d["is_correct"] else "YANLIŞ", d["tokens_count"]
                    ])

        print(f"Model Doğrulandı ve CSV Üretildi: {csv_file} -> {total_items}/108 İtem, Doğruluk: {accuracy}%")

    # Master Consolidated CSV
    master_csv_path = "results_v2_all_models_detailed.csv"
    with open(master_csv_path, "w", encoding="utf-8-sig", newline="") as cf:
        writer = csv.writer(cf)
        writer.writerow([
            "Index", "Item ID", "Category", "Condition", "Test Type", "Prompt", "Expected Target",
            "Gemma OFF Final Answer", "Gemma OFF Correct",
            "Gemma ON Final Answer", "Gemma ON Reasoning Trace", "Gemma ON Correct",
            "Qwen3-4B Final Answer", "Qwen3-4B Correct"
        ])

        total_eval_items_len = len(eval_items)
        for idx in range(total_eval_items_len):
            off_d = processed_data["gemma_reasoning_off"]["details"][idx]
            on_d = processed_data["gemma_reasoning_on"]["details"][idx]
            qwen_d = processed_data["qwen3_4b"]["details"][idx]


            writer.writerow([
                idx + 1,
                off_d["item_id"],
                off_d["category"],
                off_d["condition"],
                off_d["test_type"],
                off_d["prompt"],
                off_d["expected_target"],
                off_d["final_answer"],
                "1" if off_d["is_correct"] else "0",
                on_d["final_answer"],
                on_d["thought_trace"],
                "1" if on_d["is_correct"] else "0",
                qwen_d["final_answer"],
                "1" if qwen_d["is_correct"] else "0"
            ])

    print(f"Master Birleşik CSV Üretildi: {master_csv_path}")

    # Summary 3x3 Matrix CSV
    matrix_csv_path = "matrix_3x3_summary.csv"
    with open(matrix_csv_path, "w", encoding="utf-8-sig", newline="") as cf:
        writer = csv.writer(cf)
        writer.writerow(["Model", "Condition", "Open Cloze", "Constrained Past", "Forced Choice A/B", "Condition Total Accuracy"])

        conds = ["DIRECT", "REPORTATIVE", "INFERENTIAL"]
        tasks = ["OPEN_CLOZE", "CONSTRAINED_PAST", "FORCED_CHOICE_AB"]

        for m_key, p_data in processed_data.items():
            model_label = p_data["model_label"]
            details = p_data["details"]

            for c in conds:
                oc_corr = sum(1 for d in details if d["condition"] == c and d["test_type"] == "OPEN_CLOZE" and d["is_correct"])
                oc_tot = sum(1 for d in details if d["condition"] == c and d["test_type"] == "OPEN_CLOZE")

                cp_corr = sum(1 for d in details if d["condition"] == c and d["test_type"] == "CONSTRAINED_PAST" and d["is_correct"])
                cp_tot = sum(1 for d in details if d["condition"] == c and d["test_type"] == "CONSTRAINED_PAST")

                fc_corr = sum(1 for d in details if d["condition"] == c and d["test_type"] == "FORCED_CHOICE_AB" and d["is_correct"])
                fc_tot = sum(1 for d in details if d["condition"] == c and d["test_type"] == "FORCED_CHOICE_AB")

                c_corr_tot = oc_corr + cp_corr + fc_corr
                c_tot_tot = oc_tot + cp_tot + fc_tot

                oc_str = f"{oc_corr}/{oc_tot} ({(oc_corr/oc_tot*100):.1f}%)" if oc_tot > 0 else "N/A"
                cp_str = f"{cp_corr}/{cp_tot} ({(cp_corr/cp_tot*100):.1f}%)" if cp_tot > 0 else "N/A"
                fc_str = f"{fc_corr}/{fc_tot} ({(fc_corr/fc_tot*100):.1f}%)" if fc_tot > 0 else "N/A"
                tot_str = f"{c_corr_tot}/{c_tot_tot} ({(c_corr_tot/c_tot_tot*100):.1f}%)" if c_tot_tot > 0 else "N/A"

                writer.writerow([model_label, c, oc_str, cp_str, fc_str, tot_str])

    print(f"3x3 Matris Özet CSV Üretildi: {matrix_csv_path}")


if __name__ == "__main__":
    process_all_benchmark_models()
