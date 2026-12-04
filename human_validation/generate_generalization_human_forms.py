import json
import os
import random
import csv

def generate_generalization_human_forms():
    """Generate Human Validation Forms (Form A, B, C) and Secret Answer Keys for the 72-item Generalization Test Set."""
    gen_test_path = "data/v2/dataset_v2_generalization_test.jsonl"
    ctrl_path = "data/v2/dataset_v2_ambiguity_control.jsonl"
    output_dir = "human_validation"

    if not os.path.exists(gen_test_path):
        print(f"Hata: {gen_test_path} bulunamadı.")
        return

    with open(gen_test_path, "r", encoding="utf-8") as f:
        gen_items = [json.loads(line) for line in f]

    ctrl_items = []
    if os.path.exists(ctrl_path):
        with open(ctrl_path, "r", encoding="utf-8") as f:
            ctrl_items = [json.loads(line) for line in f][:5]

    # Group into 24 base scenarios (8 events x 3 conditions)
    scenarios = {}
    for item in gen_items:
        item_id = item["item_id"]
        base_id = item_id.rsplit("_", 1)[0]
        task_type = item["task_type"]
        if base_id not in scenarios:
            scenarios[base_id] = {}
        scenarios[base_id][task_type] = item

    base_ids = sorted(list(scenarios.keys()))
    print(f"Toplam 24 Genelleştirme Temel Senaryo Tespiti Başarılı: {len(base_ids)} adet")

    task_order = ["OPEN_CLOZE", "CONSTRAINED_PAST", "FORCED_CHOICE_AB"]
    form_names = ["Form A (Generalization)", "Form B (Generalization)", "Form C (Generalization)"]

    forms = {f: [] for f in form_names}
    answer_keys = []

    # Latin-Square Rotation
    for idx, base_id in enumerate(base_ids):
        tasks = scenarios[base_id]
        for f_idx, f_name in enumerate(form_names):
            assigned_task = task_order[(idx + f_idx) % 3]
            selected_item = tasks.get(assigned_task)
            if selected_item:
                forms[f_name].append({"item": selected_item, "is_control": False})

    # Add 5 Control Items
    for f_name in form_names:
        for ctrl in ctrl_items:
            forms[f_name].append({"item": ctrl, "is_control": True})

    os.makedirs(output_dir, exist_ok=True)
    seed_map = {"Form A (Generalization)": 701, "Form B (Generalization)": 702, "Form C (Generalization)": 703}

    for f_name in form_names:
        random.seed(seed_map[f_name])
        shuffled = list(forms[f_name])
        random.shuffle(shuffled)

        md_lines = []
        md_lines.append(f"# Türkçe Doğal Dil Kullanım Anketi — Genelleştirme Seti {f_name}\n")
        md_lines.append("> **Talimat:** Değerli katılımcı, aşağıda günlük hayatta karşılaşabileceğimiz farklı kısa durumlar yer almaktadır. Lütfen her durumu dikkatlice okuyup Türkçe anadil sezginize göre **size en doğal gelen ve ilk aklınıza gelen** cümleyi yazınız/işaretleyiniz. Doğru veya yanlış cevap yoktur, tamamen doğal sezginiz önemlidir. Katılımınız için teşekkür ederiz.\n")
        md_lines.append("---\n")

        for q_idx, entry in enumerate(shuffled, 1):
            item = entry["item"]
            is_ctrl = entry["is_control"]

            if is_ctrl:
                item_id = item.get("control_id")
                category = item.get("category", "genel")
                condition = "AMBIGUOUS"
                task_type = "OPEN_CLOZE"
                context = item.get("context", "")
                prompt_text = item.get("target_sentence", "")
                expected_target = f"Permitted: {', '.join(item.get('permitted_suffixes', []))}"
            else:
                item_id = item.get("item_id")
                category = item.get("category", "genel")
                condition = item.get("condition", "DIRECT")
                task_type = item.get("task_type", "OPEN_CLOZE")
                context = item.get("context", "")
                prompt_text = item.get("prompt", "")
                expected_target = item.get("expected_suffix") or item.get("correct_option") or item.get("expected_full_sentence")

            answer_keys.append({
                "Form": f_name,
                "Form Item No": q_idx,
                "Item ID": item_id,
                "Category": category,
                "Condition": condition,
                "Task Type": task_type,
                "Expected Target": expected_target,
                "Is Control Item": "EVET" if is_ctrl else "HAYIR"
            })

            md_lines.append(f"### Soru {q_idx}")
            md_lines.append(f"**Durum:** {context}\n")

            if task_type == "OPEN_CLOZE" or is_ctrl:
                sent = prompt_text.split(":\n")[-1] if ":\n" in prompt_text else prompt_text
                md_lines.append(f"**Cümle:** {sent}")
                md_lines.append("**Soru:** Yukarıdaki durumu düşündüğünüzde, boş bırakılan yeri anadil sezginizle en doğal şekilde tamamlayınız.")
                md_lines.append("*Yanıtınız:* _______________\n")
            elif task_type == "CONSTRAINED_PAST":
                sent = prompt_text.split(":\n")[-1] if ":\n" in prompt_text else prompt_text
                md_lines.append(f"**Cümle:** {sent}")
                md_lines.append("**Soru:** Yukarıdaki durumu göz önüne alarak parantez içindeki fiili cümlenin akışına en uygun şekilde çekimleyip yazınız.")
                md_lines.append("*Yanıtınız:* _______________\n")
            elif task_type == "FORCED_CHOICE_AB":
                opt_a = item.get("option_a", "(A) Seçenek A")
                opt_b = item.get("option_b", "(B) Seçenek B")
                md_lines.append("**Seçenekler:**")
                md_lines.append(f"  [ ] (A) {opt_a}")
                md_lines.append(f"  [ ] (B) {opt_b}")
                md_lines.append("**Soru:** Bu durum için kulağınıza en doğal gelen seçeneği işaretleyiniz.\n")

            md_lines.append("---\n")

        safe_name = f_name.lower().replace(" ", "_").replace("(", "").replace(")", "")
        form_file = os.path.join(output_dir, f"{safe_name}.md")
        with open(form_file, "w", encoding="utf-8") as ff:
            ff.write("\n".join(md_lines))

        print(f"Genelleştirme Anket Formu Oluşturuldu: {form_file} (29 Madde)")

    # Save Secret Answer Key
    key_csv_path = os.path.join(output_dir, "generalization_answer_key.csv")
    with open(key_csv_path, "w", encoding="utf-8-sig", newline="") as kcf:
        writer = csv.writer(kcf)
        writer.writerow(["Form", "Form Item No", "Item ID", "Category", "Condition", "Task Type", "Expected Target", "Is Control Item"])
        for k in answer_keys:
            writer.writerow([k["Form"], k["Form Item No"], k["Item ID"], k["Category"], k["Condition"], k["Task Type"], k["Expected Target"], k["Is Control Item"]])

    print(f"Genelleştirme Gizli Cevap Anahtarı CSV Oluşturuldu: {key_csv_path}")

if __name__ == "__main__":
    generate_generalization_human_forms()
