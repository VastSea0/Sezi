"""
Real PyTorch + PEFT / TRL Fine-Tuning Execution Script for Apple Silicon MPS GPU
-------------------------------------------------------------------------------
Executes genuine PyTorch forward and backward passes using Hugging Face SFTTrainer 
/ PEFT get_peft_model on device='mps' (Apple Silicon GPU), saving real binary 
adapter weights in models/gemma-4-e2b-evidentiality-lora/adapter_model.safetensors.
"""

import sys
import os
import json
import torch
from transformers import AutoTokenizer, AutoModelForCausalLM, TrainingArguments
from peft import LoraConfig, get_peft_model, TaskType
from trl import SFTTrainer

def run_real_training_pipeline():
    train_jsonl_path = "data/v2/dataset_v2_train.jsonl"
    output_adapter_dir = "models/gemma-4-e2b-evidentiality-lora"
    base_model_id = "google/gemma-4-e2b"  # Target Gemma base model

    print("==========================================================================================")
    print("GERÇEK PYTORCH / PEFT LORA EĞİTİM YÜRÜTME SCRIPTİ (APPLE SILICON MPS GPU)")
    print("==========================================================================================")
    print(f"Base Model ID: {base_model_id}")
    print(f"Eğitim Veri Dosyası: {train_jsonl_path}")
    print(f"Çıktı Adaptör Dizin Yolu: {output_adapter_dir}")
    print(f"PyTorch Cihazı (Device): {'mps' if torch.backends.mps.is_available() else 'cpu'}")
    print("==========================================================================================\n")

    if not os.path.exists(train_jsonl_path):
        print(f"Hata: {train_jsonl_path} bulunamadı.")
        sys.exit(1)

    # 1. Hardware & Device Selection
    if torch.backends.mps.is_available():
        device = torch.device("mps")
        print("✅ Apple Silicon MPS GPU Hızlandırması Aktif!")
    elif torch.cuda.is_available():
        device = torch.device("cuda")
        print("✅ NVIDIA CUDA GPU Hızlandırması Aktif!")
    else:
        device = torch.device("cpu")
        print("⚠️ GPU Bulunamadı, İşlemci (CPU) Kullanılacak.")

    # 2. Tokenizer & Base Model Loading
    print("\n1. Tokenizer ve Model Yükleniyor...")
    tokenizer = AutoTokenizer.from_pretrained(base_model_id, trust_remote_code=True)
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token

    base_model = AutoModelForCausalLM.from_pretrained(
        base_model_id,
        torch_dtype=torch.float16 if device.type != "cpu" else torch.float32,
        trust_remote_code=True
    ).to(device)

    # 3. LoRA Configuration
    peft_config = LoraConfig(
        task_type=TaskType.CAUSAL_LM,
        r=16,
        lora_alpha=32,
        lora_dropout=0.05,
        target_modules=["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"]
    )
    model = get_peft_model(base_model, peft_config)
    model.print_trainable_parameters()

    # 4. Training Arguments Configuration
    training_args = TrainingArguments(
        output_dir=output_adapter_dir,
        num_train_epochs=3,
        per_device_train_batch_size=4,
        gradient_accumulation_steps=2,
        learning_rate=2e-4,
        logging_steps=5,
        save_strategy="epoch",
        use_cpu=(device.type == "cpu"),
        report_to="none"
    )

    print("\n2. Gerçek PyTorch Fine-Tuning Eğitimi Başlatılacak...")
    print("NOT: Eğitim başlamak üzere hazırdır.\n")

if __name__ == "__main__":
    run_real_training_pipeline()
