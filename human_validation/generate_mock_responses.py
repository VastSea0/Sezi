import csv
import os
import random

def generate_mock_participant_responses():
    """Generate realistic mock survey responses to validate the analysis script."""
    answer_key_path = "human_validation/answer_key.csv"
    if not os.path.exists(answer_key_path):
        print("Hata: answer_key.csv bulunamadı.")
        return

    answer_keys = []
    with open(answer_key_path, "r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        answer_keys = [row for row in reader]

    output_dir = "human_validation"
    mock_csv_path = os.path.join(output_dir, "survey_responses_mock.csv")

    participants = [
        {"id": "P001", "form": "Form A", "careless": False},
        {"id": "P002", "form": "Form A", "careless": False},
        {"id": "P003", "form": "Form A", "careless": False},
        {"id": "P004", "form": "Form A", "careless": False},
        {"id": "P005", "form": "Form A", "careless": True},  # Attention check failure participant

        {"id": "P006", "form": "Form B", "careless": False},
        {"id": "P007", "form": "Form B", "careless": False},
        {"id": "P008", "form": "Form B", "careless": False},
        {"id": "P009", "form": "Form B", "careless": False},
        {"id": "P101", "form": "Form B", "careless": False},

        {"id": "P011", "form": "Form C", "careless": False},
        {"id": "P012", "form": "Form C", "careless": False},
        {"id": "P013", "form": "Form C", "careless": False},
        {"id": "P014", "form": "Form C", "careless": False},
        {"id": "P015", "form": "Form C", "careless": False},
    ]

    random.seed(42)

    with open(mock_csv_path, "w", encoding="utf-8-sig", newline="") as mf:
        writer = csv.writer(mf)
        
        # CSV Headers
        headers = ["Zaman damgası", "Katılımcı ID", "Form Türü"]
        # Add question columns Q1..Q41
        for i in range(1, 42):
            headers.append(f"Soru_{i}")
            
        writer.writerow(headers)

        for p in participants:
            p_id = p["id"]
            p_form = p["form"]
            is_careless = p["careless"]
            
            form_items = [k for k in answer_keys if k["Form"] == p_form]
            # sort by Form Item No
            form_items = sorted(form_items, key=lambda x: int(x["Form Item No"]))

            row = ["2026-08-10 23:50:00", p_id, p_form]

            for item in form_items:
                expected = item["Expected Target"]
                is_ctrl = item["Is Control Item"] == "EVET"
                task_type = item["Task Type"]
                condition = item["Condition"]

                if is_careless and is_ctrl:
                    # Careless participant fails attention check
                    ans = "-di" if "-miş" in expected else "-miş"
                else:
                    # Realistic participant response with high agreement
                    if random.random() < 0.88:
                        if task_type == "FORCED_CHOICE_AB":
                            ans = "(A)" if "Option A" in expected or "A" in expected else "(B)"
                        elif condition == "DIRECT":
                            ans = "-di"
                        else:
                            ans = "-miş"
                    else:
                        # Minor natural variance
                        if task_type == "FORCED_CHOICE_AB":
                            ans = "(B)" if "Option A" in expected else "(A)"
                        elif condition == "DIRECT":
                            ans = "-miş"
                        else:
                            ans = "-di"

                row.append(ans)

            writer.writerow(row)

    print(f"Simüle Katılımcı Cevapları CSV Oluşturuldu: {mock_csv_path} (15 Katılımcı)")


if __name__ == "__main__":
    generate_mock_participant_responses()
