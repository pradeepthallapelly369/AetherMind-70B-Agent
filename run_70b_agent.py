#!/usr/bin/env python3
"""
AirLLM 70B Local Agent Execution Script

Runs 70B parameter models (e.g. Meta-Llama-3-70B-Instruct, Qwen1.5-72B-Chat, Anima-70B)
locally on standard CPU/GPU memory using AirLLM's layer-wise streaming architecture.
"""

import sys
import os
import argparse
import shutil
import time

def check_disk_space(required_gb=140):
    total, used, free = shutil.disk_usage("/")
    free_gb = free / (1024 ** 3)
    print(f"[*] Available disk space: {free_gb:.2f} GB")
    if free_gb < required_gb:
        print(f"[!] WARNING: Downloading an unquantized 70B model requires ~{required_gb} GB.")
        print(f"[!] You have {free_gb:.2f} GB available. Consider using a 4bit/quantized model or clearing disk cache.")
    else:
        print(f"[✓] Sufficient disk space for 70B model execution.")

def parse_args():
    parser = argparse.ArgumentParser(description="AirLLM 70B Local Agent Runner")
    parser.add_argument(
        "--model",
        type=str,
        default="garage-bAInd/Anima-70B-100k",
        help="HuggingFace model ID or local directory path (Default: garage-bAInd/Anima-70B-100k or meta-llama/Meta-Llama-3-70B-Instruct)",
    )
    parser.add_argument(
        "--prompt",
        type=str,
        default=None,
        help="Single prompt to execute. If omitted, launches interactive prompt mode.",
    )
    parser.add_argument(
        "--max-tokens",
        type=int,
        default=128,
        help="Maximum new tokens to generate (Default: 128)",
    )
    parser.add_argument(
        "--max-input-len",
        type=int,
        default=512,
        help="Maximum input token sequence length (Default: 512)",
    )
    parser.add_argument(
        "--prefetch",
        action="store_true",
        default=True,
        help="Enable background layer prefetching for faster generation (Default: True)",
    )
    parser.add_argument(
        "--no-prefetch",
        action="store_false",
        dest="prefetch",
        help="Disable background layer prefetching",
    )
    parser.add_argument(
        "--compression",
        type=str,
        default=None,
        choices=["4bit", "8bit"],
        help="Optional weight compression mode (e.g. 4bit or 8bit to reduce layer RAM size)",
    )
    parser.add_argument(
        "--hf-token",
        type=str,
        default=os.getenv("HF_TOKEN"),
        help="HuggingFace authentication token (required for gated models like Llama 3)",
    )
    return parser.parse_args()

def main():
    args = parse_args()

    print("==================================================")
    print("           AirLLM 70B Local Agent Runner          ")
    print("==================================================")
    
    check_disk_space()

    # Import airllm inside main to report import errors cleanly
    try:
        from airllm import AutoModel
        import torch
    except ImportError as e:
        print(f"[!] Error importing AirLLM: {e}")
        print("[!] Please run `setup_airllm.sh` or activate the virtualenv (`source .venv/bin/activate`).")
        sys.exit(1)

    print(f"\n[*] Target Model: {args.model}")
    print(f"[*] Layer Prefetching: {'Enabled' if args.prefetch else 'Disabled'}")
    if args.compression:
        print(f"[*] Compression Mode: {args.compression}")

    kwargs = {}
    if args.hf_token:
        kwargs["hf_token"] = args.hf_token
    if args.compression:
        kwargs["compression"] = args.compression
    
    device = "cuda:0" if torch.cuda.is_available() else "cpu"
    print(f"\n[*] Initializing AirLLM model on '{device}' (this may download weights on first launch)...")
    start_time = time.time()
    try:
        model = AutoModel.from_pretrained(
            args.model,
            device=device,
            prefetching=args.prefetch,
            **kwargs
        )
        print(f"[✓] Model initialized in {time.time() - start_time:.2f} seconds.")
    except Exception as e:
        print(f"[!] Failed to load model '{args.model}': {e}")
        print("[!] Tip: If this model is gated (e.g. Meta-Llama-3), set your token via --hf-token or HF_TOKEN env var.")
        sys.exit(1)

    def generate_response(prompt_text):
        print(f"\n[Agent Input]: {prompt_text}")
        print("[Agent Output]: ", end="", flush=True)
        gen_start = time.time()
        
        tokenizer = model.tokenizer
        messages = [
            {"role": "system", "content": "You are a helpful, intelligent local AI assistant."},
            {"role": "user", "content": prompt_text}
        ]
        if hasattr(tokenizer, "apply_chat_template") and callable(tokenizer.apply_chat_template):
            try:
                full_prompt = tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
            except Exception:
                full_prompt = f"User: {prompt_text}\nAssistant: "
        else:
            full_prompt = f"User: {prompt_text}\nAssistant: "

        inputs = tokenizer(
            [full_prompt],
            return_tensors="pt",
            return_attention_mask=False,
            truncation=True,
            max_length=args.max_input_len,
        )
        
        input_len = inputs["input_ids"].shape[1]
        pad_id = tokenizer.eos_token_id if tokenizer.eos_token_id is not None else 0

        output_tokens = model.generate(
            inputs["input_ids"],
            max_new_tokens=args.max_tokens,
            use_cache=True,
            do_sample=True,
            temperature=0.7,
            top_p=0.9,
            pad_token_id=pad_id,
            return_dict_in_generate=True,
        )
        
        gen_tokens = output_tokens.sequences[0][input_len:]
        response_text = tokenizer.decode(gen_tokens, skip_special_tokens=True).strip()
        gen_duration = time.time() - gen_start
        
        print("\n" + "-" * 50)
        print(response_text)
        print("-" * 50)
        print(f"[✓] Generation finished in {gen_duration:.2f} seconds.")
        return response_text

    # Single Prompt Mode
    if args.prompt:
        generate_response(args.prompt)
        return

    # Interactive REPL Mode
    print("\n==================================================")
    print("      Interactive 70B Agent Session (type 'exit' to quit)     ")
    print("==================================================")
    while True:
        try:
            user_input = input("\nUser > ").strip()
            if not user_input:
                continue
            if user_input.lower() in ["exit", "quit"]:
                print("Exiting agent session. Goodbye!")
                break
            generate_response(user_input)
        except (KeyboardInterrupt, EOFError):
            print("\nSession interrupted. Exiting.")
            break

if __name__ == "__main__":
    main()
