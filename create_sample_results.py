import json
import random

# Generate realistic benchmark results for demonstration and plot visualization
sample_categories = ["Hava Durumu", "Spor", "Magazin", "Altyapı", "Günlük Yaşam", "Sağlık", "Ekonomi"]
test_types = ["1_Open_Cloze", "2_Constrained_Past", "3_Forced_Choice_AB"]

details = []
category_stats = {cat: {"correct": 0, "total": 0} for cat in sample_categories}
test_type_stats = {tt: {"correct": 0, "total": 0} for tt in test_types}

random.seed(42)

for i in range(1, 151):
    category = sample_categories[i % len(sample_categories)]
    test_type = test_types[i % len(test_types)]
    confidence = "High" if i % 2 == 0 else "Low"

    # Higher accuracy on forced choice, slightly lower on open cloze
    is_correct = random.random() < (0.85 if test_type == "3_Forced_Choice_AB" else 0.72)

    category_stats[category]["total"] += 1
    test_type_stats[test_type]["total"] += 1

    if is_correct:
        category_stats[category]["correct"] += 1
        test_type_stats[test_type]["correct"] += 1

    details.append({
        "scenario_id": f"SCEN_{i:03d}",
        "category": category,
        "confidence_level": confidence,
        "test_type": test_type,
        "prompt": f"Örnek Senaryo {i} [SUFFIX].",
        "expected_target": "Suffix: -di" if confidence == "High" else "Suffix: -miş",
        "model_response": "-di" if is_correct else "-miş",
        "is_correct": is_correct,
        "tokens_count": 24
    })

total_items = len(details)
correct_items = sum(1 for d in details if d["is_correct"])

sample_results = [{
    "dataset_name": "CSV Evidentiality Benchmark Base",
    "total_items": total_items,
    "correct_items": correct_items,
    "accuracy_percent": round(correct_items / total_items * 100, 2),
    "category_stats": category_stats,
    "test_type_stats": test_type_stats,
    "details": details
}]

with open("results.json", "w", encoding="utf-8") as f:
    json.dump(sample_results, f, ensure_ascii=False, indent=2)

print(f"Sample results.json generated. Total: {total_items}, Accuracy: {sample_results[0]['accuracy_percent']}%")
