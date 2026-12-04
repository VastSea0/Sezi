import json
import os
import random
import csv

def load_v2_datasets(eval_path="data/v2/dataset_v2_evaluation.jsonl", control_path="data/v2/dataset_v2_ambiguity_control.jsonl"):
    """Load V2 evaluation dataset items and control items."""
    eval_items = []
    if os.path.exists(eval_path):
        with open(eval_path, "r", encoding="utf-8") as f:
            eval_items = [json.loads(line) for line in f]

    control_items = []
    if os.path.exists(control_path):
        with open(control_path, "r", encoding="utf-8") as f:
            control_items = [json.loads(line) for line in f]

    return eval_items, control_items


def group_base_scenarios(eval_items):
    """Group 108 evaluation items into 36 base scenarios by scenario ID (removing _OC/_CP/_AB)."""
    scenarios = {}
    for item in eval_items:
        item_id = item.get("item_id", "")
        # Remove _OC, _CP, _AB suffix to find base scenario key (e.g., EV001_DIRECT)
        if "_" in item_id:
            parts = item_id.rsplit("_", 1)
            base_id = parts[0] if parts[1] in ["OC", "CP", "AB"] else item_id
        else:
            base_id = item_id

        if base_id not in scenarios:
            scenarios[base_id] = {}
        
        task_type = item.get("task_type")
        scenarios[base_id][task_type] = item

    return scenarios


def generate_forms():
    """Generate Form A, Form B, Form C using Latin-Square rotation over 36 base scenarios."""
    eval_items, control_items = load_v2_datasets()
    scenarios_map = group_base_scenarios(eval_items)

    base_ids = sorted(list(scenarios_map.keys()))
    print(f"Toplam 36 Temel Senaryo Tespiti Başarılı: {len(base_ids)} adet")

    # Define task rotation order
    task_order = ["OPEN_CLOZE", "CONSTRAINED_PAST", "FORCED_CHOICE_AB"]

    forms = {"Form A": [], "Form B": [], "Form C": []}
    answer_keys = []

    form_names = ["Form A", "Form B", "Form C"]

    # 1. Rotate task types for 36 scenarios across Form A, B, C
    for idx, base_id in enumerate(base_ids):
        tasks = scenarios_map[base_id]
        
        for f_idx, f_name in enumerate(form_names):
            assigned_task_type = task_order[(idx + f_idx) % 3]
            selected_item = tasks.get(assigned_task_type)

            if selected_item:
                forms[f_name].append({
                    "item": selected_item,
                    "is_control": False
                })

    # 2. Add 5 Control Items to every form
    for f_name in form_names:
        for c_idx, ctrl in enumerate(control_items, 1):
            forms[f_name].append({
                "item": ctrl,
                "is_control": True
            })

    # 3. Shuffle each form using a fixed reproducible random seed
    output_dir = "human_validation"
    os.makedirs(output_dir, exist_ok=True)

    form_seed_offsets = {"Form A": 101, "Form B": 202, "Form C": 303}

    formatted_forms = {}

    for f_name in form_names:
        seed = form_seed_offsets[f_name]
        random.seed(seed)
        shuffled_list = list(forms[f_name])
        random.shuffle(shuffled_list)

        # Build Form Markdown / Text Content for Google Forms Copy-Paste
        md_lines = []
        md_lines.append(f"# Türkçe Doğal Dil Kullanım Anketi — {f_name}\n")
        md_lines.append("> **Talimat:** Değerli katılımcı, aşağıda günlük hayatta karşılaşabileceğimiz farklı kısa durumlar yer almaktadır. Lütfen her durumu dikkatlice okuyup Türkçe anadil sezginize göre **size en doğal gelen ve ilk aklınıza gelen** cümleyi yazınız/işaretleyiniz. Doğru veya yanlış cevap yoktur, tamamen doğal sezginiz önemlidir. Katılımınız için teşekkür ederiz.\n")
        md_lines.append("---\n")

        for q_idx, entry in enumerate(shuffled_list, 1):
            item = entry["item"]
            is_ctrl = entry["is_control"]

            if is_ctrl:
                item_id = item.get("control_id", f"CTRL_{q_idx}")
                category = item.get("category", "genel")
                condition = "AMBIGUOUS"
                task_type = "OPEN_CLOZE"
                context = item.get("context", "")
                prompt_text = item.get("target_sentence", "")
                expected_target = f"Permitted: {', '.join(item.get('permitted_suffixes', []))}"
            else:
                item_id = item.get("item_id", "")
                category = item.get("category", "genel")
                condition = item.get("condition", "DIRECT")
                task_type = item.get("task_type", "OPEN_CLOZE")
                context = item.get("context", "")
                prompt_text = item.get("prompt", "")
                expected_target = item.get("expected_suffix") or item.get("correct_option") or item.get("expected_full_sentence")

            # Answer Key Recording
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

            # Formatting Question Text for Participants (Zero Technical Terms)
            md_lines.append(f"### Soru {q_idx}")
            md_lines.append(f"**Durum:** {context}\n")

            if task_type == "OPEN_CLOZE" or is_ctrl:
                sentence_part = prompt_text.split(":\n")[-1] if ":\n" in prompt_text else prompt_text
                md_lines.append(f"**Cümle:** {sentence_part}")
                md_lines.append("**Soru:** Yukarıdaki durumu düşündüğünüzde, boş bırakılan yeri anadil sezginizle en doğal şekilde tamamlayınız.")
                md_lines.append("*Yanıtınız (kısa metin):* _______________\n")
            elif task_type == "CONSTRAINED_PAST":
                sentence_part = prompt_text.split(":\n")[-1] if ":\n" in prompt_text else prompt_text
                md_lines.append(f"**Cümle:** {sentence_part}")
                md_lines.append("**Soru:** Yukarıdaki durumu göz önüne alarak parantez içindeki fiili cümlenin akışına en uygun şekilde çekimleyip yazınız.")
                md_lines.append("*Yanıtınız (kısa metin):* _______________\n")
            elif task_type == "FORCED_CHOICE_AB":
                # Parse Option A and B from context/prompt
                prompt_lines = prompt_text.split("\n")
                opt_a = ""
                opt_b = ""
                for l in prompt_lines:
                    if l.startswith("(A)"):
                        opt_a = l
                    elif l.startswith("(B)"):
                        opt_b = l
                
                md_lines.append("**Seçenekler:**")
                md_lines.append(f"  [ ] {opt_a if opt_a else '(A) Seçenek A'}")
                md_lines.append(f"  [ ] {opt_b if opt_b else '(B) Seçenek B'}")
                md_lines.append("**Soru:** Bu durum için kulağınıza en doğal gelen seçeneği işaretleyiniz.\n")

            md_lines.append("---\n")

        formatted_forms[f_name] = "\n".join(md_lines)

        form_filename = os.path.join(output_dir, f"{f_name.lower().replace(' ', '_')}.md")
        with open(form_filename, "w", encoding="utf-8") as ff:
            ff.write(formatted_forms[f_name])

        print(f"Anket Formu Oluşturuldu: {form_filename} (41 Madde: 36 Değerlendirme + 5 Kontrol)")

    # 4. Save Secret Answer Keys (CSV & MD)
    key_csv_path = os.path.join(output_dir, "answer_key.csv")
    with open(key_csv_path, "w", encoding="utf-8-sig", newline="") as kcf:
        writer = csv.writer(kcf)
        writer.writerow(["Form", "Form Item No", "Item ID", "Category", "Condition", "Task Type", "Expected Target", "Is Control Item"])
        for k in answer_keys:
            writer.writerow([k["Form"], k["Form Item No"], k["Item ID"], k["Category"], k["Condition"], k["Task Type"], k["Expected Target"], k["Is Control Item"]])

    print(f"Gizli Cevap Anahtarı CSV Oluşturuldu: {key_csv_path}")

    key_md_path = os.path.join(output_dir, "answer_key.md")
    with open(key_md_path, "w", encoding="utf-8") as kmf:
        kmf.write("# İnsan Validasyonu Gizli Cevap Anahtarı (Answer Key)\n\n")
        kmf.write("| Form | Soru No | Item ID | Kategori | Koşul | Görev Türü | Beklenen Cevap (Gold) | Kontrol Maddesi |\n")
        kmf.write("| :--- | :---: | :--- | :--- | :--- | :--- | :--- | :---: |\n")
        for k in answer_keys:
            kmf.write(f"| {k['Form']} | {k['Form Item No']} | {k['Item ID']} | {k['Category']} | {k['Condition']} | {k['Task Type']} | {k['Expected Target']} | {k['Is Control Item']} |\n")

    print(f"Gizli Cevap Anahtarı Markdown Oluşturuldu: {key_md_path}")


if __name__ == "__main__":
    generate_forms()
