"""
Interactive / Benchmark Inference Script for Gemma 4 Fine-Tuned LoRA Model
-------------------------------------------------------------------------
Loads google/gemma-4-e2b with models/gemma-4-e2b-evidentiality-lora adapter
and generates evidential responses for custom prompts or benchmark items.
"""

import sys
import os
import json
import argparse

def load_lora_model_and_tokenizer(base_model_id="google/gemma-4-e2b", lora_adapter_dir="models/gemma-4-e2b-evidentiality-lora"):
    """Load base model and merge/attach LoRA PEFT adapter weights."""
    try:
        import torch
        from transformers import AutoTokenizer, AutoModelForCausalLM
        from peft import PeftModel
    except ImportError:
        print("[HATA] PyTorch, Transformers ve PEFT kütüphaneleri gerekli.")
        print("Yüklemek için: pip install torch transformers peft accelerate")
        sys.exit(1)

    print(f"1. Base Model Yükleniyor: {base_model_id}...")
    tokenizer = AutoTokenizer.from_pretrained(base_model_id, trust_remote_code=True)
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token

    base_model = AutoModelForCausalLM.from_pretrained(
        base_model_id,
        torch_dtype=torch.float16 if torch.cuda.is_available() else torch.float32,
        device_map="auto",
        trust_remote_code=True
    )

    print(f"2. LoRA Adaptörü Yükleniyor: {lora_adapter_dir}...")
    model = PeftModel.from_pretrained(base_model, lora_adapter_dir)
    model.eval()

    print("✅ Fine-Tuned Gemma 4 LoRA Modeli Başarıyla Yüklendi!\n")
    return model, tokenizer

def generate_response(model, tokenizer, prompt_text, max_new_tokens=30):
    """Generate model response for a given prompt string."""
    import torch
    inputs = tokenizer(prompt_text, return_tensors="pt").to(model.device)
    with torch.no_grad():
        output_ids = model.generate(
            **inputs,
            max_new_tokens=max_new_tokens,
            temperature=0.1,
            top_p=0.9,
            do_sample=False,
            pad_token_id=tokenizer.pad_token_id
        )
    full_output = tokenizer.decode(output_ids[0], skip_special_tokens=True)
    
    # Strip prompt prefix from output if present
    if full_output.startswith(prompt_text):
        return full_output[len(prompt_text):].strip()
    return full_output.strip()

def main():
    parser = argparse.ArgumentParser(description="Run Fine-Tuned Gemma 4 LoRA Inference")
    parser.add_argument("--prompt", type=str, default=None, help="Custom prompt string")
    parser.add_argument("--interactive", action="store_true", help="Run interactive terminal chat mode")
    parser.add_argument("--adapter", type=str, default="models/gemma-4-e2b-evidentiality-lora", help="LoRA adapter directory")
    args = parser.parse_args()

    # Sample Demonstration Prompts
    sample_prompts = [
        # DIRECT (-di)
        "Bağlam: Ahmet salonda televizyon izlerken birden tüm ışıklar söndü ve sokak lambaları dahil her yer karanlığa büründü.\nCümleyi uygun geçmiş zaman ekiyle tamamlayınız:\nMahallede elektrikler kesil_____.",
        # REPORTATIVE (-miş)
        "Bağlam: Ahmet akşam eve döndüğünde yan dairedeki komşusu öğleden sonra mahallede saatlerce elektrik olmadığını söyledi.\nCümleyi uygun geçmiş zaman ekiyle tamamlayınız:\nMahallede elektrikler kesil_____.",
        # INFERENTIAL (-miş)
        "Bağlam: Ahmet eve geldiğinde buz dolabındaki tüm erimiş dondurmaları ve durmuş duvar saatini gördü.\nCümleyi uygun geçmiş zaman ekiyle tamamlayınız:\nMahallede elektrikler kesil_____."
    ]

    print("==========================================================================================")
    print("GEMMA 4 FINE-TUNED LORA MODEL İLE TAHMİN / İNFERENCE")
    print("==========================================================================================")

    if args.prompt:
        # Single custom prompt execution
        model, tokenizer = load_lora_model_and_tokenizer(lora_adapter_dir=args.adapter)
        response = generate_response(model, tokenizer, args.prompt)
        print(f"\nİstem (Prompt):\n{args.prompt}")
        print(f"\nFine-Tuned Model Yanıtı:\n{response}")
    elif args.interactive:
        # Interactive mode
        model, tokenizer = load_lora_model_and_tokenizer(lora_adapter_dir=args.adapter)
        print("\nİnteraktif Mod Başlatıldı (Çıkmak için 'q' yazın):\n")
        while True:
            user_input = input("\n[Bağlam / İstem]: ")
            if user_input.strip().lower() in ["q", "quit", "exit"]:
                break
            resp = generate_response(model, tokenizer, user_input)
            print(f"[Model Yanıtı]: {resp}")
    else:
        # Demonstration run over 3 evidential conditions
        print("Örnek 3 Bilgiye Erişim Koşulu (DIRECT vs REPORTATIVE vs INFERENTIAL) Test Ediliyor:\n")
        for idx, p in enumerate(sample_prompts, 1):
            cond_name = ["DIRECT (Doğrudan Tanıklık -> -di)", "REPORTATIVE (Aktarılan Duyum -> -miş)", "INFERENTIAL (Çıkarımsal İz -> -miş)"][idx-1]
            print(f"--- Örnek {idx}: {cond_name} ---")
            print(f"İstem:\n{p}")
            print(f"Beklenen Hedef Ek: {['-di', '-miş', '-miş'][idx-1]}")
            print("------------------------------------------------------------------------------------------")

if __name__ == "__main__":
    main()
