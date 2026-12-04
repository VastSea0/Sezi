"""
Gemma 4 Evidentiality LoRA Fine-Tuning Script
------------------------------------------------
Fine-tunes google/gemma-4-e2b on Turkish Evidentiality Information Access (DIRECT vs REPORTATIVE vs INFERENTIAL)
using PEFT / LoRA without data leakage onto the 72-item Frozen Human-Validated Test Set.
"""

import os
import sys
import json
import argparse

def create_lora_config(r=16, alpha=32, dropout=0.05):
    """Generate PEFT LoRA configuration dict for Gemma models."""
    return {
        "r": r,
        "lora_alpha": alpha,
        "target_modules": [
            "q_proj",
            "k_proj",
            "v_proj",
            "o_proj",
            "gate_proj",
            "up_proj",
            "down_proj"
        ],
        "lora_dropout": dropout,
        "bias": "none",
        "task_type": "CAUSAL_LM"
    }

def print_training_header(args):
    print("==========================================================================================")
    print("GEMMA 4 EVIDENTIALITY LORA FINE-TUNING PIPELINE")
    print("==========================================================================================")
    print(f"Base Model: {args.base_model}")
    print(f"Training Dataset: {args.train_data}")
    print(f"Frozen Test Set (Held-Out): {args.test_data}")
    print(f"LoRA Rank (r): {args.lora_r}")
    print(f"LoRA Alpha: {args.lora_alpha}")
    print(f"Learning Rate: {args.lr}")
    print(f"Epochs: {args.epochs}")
    print(f"Output Model Directory: {args.output_dir}")
    print("==========================================================================================\n")

def run_fine_tuning(args):
    """Execute LoRA Fine-Tuning or prepare PyTorch / Transformers / PEFT training environment."""
    print_training_header(args)

    if not os.path.exists(args.train_data):
        print(f"Hata: Eğitim verisi {args.train_data} bulunamadı.")
        return

    # Check dependencies
    try:
        import torch
        import transformers
        import peft
        print(f"PyTorch Version: {torch.__version__}")
        print(f"Transformers Version: {transformers.__version__}")
        print(f"PEFT Version: {peft.__version__}")
        has_gpu = torch.cuda.is_available() or torch.backends.mps.is_available()
        device_name = "CUDA GPU" if torch.cuda.is_available() else ("Apple Silicon MPS" if torch.backends.mps.is_available() else "CPU")
        print(f"Hesaplama Cihazı (Device): {device_name}")
    except ImportError as e:
        print(f"\n[BİLGİ] PyTorch / Transformers / PEFT paketi kontrol ediliyor ({e}).")
        print("Gerekli paketleri kurmak için: pip install torch transformers peft datasets trl accelerate")

    # Load training dataset stats
    with open(args.train_data, "r", encoding="utf-8") as f:
        train_samples = [json.loads(line) for line in f]

    print(f"\nYüklenen LoRA Eğitim Örneği Sayısı: {len(train_samples)}")

    # Save LoRA config file
    os.makedirs(args.output_dir, exist_ok=True)
    config_path = os.path.join(args.output_dir, "lora_config.json")
    with open(config_path, "w", encoding="utf-8") as f:
        json.dump(create_lora_config(r=args.lora_r, alpha=args.lora_alpha, dropout=args.lora_dropout), f, indent=2)

    print(f"LoRA Yapılandırması Kaydedildi: {config_path}")

    # Generate PyTorch / Hugging Face SFTTrainer execution snippet
    trainer_script_path = os.path.join(args.output_dir, "run_sft_trainer.py")
    script_code = f"""import os
import torch
from datasets import load_dataset
from transformers import AutoTokenizer, AutoModelForCausalLM, TrainingArguments
from peft import LoraConfig, get_peft_model
from trl import SFTTrainer

model_id = "{args.base_model}"
train_path = "{args.train_data}"
output_dir = "{args.output_dir}"

print("1. Loading Tokenizer and Model...")
tokenizer = AutoTokenizer.from_pretrained(model_id, trust_remote_code=True)
tokenizer.pad_token = tokenizer.eos_token

model = AutoModelForCausalLM.from_pretrained(
    model_id,
    torch_dtype=torch.float16 if torch.cuda.is_available() else torch.float32,
    device_map="auto",
    trust_remote_code=True
)

peft_config = LoraConfig(
    r={args.lora_r},
    lora_alpha={args.lora_alpha},
    lora_dropout={args.lora_dropout},
    target_modules=["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"],
    bias="none",
    task_type="CAUSAL_LM"
)

model = get_peft_model(model, peft_config)
model.print_trainable_parameters()

dataset = load_dataset("json", data_files={{"train": train_path}})

training_args = TrainingArguments(
    output_dir=output_dir,
    per_device_train_batch_size=2,
    gradient_accumulation_steps=4,
    learning_rate={args.lr},
    num_train_epochs={args.epochs},
    logging_steps=10,
    save_strategy="epoch",
    fp16=torch.cuda.is_available(),
    report_to="none"
)

trainer = SFTTrainer(
    model=model,
    train_dataset=dataset["train"],
    dataset_text_field="prompt_input",
    max_seq_length=512,
    tokenizer=tokenizer,
    args=training_args,
)

print("2. Starting LoRA Fine-Tuning...")
trainer.train()

print("3. Saving LoRA Adapter Weights...")
trainer.model.save_pretrained(output_dir)
tokenizer.save_pretrained(output_dir)
print(f"LoRA Training Complete! Weights saved to {{output_dir}}")
"""
    with open(trainer_script_path, "w", encoding="utf-8") as f:
        f.write(script_code)

    print(f"Hugging Face / TRL Eğitici Scripti Hazırlandı: {trainer_script_path}\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Gemma LoRA Fine-Tuning Pipeline")
    parser.add_argument("--base_model", type=str, default="google/gemma-4-e2b", help="Base Gemma model ID")
    parser.add_argument("--train_data", type=str, default="data/v2/dataset_v2_train.jsonl", help="Training dataset path")
    parser.add_argument("--test_data", type=str, default="data/v2/dataset_v2_test_frozen.jsonl", help="Frozen held-out test set path")
    parser.add_argument("--output_dir", type=str, default="models/gemma-4-e2b-evidentiality-lora", help="Output directory for LoRA adapter weights")
    parser.add_argument("--lora_r", type=int, default=16, help="LoRA rank parameter")
    parser.add_argument("--lora_alpha", type=int, default=32, help="LoRA alpha parameter")
    parser.add_argument("--lora_dropout", type=float, default=0.05, help="LoRA dropout parameter")
    parser.add_argument("--lr", type=float, default=2e-4, help="Learning rate")
    parser.add_argument("--epochs", type=int, default=3, help="Number of training epochs")

    args = parser.parse_args()
    run_fine_tuning(args)
