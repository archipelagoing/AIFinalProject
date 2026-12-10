"""Train Compass synthetic SFT data with regular LoRA on CUDA, MPS, or CPU."""
from __future__ import annotations
import argparse, json, os, platform
from pathlib import Path
import torch
from peft import LoraConfig, get_peft_model
from transformers import AutoModelForCausalLM, AutoTokenizer, DataCollatorForLanguageModeling, Trainer, TrainingArguments

ROOT = Path(__file__).resolve().parents[1]

def pick_device():
    if torch.cuda.is_available(): return "cuda"
    if hasattr(torch.backends, "mps") and torch.backends.mps.is_available(): return "mps"
    return "cpu"

def examples(path, selected, tokenizer, max_length):
    rows = []
    for line in path.read_text().splitlines():
        if not line.strip(): continue
        item = json.loads(line)
        if item["id"] not in selected: continue
        text = "### User\n" + item["user"]["question"] + "\n### Assistant\n" + item["assistant"]["response"] + tokenizer.eos_token
        encoded = tokenizer(text, truncation=True, max_length=max_length)
        encoded["labels"] = encoded["input_ids"].copy()
        rows.append(encoded)
    return rows

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default="training/qlora_config.json")
    parser.add_argument("--smoke", action="store_true")
    args = parser.parse_args()
    config = json.loads((ROOT / args.config).read_text())
    device = pick_device()
    if device == "mps": os.environ.setdefault("PYTORCH_ENABLE_MPS_FALLBACK", "1")
    print(f"device={device} machine={platform.machine()} torch={torch.__version__}")
    tokenizer = AutoTokenizer.from_pretrained(config["base_model"])
    if tokenizer.pad_token is None: tokenizer.pad_token = tokenizer.eos_token
    model = AutoModelForCausalLM.from_pretrained(config["base_model"], torch_dtype=torch.float32 if device != "cuda" else torch.bfloat16)
    model.config.use_cache = False
    model = get_peft_model(model, LoraConfig(r=config["lora"]["r"], lora_alpha=config["lora"]["alpha"], lora_dropout=config["lora"]["dropout"], target_modules=config["lora"]["target_modules"], task_type="CAUSAL_LM"))
    model.print_trainable_parameters()
    split = json.loads((ROOT / config["split_manifest"]).read_text())
    train_ids, eval_ids = set(split["splits"]["train"]), set(split["splits"]["validation"])
    if args.smoke: train_ids, eval_ids = set(list(train_ids)[:8]), set(list(eval_ids)[:2])
    train_data = examples(ROOT / config["dataset"], train_ids, tokenizer, config["training"]["max_seq_length"])
    eval_data = examples(ROOT / config["dataset"], eval_ids, tokenizer, config["training"]["max_seq_length"])
    output_dir = ROOT / config["output_dir"]
    if args.smoke: output_dir = output_dir.with_name(output_dir.name + "_smoke")
    training_args = TrainingArguments(output_dir=str(output_dir), num_train_epochs=1 if args.smoke else config["training"]["epochs"], learning_rate=config["training"]["learning_rate"], per_device_train_batch_size=1, gradient_accumulation_steps=1 if args.smoke else config["training"]["gradient_accumulation_steps"], max_steps=1 if args.smoke else -1, logging_steps=1 if args.smoke else config["training"]["logging_steps"], save_strategy="no" if args.smoke else "epoch", eval_strategy="no" if args.smoke else "epoch", report_to=[], remove_unused_columns=False, use_cpu=device == "cpu", dataloader_pin_memory=False)
    trainer = Trainer(model=model, args=training_args, train_dataset=train_data, eval_dataset=eval_data, data_collator=DataCollatorForLanguageModeling(tokenizer=tokenizer, mlm=False))
    trainer.train()
    if not args.smoke: trainer.save_model(str(output_dir)); tokenizer.save_pretrained(str(output_dir))
    print(f"completed={'smoke' if args.smoke else 'full'} output={output_dir}")
    return 0

if __name__ == "__main__":
    main()
