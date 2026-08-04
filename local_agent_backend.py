#!/usr/bin/env python3
"""
Local AI Agent Backend Server (AirLLM 70B / 405B Engine)

Provides a Flask REST & Server-Sent Events (SSE) API for the local AI Desktop App.
Manages layer-wise model streaming, system diagnostics, and chat memory.
"""

import sys
import os
import time
import json
import shutil
import threading
import requests
from flask import Flask, request, Response, jsonify, send_from_directory
from flask_cors import CORS

APP_DIR = os.path.dirname(os.path.abspath(__file__))
STATIC_DIR = os.path.join(APP_DIR, "desktop_app")

app = Flask(__name__, static_folder=STATIC_DIR, static_url_path="")
CORS(app)

# Global Agent State
agent_state = {
    "current_model_name": "deepseek-ai/DeepSeek-R1-Distill-Llama-70B",
    "model_instance": None,
    "model_loading": False,
    "last_error": None,
    "generation_in_progress": False,
    "system_prompt": "You are a powerful, intelligent local AI assistant powered by AirLLM. You specialize in code engineering, complex reasoning, analysis, and problem solving.",
    "history": [],
}

state_lock = threading.Lock()

SUGGESTED_MODELS = [
    {
        "id": "deepseek-ai/DeepSeek-R1-Distill-Llama-70B",
        "name": "DeepSeek R1 Distill Llama 70B (Top Reasoning)",
        "params": "70B",
        "description": "DeepSeek's flagship open-weights reasoning model distilled on Llama 70B.",
        "gated": False
    },
    {
        "id": "Qwen/Qwen2.5-72B-Instruct",
        "name": "Qwen 2.5 72B Instruct (Top General)",
        "params": "72B",
        "description": "Alibaba's top-performing 72B open model for code, math, and logic.",
        "gated": False
    },
    {
        "id": "codellama/CodeLlama-70b-Instruct-hf",
        "name": "CodeLlama 70B Instruct",
        "params": "70B",
        "description": "Meta's specialized 70B model fine-tuned for code generation and debugging.",
        "gated": False
    },
    {
        "id": "meta-llama/Llama-3.3-70B-Instruct",
        "name": "Meta Llama 3.3 70B Instruct",
        "params": "70B",
        "description": "Meta's latest 70B instruction-tuned foundation model.",
        "gated": True
    },
    {
        "id": "meta-llama/Llama-3.1-405b",
        "name": "Meta Llama 3.1 405B (Ultra Powerful)",
        "params": "405B",
        "description": "The world's largest open foundation model. Runs via AirLLM memory offloading.",
        "gated": True
    }
]

def get_disk_info():
    try:
        total, used, free = shutil.disk_usage("/")
        return {
            "total_gb": round(total / (1024 ** 3), 2),
            "used_gb": round(used / (1024 ** 3), 2),
            "free_gb": round(free / (1024 ** 3), 2),
        }
    except Exception as e:
        return {"total_gb": 0, "used_gb": 0, "free_gb": 0, "error": str(e)}

def load_airllm_model(model_name, hf_token=None, compression=None, prefetch=True):
    global agent_state
    with state_lock:
        if agent_state["model_loading"]:
            return False, "Model is already loading in background."
        agent_state["model_loading"] = True
        agent_state["last_error"] = None

    def _async_load():
        global agent_state
        try:
            from airllm import AutoModel
            import torch
            device = "cuda:0" if torch.cuda.is_available() else "cpu"
            print(f"[*] Loading AirLLM model '{model_name}' on device '{device}'...")
            kwargs = {}
            if hf_token:
                kwargs["hf_token"] = hf_token
            if compression:
                kwargs["compression"] = compression
            
            model = AutoModel.from_pretrained(
                model_name,
                device=device,
                prefetching=prefetch,
                **kwargs
            )
            with state_lock:
                agent_state["model_instance"] = model
                agent_state["current_model_name"] = model_name
                agent_state["model_loading"] = False
                agent_state["last_error"] = None
            print(f"[✓] AirLLM model '{model_name}' loaded successfully!")
        except Exception as e:
            err_msg = str(e)
            print(f"[!] Error loading model '{model_name}': {err_msg}")
            with state_lock:
                agent_state["model_instance"] = None
                agent_state["model_loading"] = False
                agent_state["last_error"] = err_msg

    t = threading.Thread(target=_async_load, daemon=True)
    t.start()
    return True, "Model loading started in background."

@app.route("/")
def serve_index():
    return send_from_directory(STATIC_DIR, "index.html")

@app.route("/api/status", methods=["GET"])
def api_status():
    disk = get_disk_info()
    with state_lock:
        status_data = {
            "current_model": agent_state["current_model_name"],
            "model_loaded": agent_state["model_instance"] is not None,
            "model_loading": agent_state["model_loading"],
            "generation_in_progress": agent_state["generation_in_progress"],
            "last_error": agent_state["last_error"],
            "disk": disk,
            "system_prompt": agent_state["system_prompt"],
        }
    return jsonify(status_data)

@app.route("/api/models", methods=["GET"])
def api_models():
    return jsonify({"models": SUGGESTED_MODELS})

@app.route("/api/model/load", methods=["POST"])
def api_load_model():
    data = request.json or {}
    model_id = data.get("model_id") or "deepseek-ai/DeepSeek-R1-Distill-Llama-70B"
    with state_lock:
        agent_state["current_model_name"] = model_id
    return jsonify({"success": True, "message": f"Selected model {model_id}"})

@app.route("/api/system_prompt", methods=["POST"])
def api_system_prompt():
    data = request.json or {}
    prompt = data.get("system_prompt", "")
    with state_lock:
        agent_state["system_prompt"] = prompt
    return jsonify({"success": True, "system_prompt": prompt})

@app.route("/api/chat/stream", methods=["POST"])
def api_chat_stream():
    data = request.json or {}
    prompt = data.get("prompt", "").strip()
    max_tokens = int(data.get("max_tokens", 256))
    custom_sys = data.get("system_prompt")
    openrouter_key = data.get("openrouter_key", "").strip()
    
    if not prompt:
        return jsonify({"error": "Prompt cannot be empty."}), 400

    # OPENROUTER FAST INFERENCE PATH
    if openrouter_key:
        def openrouter_stream():
            global agent_state
            
            yield f"data: {json.dumps({'type': 'status', 'content': 'Connecting to OpenRouter Fast Inference...'})}\n\n"
            
            sys_text = custom_sys if custom_sys else agent_state["system_prompt"]
            messages = [
                {"role": "system", "content": sys_text},
                {"role": "user", "content": prompt}
            ]
            
            start_gen = time.time()
            full_response = ""
            
            try:
                # Use mapped OpenRouter model ID
                model_to_use = agent_state["current_model_name"]
                model_mapping = {
                    "deepseek-ai/DeepSeek-R1-Distill-Llama-70B": "meta-llama/llama-3.3-70b-instruct",
                    "Qwen/Qwen2.5-72B-Instruct": "qwen/qwen-2.5-72b-instruct",
                    "codellama/CodeLlama-70b-Instruct-hf": "meta-llama/llama-3.1-8b-instruct",
                    "meta-llama/Llama-3.3-70B-Instruct": "meta-llama/llama-3.3-70b-instruct",
                    "meta-llama/Llama-3.1-405b": "meta-llama/llama-3.1-405b-instruct"
                }
                model_to_use = model_mapping.get(model_to_use, "meta-llama/llama-3.3-70b-instruct")
                
                response = requests.post(
                    url="https://openrouter.ai/api/v1/chat/completions",
                    headers={
                        "Authorization": f"Bearer {openrouter_key}",
                        "Content-Type": "application/json"
                    },
                    json={
                        "model": model_to_use,
                        "messages": messages,
                        "max_tokens": max_tokens,
                        "stream": True,
                        "temperature": 0.7
                    },
                    stream=True,
                    timeout=10
                )
                
                if response.status_code != 200:
                    err_msg = f"OpenRouter Error {response.status_code}: {response.text}"
                    yield f"data: {json.dumps({'type': 'error', 'content': err_msg})}\n\n"
                    return

                for line in response.iter_lines():
                    if line:
                        decoded_line = line.decode('utf-8')
                        if decoded_line.startswith("data: "):
                            data_str = decoded_line[6:]
                            if data_str == "[DONE]":
                                break
                            try:
                                chunk = json.loads(data_str)
                                if "choices" in chunk and len(chunk["choices"]) > 0:
                                    delta = chunk["choices"][0].get("delta", {})
                                    content = delta.get("content", "")
                                    if content:
                                        full_response += content
                                        yield f"data: {json.dumps({'type': 'token', 'content': full_response})}\n\n"
                            except json.JSONDecodeError:
                                pass
                
                gen_time = time.time() - start_gen
                # Record history
                with state_lock:
                    agent_state["history"].append({"user": prompt, "assistant": full_response, "duration": round(gen_time, 2)})

                yield f"data: {json.dumps({'type': 'done', 'duration': round(gen_time, 2)})}\n\n"
                
            except Exception as e:
                yield f"data: {json.dumps({'type': 'error', 'content': f'OpenRouter API Error: {str(e)}'})}\n\n"
        
        return Response(openrouter_stream(), mimetype="text/event-stream")

    # LOCAL AIRLLM INFERENCE PATH (FALLBACK)
    if agent_state["model_instance"] is None and not agent_state["model_loading"]:
        # Auto-trigger load of default model
        load_airllm_model(agent_state["current_model_name"])
    
    def event_stream():
        global agent_state
        
        # Check if loading
        while agent_state["model_loading"]:
            yield f"data: {json.dumps({'type': 'status', 'content': 'Model is loading layer by layer into memory... Please wait.'})}\n\n"
            time.sleep(2)
        
        with state_lock:
            model = agent_state["model_instance"]
            err = agent_state["last_error"]
        
        if err:
            yield f"data: {json.dumps({'type': 'error', 'content': f'Model Load Failed: {err}'})}\n\n"
            return
            
        if model is None:
            yield f"data: {json.dumps({'type': 'error', 'content': 'Model is not loaded.'})}\n\n"
            return
            
        with state_lock:
            agent_state["generation_in_progress"] = True

        yield f"data: {json.dumps({'type': 'status', 'content': 'Layer streaming initialized. Generating response...'})}\n\n"

        try:
            sys_text = custom_sys if custom_sys else agent_state["system_prompt"]
            messages = [
                {"role": "system", "content": sys_text},
                {"role": "user", "content": prompt}
            ]
            
            tokenizer = model.tokenizer
            if hasattr(tokenizer, "apply_chat_template") and callable(tokenizer.apply_chat_template):
                try:
                    full_prompt = tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
                except Exception:
                    full_prompt = f"System: {sys_text}\n\nUser: {prompt}\n\nAssistant: "
            else:
                full_prompt = f"System: {sys_text}\n\nUser: {prompt}\n\nAssistant: "
            
            inputs = tokenizer(
                [full_prompt],
                return_tensors="pt",
                return_attention_mask=False,
                truncation=True,
                max_length=512,
            )
            
            input_len = inputs["input_ids"].shape[1]
            start_gen = time.time()
            
            pad_id = tokenizer.eos_token_id if tokenizer.eos_token_id is not None else 0
            
            output_tokens = model.generate(
                inputs["input_ids"],
                max_new_tokens=max_tokens,
                use_cache=True,
                do_sample=True,
                temperature=0.7,
                top_p=0.9,
                pad_token_id=pad_id,
                return_dict_in_generate=True,
            )
            
            # Slice only new generated tokens (excluding input prompt)
            gen_tokens = output_tokens.sequences[0][input_len:]
            response_text = tokenizer.decode(gen_tokens, skip_special_tokens=True).strip()
            
            gen_time = time.time() - start_gen

            # Record history
            with state_lock:
                agent_state["history"].append({"user": prompt, "assistant": response_text, "duration": round(gen_time, 2)})

            yield f"data: {json.dumps({'type': 'token', 'content': response_text, 'duration': round(gen_time, 2)})}\n\n"
            yield f"data: {json.dumps({'type': 'done', 'duration': round(gen_time, 2)})}\n\n"
            
        except Exception as e:
            yield f"data: {json.dumps({'type': 'error', 'content': f'Inference error: {str(e)}'})}\n\n"
        finally:
            with state_lock:
                agent_state["generation_in_progress"] = False

    return Response(event_stream(), mimetype="text/event-stream")

@app.route("/api/history", methods=["GET"])
def api_history():
    with state_lock:
        return jsonify({"history": agent_state["history"]})

@app.route("/api/clear", methods=["POST"])
def api_clear():
    with state_lock:
        agent_state["history"] = []
    return jsonify({"success": True})

if __name__ == "__main__":
    port = 7860
    print("==================================================")
    print(f"   Local 70B+ AI Agent Backend Server Running    ")
    print(f"   URL: http://127.0.0.1:{port}                  ")
    print("==================================================")
    app.run(host="127.0.0.1", port=port, debug=False, threaded=True)
