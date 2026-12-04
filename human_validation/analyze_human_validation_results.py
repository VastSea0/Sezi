import json
import os
import csv
import argparse
from collections import Counter

def normalize_response(resp_str):
    """Normalize participant response text into -di, -miş, (A), or (B)."""
    if not resp_str:
        return "OTHER"
    
    clean = resp_str.strip().lower()
    
    if "(a)" in clean or clean == "a":
        return "(A)"
    if "(b)" in clean or clean == "b":
        return "(B)"

    direct_family = {"di", "dı", "du", "dü", "ti", "tı", "tu", "tü", "kesildi", "oldu", "yağdı", "patladı", "çöktü", "kazandı", "açıldı"}
    indirect_family = {"miş", "mış", "muş", "müş", "kesilmiş", "olmuş", "yağmış", "patlamış", "çökmüş", "kazanmış", "açılmış"}

    for tok in clean.split():
        tok_clean = tok.lstrip("-")
        if any(tok_clean.endswith(x) for x in direct_family):
            return "-di"
        if any(tok_clean.endswith(x) for x in indirect_family):
            return "-miş"

    if any(x in clean for x in ["di", "dı", "du", "dü", "ti", "tı", "tu", "tü"]):
        return "-di"
    if any(x in clean for x in ["miş", "mış", "muş", "müş"]):
        return "-miş"

    return clean.upper()


def calculate_fleiss_kappa(ratings_matrix):
    """
    Calculate Fleiss' Kappa (κ) for inter-rater agreement.
    ratings_matrix: list of lists, where each row is [n_category_1, n_category_2, ...] for item i.
    """
    N = len(ratings_matrix)  # Total number of items
    if N == 0:
        return 0.0

    k = len(ratings_matrix[0])  # Total number of categories
    n = sum(ratings_matrix[0])  # Total number of raters per item

    if n <= 1:
        return 1.0  # Perfect agreement if single rater

    # Calculate P_i for each item
    P_i = []
    for row in ratings_matrix:
        sum_sq = sum(count**2 for count in row)
        p_val = (sum_sq - n) / (n * (n - 1))
        P_i.append(p_val)

    P_bar = sum(P_i) / N

    # Calculate P_e (chance agreement)
    col_sums = [sum(ratings_matrix[i][j] for i in range(N)) for j in range(k)]
    p_j = [col_sum / (N * n) for col_sum in col_sums]
    P_bar_e = sum(pj**2 for pj in p_j)

    if P_bar_e == 1.0:
        return 1.0

    kappa = (P_bar - P_bar_e) / (1.0 - P_bar_e)
    return round(kappa, 4)


def analyze_survey_results(csv_path="human_validation/survey_responses_mock.csv", key_path="human_validation/answer_key.csv", output_dir="human_validation"):
    """Analyze human validation survey results, compute majority votes, Fleiss' Kappa, and flag controversial items."""
    if not os.path.exists(csv_path):
        print(f"Hata: Ankete ait {csv_path} bulunamadı.")
        return

    if not os.path.exists(key_path):
        print(f"Hata: Cevap anahtarı {key_path} bulunamadı.")
        return

    # 1. Load secret answer key
    answer_keys = []
    with open(key_path, "r", encoding="utf-8-sig") as f:
        answer_keys = [row for row in csv.DictReader(f)]

    # Map (Form, Form Item No) -> key info
    key_lookup = {}
    for k in answer_keys:
        f_name = k["Form"]
        q_no = int(k["Form Item No"])
        key_lookup[(f_name, q_no)] = k

    # 2. Load participant responses
    responses = []
    with open(csv_path, "r", encoding="utf-8-sig") as f:
        responses = [row for row in csv.DictReader(f)]

    print(f"\n==========================================================================================")
    print(f"HUMAN VALIDATION SURVEY ANALYSIS REPORT")
    print(f"Input Responses File: {csv_path}")
    print(f"Total Participants Analyzed: {len(responses)}")
    print(f"==========================================================================================\n")

    # 3. Track Quality Control (Attention Check) Flags per Participant
    qc_flags = []
    participant_clean_responses = []

    for p in responses:
        p_id = p.get("Katılımcı ID") or p.get("Participant ID") or "P_UNKNOWN"
        p_form = p.get("Form Türü") or p.get("Form") or "Form A"
        
        control_failures = 0
        total_controls = 0

        # Check answers on control questions Q1..Q41
        for col_name, val in p.items():
            if col_name.startswith("Soru_"):
                try:
                    q_no = int(col_name.replace("Soru_", ""))
                except ValueError:
                    continue
                
                key_info = key_lookup.get((p_form, q_no))
                if key_info and key_info["Is Control Item"] == "EVET":
                    total_controls += 1
                    norm_ans = normalize_response(val)
                    expected = key_info["Expected Target"]
                    
                    # Permitted control suffixes check
                    if "-di" in norm_ans and "-di" not in expected and "Permitted" in expected and "-di" not in expected:
                        control_failures += 1

        if control_failures > 1:
            qc_flags.append({
                "Katılımcı ID": p_id,
                "Form": p_form,
                "Kontrol Sorusu Hata Sayısı": control_failures,
                "Durum": "DİKKATSİZ / GÜVENİLSİZ (FİLTRELENDİ)"
            })
        else:
            participant_clean_responses.append(p)

    print(f"Dikkatsiz Katılımcı Uyarısı (QC Flags): {len(qc_flags)} kişi filtrelendi. Temiz Katılımcı Sayısı: {len(participant_clean_responses)}")

    # 4. Group responses by Item ID (Across Form A, B, C)
    item_responses = {}

    for p in participant_clean_responses:
        p_form = p.get("Form Türü") or p.get("Form")
        for col_name, val in p.items():
            if col_name.startswith("Soru_"):
                try:
                    q_no = int(col_name.replace("Soru_", ""))
                except ValueError:
                    continue
                
                key_info = key_lookup.get((p_form, q_no))
                if key_info:
                    item_id = key_info["Item ID"]
                    if item_id not in item_responses:
                        item_responses[item_id] = {
                            "key_info": key_info,
                            "answers": []
                        }
                    norm_ans = normalize_response(val)
                    item_responses[item_id]["answers"].append(norm_ans)

    # 5. Process Item Majority Votes, Agreement & Fleiss' Kappa Matrix
    human_validated_items = []
    controversial_items = []
    ratings_matrix = []

    cat_options = ["-di", "-miş", "(A)", "(B)"]

    for item_id, data in sorted(item_responses.items(), key=lambda x: x[0]):
        key_info = data["key_info"]
        ans_list = data["answers"]
        total_raters = len(ans_list)

        counts = Counter(ans_list)
        majority_vote, majority_count = counts.most_common(1)[0]
        agreement_pct = round((majority_count / total_raters * 100), 2) if total_raters > 0 else 0.0

        # Ratings row for Fleiss' Kappa
        row = [counts.get(opt, 0) for opt in cat_options]
        ratings_matrix.append(row)

        expected_target = key_info["Expected Target"]
        is_control = key_info["Is Control Item"] == "EVET"

        item_res = {
            "item_id": item_id,
            "category": key_info["Category"],
            "condition": key_info["Condition"],
            "task_type": key_info["Task Type"],
            "expected_target": expected_target,
            "human_majority_vote": majority_vote,
            "majority_agreement_percent": agreement_pct,
            "total_raters": total_raters,
            "response_distribution": dict(counts),
            "is_control_item": is_control,
            "validation_status": "HUMAN_VALIDATED" if agreement_pct >= 65.0 else "CONTROVERSIAL"
        }

        human_validated_items.append(item_res)

        if agreement_pct < 65.0 or (majority_count <= total_raters / 2):
            controversial_items.append(item_res)

    # Calculate Fleiss' Kappa
    overall_kappa = calculate_fleiss_kappa(ratings_matrix)

    print("\n------------------------------------------------------------------------------------------")
    print("1. HUMANS & ANNOTATOR AGREEMENT METRICS")
    print("------------------------------------------------------------------------------------------")
    print(f" - Toplam İncelemen Değerlendirme Maddesi: {len(human_validated_items)}")
    print(f" - Katılımcılar Arası Fleiss' Kappa (κ): {overall_kappa:.4f} ({'YÜKSEK UYUM (Strong Consensus)' if overall_kappa >= 0.70 else 'ORTA UYUM'})")
    print(f" - İnsan Tarafından Doğrulanmış Maddeler (Agreement >= %65): {len(human_validated_items) - len(controversial_items)} / {len(human_validated_items)}")
    print(f" - Tartışmalı / Düşük Uzlaşı Maddeleri (Agreement < %65): {len(controversial_items)}")
    print("------------------------------------------------------------------------------------------\n")

    # 6. Save Output Files in human_validation/
    os.makedirs(output_dir, exist_ok=True)

    # A. Human Validated Gold Labels JSON
    gold_json_path = os.path.join(output_dir, "human_validated_gold_labels.json")
    with open(gold_json_path, "w", encoding="utf-8") as f:
        json.dump(human_validated_items, f, ensure_ascii=False, indent=2)

    # B. Human Validated Gold Labels CSV
    gold_csv_path = os.path.join(output_dir, "human_validated_gold_labels.csv")
    with open(gold_csv_path, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["Item ID", "Category", "Condition", "Task Type", "Internal Expected Target", "Human Majority Vote", "Agreement Percent", "Raters Count", "Validation Status"])
        for item in human_validated_items:
            writer.writerow([item["item_id"], item["category"], item["condition"], item["task_type"], item["expected_target"], item["human_majority_vote"], f"{item['majority_agreement_percent']}%", item["total_raters"], item["validation_status"]])

    # C. Controversial Items CSV
    cont_csv_path = os.path.join(output_dir, "controversial_items.csv")
    with open(cont_csv_path, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["Item ID", "Category", "Condition", "Task Type", "Internal Expected Target", "Human Majority Vote", "Agreement Percent", "Distribution"])
        for item in controversial_items:
            writer.writerow([item["item_id"], item["category"], item["condition"], item["task_type"], item["expected_target"], item["human_majority_vote"], f"{item['majority_agreement_percent']}%", json.dumps(item["response_distribution"], ensure_ascii=False)])

    # D. QC Flags CSV
    qc_csv_path = os.path.join(output_dir, "quality_control_flags.csv")
    with open(qc_csv_path, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["Katılımcı ID", "Form", "Kontrol Hata Sayısı", "Durum"])
        for q in qc_flags:
            writer.writerow([q["Katılımcı ID"], q["Form"], q["Kontrol Sorusu Hata Sayısı"], q["Durum"]])

    print(f"Çıktılar Başarıyla Oluşturuldu:")
    print(f" - Doğrulanmış Altın Etiketler JSON: {gold_json_path}")
    print(f" - Doğrulanmış Altın Etiketler CSV: {gold_csv_path}")
    print(f" - Tartışmalı Maddeler CSV: {cont_csv_path}")
    print(f" - Kalite Kontrol / Dikkatsizlik Bayrakları CSV: {qc_csv_path}\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Analyze Human Validation Survey Results")
    parser.add_argument("--input", type=str, default="human_validation/survey_responses_mock.csv", help="Input CSV survey responses file")
    parser.add_argument("--key", type=str, default="human_validation/answer_key.csv", help="Secret answer key CSV file")
    args = parser.parse_args()

    analyze_survey_results(csv_path=args.input, key_path=args.key)
