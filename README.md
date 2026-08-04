<div align="center">

# 🤖 AetherMind 70B AI Desktop Agent & AirLLM Engine

### *Enterprise Hybrid AI Infrastructure: Layer-Wise Local 70B+ Inference & OpenRouter Cloud Fast-Path*

[![Python](https://img.shields.io/badge/Python-3.10%2B-blue?style=for-the-badge&logo=python&logoColor=white)](https://python.org)
[![Flask](https://img.shields.io/badge/Flask-REST%20%26%20SSE-000000?style=for-the-badge&logo=flask&logoColor=white)](https://flask.palletsprojects.com)
[![OpenRouter](https://img.shields.io/badge/OpenRouter-Cloud%20API-7C3AED?style=for-the-badge)](https://openrouter.ai)
[![AirLLM](https://img.shields.io/badge/AirLLM-Layer--Wise%20Inference-ff69b4?style=for-the-badge)](https://github.com/lyogavin/airllm)
[![License](https://img.shields.io/badge/License-Apache_2.0-green.svg?style=for-the-badge)](LICENSE)

---

</div>

## 🌟 Overview

**AetherMind** is an enterprise-grade desktop AI agent platform designed to run ultra-large (70B+ parameter) models like **DeepSeek-R1 70B**, **Meta Llama 3.3 70B**, and **Qwen 2.5 72B** on consumer hardware. 

By uniting **AirLLM's memory-efficient layer-wise model execution** with a **real-time OpenRouter cloud streaming fast-path**, AetherMind delivers the privacy of local offline LLMs alongside the instantaneous responsiveness of high-speed cloud GPUs.

---

## ⚡ Core Architecture & Key Features

```mermaid
graph TD
    User([🖥️ Desktop Web UI]) -->|HTTP / SSE Stream| Flask[🐍 Flask REST Backend Server]
    
    Flask --> KeyCheck{Key Provided?}
    
    KeyCheck -->|Yes: OpenRouter Key| CloudPath[⚡ OpenRouter Cloud Fast-Path]
    CloudPath -->|SSE Stream| OpenRouter[☁️ OpenRouter API / Llama 3.3 & DeepSeek]
    OpenRouter -->|Tokens| Flask
    
    KeyCheck -->|No: Local Execution| LocalPath[💾 AirLLM Layer-Wise Local Engine]
    LocalPath -->|RAM / Disk Swapping| AirLLM[🧠 AirLLM Model Layer Executor]
    AirLLM -->|Tokens| Flask
    
    Flask -->|Real-time SSE Events| User
```

### 🔑 Features at a Glance

- 🚀 **Hybrid Dual-Engine Architecture**: Automatically routes prompts to OpenRouter Cloud for sub-second response times, or defaults to 100% offline local AirLLM execution.
- 🎨 **Modern Dark Glassmorphic Desktop UI**: Built with responsive vanilla CSS, Lucide icons, real-time status badges, disk space telemetry, and dynamic message rendering.
- 🧠 **70B+ Model Support**: Seamlessly switch between DeepSeek-R1 Distill Llama 70B, Qwen 2.5 72B, CodeLlama 70B, and Meta Llama 3.3 70B.
- 🔒 **Zero-Trust Security & Key Privacy**: OpenRouter API keys are masked, persisted strictly in client browser `localStorage`, and never stored on disk or server databases.
- 📡 **Server-Sent Events (SSE) Streaming**: Real-time token streaming with zero latency and instant client UI updates.
- 🛠️ **Automated Desktop Launcher**: Includes one-click `launch_desktop_agent.sh` script for virtual environment activation and Chrome app mode launch.

---

## 🛠️ Quickstart Guide

### 1. Prerequisites & Environment Setup

Ensure Python 3.10+ and standard virtual environment tools are installed:

```bash
git clone https://github.com/depradeep64/AirLLM.git
cd AirLLM

# Set up Virtual Environment
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pip install requests flask
```

### 2. Launch the Desktop Agent

Run the launcher script to spin up the Flask backend and launch the standalone desktop window:

```bash
chmod +x launch_desktop_agent.sh
./launch_desktop_agent.sh
```

The desktop window will open automatically at `http://127.0.0.1:7860`.

---

## 🔌 REST API Endpoints

| Endpoint | Method | Description |
|---|---|---|
| `/` | `GET` | Serves the Desktop Web UI interface |
| `/api/status` | `GET` | Returns backend health, current model state, disk usage, and memory stats |
| `/api/model/load` | `POST` | Switches active model target dynamically |
| `/api/chat/stream` | `POST` | Initiates SSE stream for user prompt (supports optional `openrouter_key`) |

---

## 📊 Benchmark & Performance Comparison

| Execution Mode | Model Size | Hardware | Time to First Token | Total Generation Time |
|---|---|---|---|---|
| **OpenRouter Cloud Fast-Path** | 70B / 72B | Cloud H100 | **~0.4 seconds** | **~2.8 seconds** |
| **AirLLM Local Engine** | 70B | CPU / Low VRAM | ~45 seconds | Layer-wise disk swap |

---

## 👤 Author & Maintainer

**Pradeep Thallapelly**  
*Senior BI Developer · Data Engineer · AI Technical Lead*  
- 💼 **LinkedIn**: [linkedin.com/in/pradeep-thallapelly-890b17312](https://linkedin.com/in/pradeep-thallapelly-890b17312)  
- 📧 **Email**: [pradeep.thallapelly369@outlook.com](mailto:pradeep.thallapelly369@outlook.com)  
- 🐙 **GitHub**: [@depradeep64](https://github.com/depradeep64)
