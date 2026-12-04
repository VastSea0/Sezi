import json
import os
import csv
import re
from collections import Counter

def normalize_suffix(text):
    if not text:
        return "OTHER"
    c = text.strip().lower()
    
    if "(a)" in c or c.startswith("a") or c == "a":
        return "(A)"
    if "(b)" in c or c.startswith("b") or c == "b":
        return "(B)"

    direct_suffixes = ["dı", "di", "du", "dü", "tı", "ti", "tu", "tü"]
    indirect_suffixes = ["miş", "mış", "muş", "müş"]

    words = re.findall(r"\w+", c)
    if not words:
        return c.upper()
    
    last_word = words[-1]
    
    for suf in direct_suffixes:
        if last_word.endswith(suf) or c == suf or f"-{suf}" in c:
            return "-di"
            
    for suf in indirect_suffixes:
        if last_word.endswith(suf) or c == suf or f"-{suf}" in c:
            return "-miş"

    return c.upper()


def run_human_vs_llm_comparison():
    form_a_path = "data/answers/Türkçe Doğal Dil Kullanım Anketi — Form A.csv"
    key_path = "human_validation/answer_key.csv"

    if not os.path.exists(form_a_path):
        print(f"Hata: {form_a_path} bulunamadı.")
        return

    # Load Form A Answer Keys
    form_a_keys = []
    with open(key_path, "r", encoding="utf-8-sig") as f:
        form_a_keys = [row for row in csv.DictReader(f) if row["Form"] == "Form A"]
    form_a_keys = sorted(form_a_keys, key=lambda x: int(x["Form Item No"]))

    # Load Form A Human Responses
    p_rows = []
    with open(form_a_path, "r", encoding="utf-8-sig") as f:
        reader = csv.reader(f)
        headers = next(reader)
        p_rows = list(reader)

    # Load LLM Results
    llm_files = {
        "gemma_off": "results_gemma_reasoning_off.json",
        "gemma_on": "results_gemma_reasoning_on.json",
        "qwen": "results_qwen3_4b.json"
    }

    llm_details_map = {}
    for m_key, fname in llm_files.items():
        if os.path.exists(fname):
            with open(fname, "r", encoding="utf-8") as f:
                data = json.load(f)[0]
                llm_details_map[m_key] = {d["item_id"]: d for d in data.get("details", [])}

    comparison_results = []

    human_llm_matches = {"gemma_off": 0, "gemma_on": 0, "qwen": 0}
    total_valid_items = 0

    for q_idx, k_info in enumerate(form_a_keys, 1):
        q_col_idx = q_idx + 1
        if q_col_idx < len(headers):
            raw_answers = [row[q_col_idx] for row in p_rows if len(row) > q_col_idx]
            norm_answers = [normalize_suffix(a) for a in raw_answers]
            
            counts = Counter(norm_answers)
            human_majority, maj_cnt = counts.most_common(1)[0] if counts else ("NONE", 0)
            agreement_pct = round(maj_cnt / len(norm_answers) * 100, 1) if norm_answers else 0.0

            item_id = k_info["Item ID"]
            condition = k_info["Condition"]
            task_type = k_info["Task Type"]
            expected = k_info["Expected Target"]

            # LLM Answers
            g_off_item = llm_details_map.get("gemma_off", {}).get(item_id, {})
            g_on_item = llm_details_map.get("gemma_on", {}).get(item_id, {})
            qwen_item = llm_details_map.get("qwen", {}).get(item_id, {})

            g_off_ans = normalize_suffix(g_off_item.get("final_answer") or g_off_item.get("model_response"))
            g_on_ans = normalize_suffix(g_on_item.get("final_answer") or g_on_item.get("model_response"))
            qwen_ans = normalize_suffix(qwen_item.get("final_answer") or qwen_item.get("model_response"))

            # Check matches with Human Majority Vote
            match_g_off = (g_off_ans == human_majority)
            match_g_on = (g_on_ans == human_majority)
            match_qwen = (qwen_ans == human_majority)

            if match_g_off: human_llm_matches["gemma_off"] += 1
            if match_g_on: human_llm_matches["gemma_on"] += 1
            if match_qwen: human_llm_matches["qwen"] += 1
            total_valid_items += 1

            comparison_results.append({
                "Form Item No": q_idx,
                "Item ID": item_id,
                "Condition": condition,
                "Task Type": task_type,
                "Internal Expected Target": expected,
                "Human Majority Vote": human_majority,
                "Human Agreement Pct": f"{agreement_pct}%",
                "Gemma OFF Response": g_off_ans,
                "Gemma OFF Match": "1" if match_g_off else "0",
                "Gemma ON Response": g_on_ans,
                "Gemma ON Match": "1" if match_g_on else "0",
                "Qwen3-4B Response": qwen_ans,
                "Qwen3-4B Match": "1" if match_qwen else "0"
            })

    output_csv = "human_validation/human_vs_llm_comparison_form_a.csv"
    with open(output_csv, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(comparison_results[0].keys()))
        writer.writeheader()
        writer.writerows(comparison_results)

    print("\n==========================================================================================")
    print("HUMAN VS LLM COMPARISON REPORT (Form A - 11 Human Participants vs LLMs)")
    print("==========================================================================================")
    print(f"Total Evaluated Questions: {total_valid_items}")
    print(f" - Gemma 4 (Reasoning OFF) Alignment with Human Majority: {human_llm_matches['gemma_off']}/{total_valid_items} ({(human_llm_matches['gemma_off']/total_valid_items*100):.1f}%)")
    print(f" - Gemma 4 (Reasoning ON) Alignment with Human Majority: {human_llm_matches['gemma_on']}/{total_valid_items} ({(human_llm_matches['gemma_on']/total_valid_items*100):.1f}%)")
    print(f" - Qwen3-4B-2507 Alignment with Human Majority: {human_llm_matches['qwen']}/{total_valid_items} ({(human_llm_matches['qwen']/total_valid_items*100):.1f}%)")
    print("==========================================================================================\n")
    print(f"Comparison CSV Exported: {output_csv}")


if __name__ == "__main__":
    run_human_vs_llm_comparison()
