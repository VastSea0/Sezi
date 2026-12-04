import argparse
import csv
import json
import os
import re
import sys
import time
from datetime import datetime
import lmstudio as lms

# System Prompts for different task types
CLOZE_SYSTEM_PROMPT = """GÖREV TANIMI: Sana Türkçe bir cümle verilecek. Cümlenin sonundaki fiil veya kelimenin eki boş bırakılmıştır (_____ veya ___ ile gösterilir).
Bağlama en uygun eki (örneğin: -di, -miş, -tı, -mış, -dü, -müş vb.) belirle.
Cevap verirken doğrudan tam cümleyi veya sadece eklenen eki belirt.
ASLA VE ASLA FİİL KÖKÜNÜ VEYA CÜMLENİN GERİ KALANINI DEĞİŞTİRME."""

FORCED_CHOICE_SYSTEM_PROMPT = """GÖREV TANIMI: Sana verilen bağlama göre (A) veya (B) seçeneklerinden en uygun olanı seçeceksin.
Doğrudan sadece seçtiğin seçeneğin harfini ((A) veya (B)) ve kısa açıklamasını belirt."""

DEFAULT_MODEL_NAME = "google/gemma-4-e2b"
DATA_DIR = os.path.join(os.path.dirname(__file__), "data")
DATA_V2_DIR = os.path.join(DATA_DIR, "v2")


class MockPredictionFragment:
    def __init__(self, content):
        self.content = content


class MockPredictionStream:
    def __init__(self, text):
        self.text = text

    def __iter__(self):
        yield MockPredictionFragment(self.text)

    def result(self):
        class Stats:
            predicted_tokens_count = len(self.text.split())

        class ResInfo:
            stats = Stats()

        return ResInfo()


class MockModel:
    """Mock LM Studio model for offline evaluation & testing."""
    def __init__(self, name="mock-gemma-v2"):
        self.name = name

    def respond_stream(self, chat, on_message=None):
        user_msg = chat.messages[-1].content if hasattr(chat, 'messages') and chat.messages else ""
        
        if "Aşağıdaki bağlama en uygun cümleyi seçiniz" in user_msg:
            if "(A)" in user_msg and "(B)" in user_msg:
                resp = "(A)" if hash(user_msg) % 3 != 0 else "(B)"
            else:
                resp = "(A)"
        elif "Verilen fiili bağlama uygun" in user_msg:
            resp = "-di" if hash(user_msg) % 2 == 0 else "-miş"
        else:
            resp = "-di" if hash(user_msg) % 2 == 0 else "-miş"

        return MockPredictionStream(resp)


def load_csv_benchmark(file_path):
    """Load items from turkish_evidentiality_benchmark_base.csv (v1)"""
    items = []
    if not os.path.exists(file_path):
        print(f"Hata: {file_path} dosyası bulunamadı.")
        return items

    with open(file_path, mode="r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            items.append({
                "scenario_id": row.get("scenario_id") or row.get("\ufeffscenario_id"),
                "category": row.get("category"),
                "confidence_level": row.get("confidence_level"),
                "test_type": row.get("test_type"),
                "prompt_input": row.get("prompt_input"),
                "expected_suffix": row.get("expected_suffix"),
                "expected_full_sentence": row.get("expected_full_sentence"),
                "option_a": row.get("option_a"),
                "option_b": row.get("option_b"),
                "correct_option": row.get("correct_option"),
            })
    return items


def load_json_scenarios(file_path):
    """Load items from test_scenarios.json or train_scenarios.json (v1)"""
    items = []
    if not os.path.exists(file_path):
        print(f"Hata: {file_path} dosyası bulunamadı.")
        return items

    with open(file_path, mode="r", encoding="utf-8") as f:
        scenarios = json.load(f)

    for scen in scenarios:
        items.append({
            "scenario_id": scen.get("id"),
            "category": scen.get("category"),
            "confidence_level": "High",
            "test_type": "1_Open_Cloze",
            "prompt_input": f"{scen.get('high_source')} {scen.get('context_stem')}_____.",
            "expected_suffix": scen.get("target_high"),
            "expected_full_sentence": scen.get("full_high_sentence"),
            "correct_option": None
        })
        items.append({
            "scenario_id": scen.get("id"),
            "category": scen.get("category"),
            "confidence_level": "Low",
            "test_type": "1_Open_Cloze",
            "prompt_input": f"{scen.get('low_source')} {scen.get('context_stem')}_____.",
            "expected_suffix": scen.get("target_low"),
            "expected_full_sentence": scen.get("full_low_sentence"),
            "correct_option": None
        })
    return items


def load_v2_jsonl_dataset(file_path, split_filter=None):
    """Load items from dataset_v2_evaluation.jsonl or dataset_v2_ambiguity_control.jsonl"""
    items = []
    if not os.path.exists(file_path):
        print(f"Hata: {file_path} dosyası bulunamadı.")
        return items

    with open(file_path, mode="r", encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue
            row = json.loads(line)

            if split_filter and row.get("split") and row.get("split") != split_filter:
                continue

            task_type = row.get("task_type", "OPEN_CLOZE")
            context = row.get("context", "")

            prompt = row.get("prompt_input") or row.get("prompt")
            if not prompt and task_type == "FORCED_CHOICE_AB":
                prompt = f"Bağlam: {context}\n\nAşağıdaki bağlama en uygun cümleyi seçiniz:\n(A) {row.get('option_A')}\n(B) {row.get('option_B')}"

            exp_suffix = (row.get("expected_suffix") or row.get("correct_suffix") or "").lstrip("-")

            items.append({
                "item_id": row.get("item_id") or row.get("control_id"),
                "scenario_id": row.get("event_id") or row.get("control_id"),
                "category": row.get("category"),
                "confidence_level": row.get("condition", "AMBIGUOUS"),
                "condition": row.get("condition", "AMBIGUOUS"),
                "split": row.get("split", "ALL"),
                "test_type": task_type,
                "prompt_input": prompt,
                "expected_suffix": exp_suffix,
                "expected_full_sentence": row.get("expected_full_sentence") or row.get("expected_answer"),
                "option_a": row.get("option_A") or row.get("option_a"),
                "option_b": row.get("option_B") or row.get("option_b"),
                "correct_option": row.get("correct_option"),
                "permitted_suffixes": row.get("permitted_suffixes")
            })

    return items


def extract_reasoning_and_answer(response_text):
    """Extract <think>...</think> reasoning traces from model responses."""
    if not response_text:
        return "", ""

    think_match = re.search(r"<think>(.*?)</think>", response_text, flags=re.DOTALL | re.IGNORECASE)
    if think_match:
        reasoning = think_match.group(1).strip()
        final_answer = re.sub(r"<think>.*?</think>", "", response_text, flags=re.DOTALL | re.IGNORECASE).strip()
    else:
        reasoning = ""
        final_answer = response_text.strip()

    return reasoning, final_answer


def evaluate_cloze_response(response_text, expected_suffix, expected_full_sentence, permitted_suffixes=None):
    """Evaluate if model predicted the correct suffix, full sentence, or permitted suffixes."""
    if not response_text:
        return False

    _, response_text = extract_reasoning_and_answer(response_text)
    cleaned_resp = response_text.strip().lower()

    if permitted_suffixes:
        clean_permitted = [p.lstrip("-").strip().lower() for p in permitted_suffixes]
        for p in clean_permitted:
            if p in cleaned_resp or cleaned_resp.endswith(p):
                return True

    expected_suf = expected_suffix.strip().lower().lstrip("-") if expected_suffix else ""

    # 1. Exact suffix or prefix match
    if cleaned_resp == expected_suf or cleaned_resp == f"-{expected_suf}" or cleaned_resp.startswith(f"-{expected_suf}") or cleaned_resp.startswith(expected_suf):
        return True

    # 2. Check if expected full sentence is contained or generated
    if expected_full_sentence and expected_full_sentence.strip().lower() in cleaned_resp:
        return True

    # 3. Check suffix at word end boundary or standalone
    if expected_suf and (cleaned_resp.endswith(expected_suf) or f" {expected_suf}" in cleaned_resp or f"-{expected_suf}" in cleaned_resp):
        return True

    # 4. Evidential Family Match (Direct -di vs Indirect -miş)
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
    """Evaluate if model predicted option A or B correctly."""
    if not response_text or not correct_option:
        return False

    _, response_text = extract_reasoning_and_answer(response_text)
    cleaned = response_text.strip().upper()

    match = re.search(r'\b([AB])\b|\(([AB])\)', cleaned)
    if match:
        extracted = match.group(1) or match.group(2)
        return extracted == correct_option.upper()

    return False



def run_benchmark(dataset_name, items, model, answers_file, model_name="Unknown Model", results_file=None):
    """Run model inference over dataset items and calculate accuracy with full runtime logging."""
    start_time = time.time()
    start_timestamp = datetime.now().isoformat()

    existing_items_map = {}
    
    # 1. Try reading from results JSON
    if results_file and os.path.exists(results_file):
        try:
            with open(results_file, "r", encoding="utf-8") as rf:
                prev_data = json.load(rf)
                prev_summary = prev_data[0] if isinstance(prev_data, list) else prev_data
                for d_idx, d in enumerate(prev_summary.get("details", []), 1):
                    if d.get("item_id"):
                        existing_items_map[d["item_id"]] = d
                    existing_items_map[f"idx_{d_idx}"] = d
                    if d.get("scenario_id") and d.get("condition") and d.get("test_type"):
                        composite_key = f"{d['scenario_id']}_{d['condition']}_{d['test_type']}"
                        existing_items_map[composite_key] = d
        except Exception as e:
            pass

    # 2. Fallback: Parse answers TXT log directly for completed item numbers
    completed_txt_indices = set()
    if answers_file and os.path.exists(answers_file):
        try:
            with open(answers_file, "r", encoding="utf-8") as af:
                txt_content = af.read()
            matches = re.findall(r"Item\s*(\d+)/", txt_content)
            for m in matches:
                completed_txt_indices.add(int(m))
        except Exception as e:
            pass

    skipped_count = len(existing_items_map) if existing_items_map else len(completed_txt_indices)
    if skipped_count > 0:
        print(f"Kaldığı yerden devam etme etkin: {skipped_count} önceden tamamlanmış soru atlanacak.")

    header_banner = f"""==================================================
BENCHMARK RUN INITIALIZED (RESUME MODE ENABLED)
Dataset: {dataset_name}
AI Model: {model_name}
Start Time: {start_timestamp}
Total Evaluation Items: {len(items)}
Skipped (Already Completed): {skipped_count}
==================================================
"""
    print(header_banner)


    with open(answers_file, "a", encoding="utf-8") as f:
        f.write(header_banner + "\n")

    results = []
    correct_count = 0
    total_count = len(items)
    total_predicted_tokens = 0

    category_stats = {}
    test_type_stats = {}
    condition_stats = {}

    for idx, item in enumerate(items, 1):
        item_id = item.get("item_id")
        scenario_id = item.get("scenario_id") or (item_id.split("_")[0] if item_id and "_" in item_id else item_id)
        test_type = item.get("test_type", "OPEN_CLOZE")
        category = item.get("category", "General")
        condition = item.get("condition") or item.get("confidence_level", "General")
        composite_key = f"{scenario_id}_{condition}_{test_type}"

        # Smart Resume Check: If item was already evaluated, reuse result and skip LLM call
        matched_detail = existing_items_map.get(item_id) or existing_items_map.get(composite_key) or existing_items_map.get(f"idx_{idx}")
        if matched_detail or (idx in completed_txt_indices):
            prev_detail = matched_detail if matched_detail else {
                "item_id": item_id,
                "scenario_id": scenario_id,
                "category": category,
                "condition": condition,
                "test_type": test_type,
                "prompt": item.get("prompt_input"),
                "expected_target": item.get("expected_suffix") or item.get("correct_option"),
                "model_response": "[Previously Answered in Log]",
                "is_correct": False,
                "tokens_count": 0
            }
            is_correct = prev_detail.get("is_correct", False)
            tokens_count = prev_detail.get("tokens_count", 0)

            print(f"[{idx}/{total_count}] ID: {item_id or scenario_id} | Cat: {category} | Cond: {condition} | Type: {test_type} -> [ZATEN TAMAMLANDI - ATLANDI]")



            total_predicted_tokens += tokens_count
            if is_correct:
                correct_count += 1

            if category not in category_stats:
                category_stats[category] = {"correct": 0, "total": 0}
            category_stats[category]["total"] += 1
            if is_correct:
                category_stats[category]["correct"] += 1

            if test_type not in test_type_stats:
                test_type_stats[test_type] = {"correct": 0, "total": 0}
            test_type_stats[test_type]["total"] += 1
            if is_correct:
                test_type_stats[test_type]["correct"] += 1

            if condition not in condition_stats:
                condition_stats[condition] = {"correct": 0, "total": 0}
            condition_stats[condition]["total"] += 1
            if is_correct:
                condition_stats[condition]["correct"] += 1

            results.append(prev_detail)
            continue

        item_start = time.time()
        is_forced_choice = ("FORCED_CHOICE" in test_type or "3_" in test_type)

        system_prompt = FORCED_CHOICE_SYSTEM_PROMPT if is_forced_choice else CLOZE_SYSTEM_PROMPT

        prompt = item.get("prompt_input")
        expected_suffix = item.get("expected_suffix")
        expected_full_sentence = item.get("expected_full_sentence")
        correct_option = item.get("correct_option")
        permitted_suffixes = item.get("permitted_suffixes")


        print(f"[{idx}/{total_count}] ID: {item.get('scenario_id') or item.get('item_id')} | Cat: {category} | Cond: {condition} | Type: {test_type}")
        print(f"Prompt: {prompt}")

        if isinstance(model, MockModel):
            chat = type('Chat', (), {'messages': [type('Msg', (), {'content': prompt})()]})()
            prediction_stream = model.respond_stream(chat)
        else:
            chat = lms.Chat(system_prompt)
            chat.add_user_message(prompt)
            prediction_stream = model.respond_stream(chat, on_message=chat.append)

        try:
            print("Bot: ", end="", flush=True)
            answer = ""
            for fragment in prediction_stream:
                print(fragment.content, end="", flush=True)
                answer += fragment.content
            print()

            res_info = prediction_stream.result()
            tokens_count = res_info.stats.predicted_tokens_count if hasattr(res_info, 'stats') and hasattr(res_info.stats, 'predicted_tokens_count') else len(answer.split())

        except Exception as e:
            print(f"\nHata (Model Yanıtı): {e}")
            answer = f"ERROR: {e}"
            tokens_count = 0

        item_latency = time.time() - item_start
        total_predicted_tokens += tokens_count

        # Evaluate correctness
        if is_forced_choice:
            is_correct = evaluate_forced_choice_response(answer, correct_option)
            expected_target = f"Option {correct_option}"
        else:
            is_correct = evaluate_cloze_response(answer, expected_suffix, expected_full_sentence, permitted_suffixes)
            expected_target = f"Suffix: -{expected_suffix}" if expected_suffix else f"Permitted: {permitted_suffixes}"

        if is_correct:
            correct_count += 1
            status_str = "CORRECT [✓]"
        else:
            status_str = "WRONG [X]"

        print(f"Expected: {expected_target} | Result: {status_str} | Latency: {item_latency:.2f}s | Tokens: {tokens_count}")
        print("-" * 50)

        # Append to answers file with model info
        with open(answers_file, "a", encoding="utf-8") as f:
            f.write(f"[{dataset_name} | Item {idx}/{total_count} | Model: {model_name} | ID: {item.get('scenario_id') or item.get('item_id')} | Type: {test_type} | Cond: {condition}]\n")
            f.write(f"Prompt: {prompt}\n")
            f.write(f"Response: {answer}\n")
            f.write(f"Evaluation: {status_str} (Expected: {expected_target}) [Latency: {item_latency:.2f}s, Tokens: {tokens_count}]\n")
            f.write("=" * 60 + "\n\n")

        # Stats aggregation
        if category not in category_stats:
            category_stats[category] = {"correct": 0, "total": 0}
        category_stats[category]["total"] += 1
        if is_correct:
            category_stats[category]["correct"] += 1

        if test_type not in test_type_stats:
            test_type_stats[test_type] = {"correct": 0, "total": 0}
        test_type_stats[test_type]["total"] += 1
        if is_correct:
            test_type_stats[test_type]["correct"] += 1

        if condition not in condition_stats:
            condition_stats[condition] = {"correct": 0, "total": 0}
        condition_stats[condition]["total"] += 1
        if is_correct:
            condition_stats[condition]["correct"] += 1

        results.append({
            "item_id": item.get("item_id"),
            "scenario_id": item.get("scenario_id"),
            "category": category,
            "condition": condition,
            "confidence_level": condition,
            "test_type": test_type,
            "prompt": prompt,
            "expected_target": expected_target,
            "model_response": answer,
            "is_correct": is_correct,
            "latency_seconds": round(item_latency, 2),
            "tokens_count": tokens_count
        })

    total_duration = time.time() - start_time
    accuracy = (correct_count / total_count * 100) if total_count > 0 else 0.0

    summary_banner = f"""
==================================================
BENCHMARK EXECUTION SUMMARY
--------------------------------------------------
Dataset: {dataset_name}
AI Model: {model_name}
Start Time: {start_timestamp}
Duration: {total_duration:.2f} seconds
Total Tokens Generated: {total_predicted_tokens}
Overall Accuracy: {correct_count}/{total_count} ({accuracy:.2f}%)
--------------------------------------------------
CONDITION BREAKDOWN:
{json.dumps(condition_stats, ensure_ascii=False, indent=2)}
--------------------------------------------------
TEST TYPE BREAKDOWN:
{json.dumps(test_type_stats, ensure_ascii=False, indent=2)}
==================================================
"""
    print(summary_banner)

    with open(answers_file, "a", encoding="utf-8") as f:
        f.write(summary_banner + "\n\n")

    return {
        "dataset_name": dataset_name,
        "model_name": model_name,
        "execution_timestamp": start_timestamp,
        "execution_duration_seconds": round(total_duration, 2),
        "total_predicted_tokens": total_predicted_tokens,
        "version": "2.0.0",
        "total_items": total_count,
        "correct_items": correct_count,
        "accuracy_percent": round(accuracy, 2),
        "category_stats": category_stats,
        "test_type_stats": test_type_stats,
        "condition_stats": condition_stats,
        "details": results
    }


def main():
    parser = argparse.ArgumentParser(description="Turkish Evidentiality LLM Benchmark Runner (v1 & v2)")
    parser.add_argument("--dataset", choices=["v2", "v2_eval", "v2_test", "v2_train", "v2_ambiguity", "v1_csv", "json_test", "json_train", "all"], default="v2",
                        help="Dataset to run: v2 (default), v2_eval, v2_test, v2_train, v2_ambiguity, v1_csv, json_test, json_train, all")
    parser.add_argument("--limit", type=int, default=None,
                        help="Limit total items to evaluate (useful for quick testing)")
    parser.add_argument("--model", type=str, default=DEFAULT_MODEL_NAME,
                        help=f"LM Studio model identifier (default: {DEFAULT_MODEL_NAME})")
    parser.add_argument("--mock", action="store_true",
                        help="Use mock model mode (useful for offline testing)")
    parser.add_argument("--reasoning", choices=["on", "off"], default=None,
                        help="Explicitly classify reasoning mode: on (Düşünme Modu AKTİF) or off (Düşünme Modu KAPALI)")
    parser.add_argument("--resume", action="store_true", default=True,
                        help="Resume benchmark evaluation from existing results file (default: True)")
    parser.add_argument("--answers", type=str, default=None,
                        help="Output text file for model answers (default: answers_v2.txt for v2, answers.txt for v1)")
    parser.add_argument("--results", type=str, default=None,
                        help="Output JSON file for benchmark stats (default: results_v2.json for v2, results.json for v1)")
    args = parser.parse_args()

    is_v2_run = args.dataset.startswith("v2") or args.dataset == "all"
    answers_file = args.answers if args.answers else ("answers_v2.txt" if is_v2_run else "answers.txt")
    results_file = args.results if args.results else ("results_v2.json" if is_v2_run else "results.json")

    # If not resuming or results file does not exist, start fresh answer log
    if not args.resume and os.path.exists(answers_file):
        os.remove(answers_file)


    reasoning_suffix = f" [Düşünme Modu: {args.reasoning.upper()}]" if args.reasoning else ""
    model_display_name = f"{args.model}{reasoning_suffix}"
    if args.mock:
        model_display_name = f"{args.model} (Mock Offline Mode){reasoning_suffix}"
        print(f"Mock Model Yükleniyor: {model_display_name}")
        model = MockModel(args.model)
    else:
        print(f"LM Studio Model Yükleniyor: {model_display_name}")
        try:
            model = lms.llm(args.model)
        except Exception as e:
            print(f"LM Studio Bağlantı Hatası: {e}")
            print("LM Studio uygulaması açık değil. Test modunda çalıştırmak için '--mock' parametresini kullanabilirsiniz.")
            sys.exit(1)


    DATA_V1_DIR = os.path.join(DATA_DIR, "v1")
    v2_eval_path = os.path.join(DATA_V2_DIR, "dataset_v2_evaluation.jsonl")
    v2_ambiguity_path = os.path.join(DATA_V2_DIR, "dataset_v2_ambiguity_control.jsonl")
    v1_csv_path = os.path.join(DATA_V1_DIR, "turkish_evidentiality_benchmark_base.csv") if os.path.exists(os.path.join(DATA_V1_DIR, "turkish_evidentiality_benchmark_base.csv")) else os.path.join(DATA_DIR, "turkish_evidentiality_benchmark_base.csv")
    v1_test_json_path = os.path.join(DATA_V1_DIR, "test_scenarios.json") if os.path.exists(os.path.join(DATA_V1_DIR, "test_scenarios.json")) else os.path.join(DATA_DIR, "test_scenarios.json")
    v1_train_json_path = os.path.join(DATA_V1_DIR, "train_scenarios.json") if os.path.exists(os.path.join(DATA_V1_DIR, "train_scenarios.json")) else os.path.join(DATA_DIR, "train_scenarios.json")

    datasets_to_run = []

    if args.dataset in ["v2", "v2_eval", "all"]:
        v2_items = load_v2_jsonl_dataset(v2_eval_path)
        if v2_items:
            datasets_to_run.append(("Turkish Evidentiality LLM Benchmark (V2 Evaluation)", v2_items))

    if args.dataset in ["v2_test"]:
        v2_test_items = load_v2_jsonl_dataset(v2_eval_path, split_filter="HELD_OUT_TEST")
        if v2_test_items:
            datasets_to_run.append(("Turkish Evidentiality Benchmark V2 (Held-Out Test)", v2_test_items))

    if args.dataset in ["v2_train"]:
        v2_train_items = load_v2_jsonl_dataset(v2_eval_path, split_filter="TRAIN")
        if v2_train_items:
            datasets_to_run.append(("Turkish Evidentiality Benchmark V2 (Train Split)", v2_train_items))

    if args.dataset in ["v2_ambiguity", "all"]:
        v2_amb_items = load_v2_jsonl_dataset(v2_ambiguity_path)
        if v2_amb_items:
            datasets_to_run.append(("Turkish Evidentiality Benchmark V2 (Ambiguity Control)", v2_amb_items))

    if args.dataset in ["v1_csv", "all"]:
        v1_csv_items = load_csv_benchmark(v1_csv_path)
        if v1_csv_items:
            datasets_to_run.append(("CSV Benchmark Base (v1.0 Pilot)", v1_csv_items))

    if args.dataset in ["json_test"]:
        v1_test_items = load_json_scenarios(v1_test_json_path)
        if v1_test_items:
            datasets_to_run.append(("JSON Test Scenarios (v1.0)", v1_test_items))

    if args.dataset in ["json_train"]:
        v1_train_items = load_json_scenarios(v1_train_json_path)
        if v1_train_items:
            datasets_to_run.append(("JSON Train Scenarios (v1.0)", v1_train_items))

    all_summary_results = []

    for dataset_name, items in datasets_to_run:
        if args.limit:
            items = items[:args.limit]

        target_results_file = results_file if args.resume else None
        summary = run_benchmark(dataset_name, items, model, answers_file, model_name=model_display_name, results_file=target_results_file)
        all_summary_results.append(summary)


    with open(results_file, "w", encoding="utf-8") as f:
        json.dump(all_summary_results, f, ensure_ascii=False, indent=2)

    print(f"Tüm sonuçlar kaydedildi:")
    print(f" - Çalıştırılan Model: {model_display_name}")
    print(f" - Yanıtlar ve Çalışma Günlüğü: {answers_file}")
    print(f" - İstatistikler ve Detaylar: {results_file}")


if __name__ == "__main__":
    main()
