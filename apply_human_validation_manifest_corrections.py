import json
import os
import csv

def generate_q_to_ev_mapping():
    """Build exact Q number to EV Item ID mapping table for Form A, B, and C."""
    key_path = "human_validation/answer_key.csv"
    if not os.path.exists(key_path):
        print(f"Hata: {key_path} bulunamadı.")
        return {}

    with open(key_path, "r", encoding="utf-8-sig") as f:
        answer_keys = [row for row in csv.DictReader(f)]

    mapping_by_form = {}
    for row in answer_keys:
        f_name = row["Form"]
        q_no = int(row["Form Item No"])
        if f_name not in mapping_by_form:
            mapping_by_form[f_name] = {}
        mapping_by_form[f_name][q_no] = row

    # Save Mapping Markdown
    md_lines = []
    md_lines.append("# Master Survey Q Number to EV Item ID Mapping\n")
    md_lines.append("| Form | Form Q No | Item ID | Event ID | Category | Condition | Task Type | Expected Target | Is Control |\n")
    md_lines.append("| :--- | :---: | :--- | :--- | :--- | :--- | :--- | :--- | :---: |\n")

    for f_name in ["Form A", "Form B", "Form C"]:
        for q_no in range(1, 42):
            k = mapping_by_form.get(f_name, {}).get(q_no, {})
            item_id = k.get("Item ID", "")
            event_id = item_id.split("_")[0] if "_" in item_id else item_id
            md_lines.append(f"| {f_name} | {q_no} | {item_id} | {event_id} | {k.get('Category')} | {k.get('Condition')} | {k.get('Task Type')} | {k.get('Expected Target')} | {k.get('Is Control Item')} |")

    mapping_md_path = "human_validation/q_number_to_ev_mapping.md"
    with open(mapping_md_path, "w", encoding="utf-8") as f:
        f.write("\n".join(md_lines))

    print(f"Eşleme Tablosu Markdown Oluşturuldu: {mapping_md_path}")
    return mapping_by_form


def apply_manifest_edits():
    """Apply corrections from data/dataset_v2_corrections.md to data/v2 datasets."""
    eval_path = "data/v2/dataset_v2_evaluation.jsonl"
    ctrl_path = "data/v2/dataset_v2_ambiguity_control.jsonl"

    if not os.path.exists(eval_path):
        print(f"Hata: {eval_path} bulunamadı.")
        return

    with open(eval_path, "r", encoding="utf-8") as f:
        eval_items = [json.loads(line) for line in f]

    with open(ctrl_path, "r", encoding="utf-8") as f:
        ctrl_items = [json.loads(line) for line in f]

    mapping = generate_q_to_ev_mapping()
    form_a_map = mapping.get("Form A", {})

    manifest_edits = {
        "reclassify": {
            15: {"condition": "INFERENTIAL", "target": "-miş"},  # CTRL004
            31: {"condition": "INFERENTIAL", "target": "-miş"},  # EV006_DIRECT_OC
            39: {"condition": "INFERENTIAL", "target": "-miş"}   # EV042_INFERENTIAL_CP
        },
        "ambiguous_remove": [1, 5, 20, 38]
        # Q1: EV002_INFERENTIAL_CP
        # Q5: EV007_REPORTATIVE_AB
        # Q20: EV010_INFERENTIAL_CP
        # Q38: EV008_INFERENTIAL_CP
    }

    print("\n==========================================================================================")
    print("MANİFEST DÜZELTMELERİNİN UYGULANMASI")
    print("==========================================================================================")

    # 1. Collect target Item IDs to reclassify or remove
    reclassify_ids = {}
    for q_no, info in manifest_edits["reclassify"].items():
        k = form_a_map.get(q_no, {})
        item_id = k.get("Item ID")
        if item_id:
            reclassify_ids[item_id] = info
            print(f" - Yeniden Sınıflandırma: Form A Q{q_no} -> {item_id} | Yeni Koşul: {info['condition']} | Yeni Hedef: {info['target']}")

    remove_base_ids = set()
    for q_no in manifest_edits["ambiguous_remove"]:
        k = form_a_map.get(q_no, {})
        item_id = k.get("Item ID")
        if item_id:
            base_id = item_id.split("_")[0] if "_" in item_id else item_id
            remove_base_ids.add(base_id)
            print(f" - Belirsiz (Ambiguous) Çıkarma: Form A Q{q_no} -> {item_id} (Base Event: {base_id})")

    # 2. Update evaluation items and move ambiguous items to control dataset
    updated_eval_items = []
    moved_to_ctrl = []

    for item in eval_items:
        item_id = item["item_id"]
        base_id = item_id.split("_")[0] if "_" in item_id else item_id

        if base_id in remove_base_ids:
            # Move item to ambiguity control set
            ctrl_entry = {
                "control_id": item_id,
                "category": item.get("category"),
                "event_description": item.get("context"),
                "context": item.get("context"),
                "target_sentence": item.get("prompt"),
                "permitted_suffixes": ["-di", "-miş"],
                "gold_status": "AMBIGUOUS",
                "reasoning": "Removed from primary benchmark due to human validation ambiguity consensus."
            }
            moved_to_ctrl.append(ctrl_entry)
        else:
            if item_id in reclassify_ids:
                info = reclassify_ids[item_id]
                item["condition"] = info["condition"]
                item["expected_suffix"] = info["target"]
                item["human_reclassified"] = True

            updated_eval_items.append(item)

    print(f"\nGüncelleme Özeti:")
    print(f" - Yeni Birincil Değerlendirme Veri Seti Boyutu: {len(updated_eval_items)} İtem")
    print(f" - Kontrol Setine Taşınan Belirsiz İtem Sayısı: {len(moved_to_ctrl)} İtem")
    print(f" - Toplam Kontrol Veri Seti Boyutu: {len(ctrl_items) + len(moved_to_ctrl)} İtem")
    print("==========================================================================================\n")

    # Save updated datasets
    with open(eval_path, "w", encoding="utf-8") as f:
        for item in updated_eval_items:
            f.write(json.dumps(item, ensure_ascii=False) + "\n")

    with open(ctrl_path, "w", encoding="utf-8") as f:
        for item in ctrl_items + moved_to_ctrl:
            f.write(json.dumps(item, ensure_ascii=False) + "\n")

    print("Veri Setleri Düzeltilmiş Human-Validation Gold Standard ile Güncellendi!")


if __name__ == "__main__":
    apply_manifest_edits()
