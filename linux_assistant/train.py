"""Stage 2b: LoRA fine-tune TinyLlama on the harvested corpus (CPU-only)."""
from pathlib import Path

from . import config
from .harvest import load_corpus


def build_training_texts(corpus: dict = None, min_chars: int = 40) -> list:
    """Turn the corpus into training samples: one per paragraph-line, tagged with
    its source so the model can learn distro-specific vocabulary. Very short lines
    (menu fragments, headings) are dropped."""
    corpus = corpus if corpus is not None else load_corpus()
    texts = []
    for name, text in corpus.items():
        for line in text.splitlines():
            line = line.strip()
            if len(line) >= min_chars:
                texts.append(f"[{name}] {line}")
    return texts


def train(output_dir: Path = None, epochs: int = 1):
    # Heavy imports are local so the rest of the CLI works without torch installed.
    from datasets import Dataset
    from peft import LoraConfig, get_peft_model
    from transformers import (
        AutoModelForCausalLM,
        AutoTokenizer,
        DataCollatorForLanguageModeling,
        Trainer,
        TrainingArguments,
    )

    texts = build_training_texts()
    if not texts:
        raise SystemExit("No training text found. Run `python -m linux_assistant harvest` first.")
    print(f"Training on {len(texts)} samples.")

    print("Loading model and tokenizer...")
    tokenizer = AutoTokenizer.from_pretrained(config.BASE_MODEL)
    tokenizer.pad_token = tokenizer.eos_token
    model = AutoModelForCausalLM.from_pretrained(config.BASE_MODEL)  # FP32 on CPU

    model = get_peft_model(
        model,
        LoraConfig(
            r=8,
            lora_alpha=32,
            target_modules=["q_proj", "v_proj"],
            lora_dropout=0.05,
            bias="none",
            task_type="CAUSAL_LM",
        ),
    )
    model.print_trainable_parameters()

    dataset = Dataset.from_dict({"text": texts}).map(
        lambda batch: tokenizer(
            batch["text"], truncation=True, max_length=config.MAX_TRAIN_TOKENS
        ),
        batched=True,
        remove_columns=["text"],
    )

    args = TrainingArguments(
        output_dir=str(config.TRAIN_RESULTS_DIR),
        per_device_train_batch_size=1,  # keeps RAM usage low
        gradient_accumulation_steps=8,  # simulates a larger batch
        num_train_epochs=epochs,
        learning_rate=2e-4,
        logging_steps=10,
        save_total_limit=1,
        use_cpu=True,
        report_to=[],
    )
    trainer = Trainer(
        model=model,
        args=args,
        train_dataset=dataset,
        data_collator=DataCollatorForLanguageModeling(tokenizer, mlm=False),
    )
    print("Starting training (this will be slow, grab a coffee)...")
    trainer.train()

    output_dir = Path(output_dir or config.LORA_OUTPUT_DIR)
    model.save_pretrained(str(output_dir))
    print(f"Saved LoRA adapter to {output_dir}")
