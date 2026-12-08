# Software, Tools, Models & API Requirements (What You Need & Where to Get It)

This file lists **every single software, runtime, library, AI model, dataset, and API key** needed for the **AI-Based Customer Feedback & Review Intelligence Platform**, **why** it is needed, and **exact links/commands** to obtain it.

---

## 1. Core System Software (Manual Installation on Laptop)

| Software | Version Recommended | Free? | Why Needed | Where to Download (Official Link) |
| :--- | :--- | :--- | :--- | :--- |
| **Miniconda (or Anaconda)** | Python 3.11 support | Free | Creates an isolated `Python 3.11` environment (`ai_feedback`) without breaking system Python or Windows packages. | https://docs.conda.io/en/latest/miniconda.html |
| **Node.js (LTS) + npm** | v20.x LTS or higher | Free | Runs the Vite React development server and builds the frontend (`npm install`, `npm run dev`, `npm run build`). | https://nodejs.org/en/download |
| **Docker Desktop** | Latest (Engine 24+) | Free (Personal/Edu) | Runs **PostgreSQL 16** and **Redis 7** cleanly on Windows without manual DB installation, and makes the project portable for your friend's laptop. | https://www.docker.com/products/docker-desktop/ |
| **Git** *(optional)* | Latest | Free | Version control / cloning the repository onto another computer. | https://git-scm.com/downloads |
| **NVIDIA GPU Driver + CUDA** *(optional)* | CUDA 12.x capable driver | Free | Enables RTX GPU acceleration for PyTorch & DistilBERT training. Without an NVIDIA GPU, the app runs on CPU automatically. | https://www.nvidia.com/Download/index.aspx |

> **Shortcut for Friend's Laptop:** If running via `docker compose --profile full up --build`, your friend **only needs Docker Desktop** (no Miniconda or Node.js required).

---

## 2. Cloud API Keys (Free Tier)

| Service | Env Variable | Free? | Why Needed | Where to Get It (Step-by-Step) |
| :--- | :--- | :--- | :--- | :--- |
| **Google Gemini API (`gemini-2.5-flash`)** | `GEMINI_API_KEY` | Free tier (no credit card required for AI Studio free tier) | Generates grounded natural-language product summaries and actionable improvement recommendations from analyzed clusters. | 1. Visit https://aistudio.google.com/apikey<br>2. Sign in with your Google Account<br>3. Click **Create API key**<br>4. Paste into root `.env` as `GEMINI_API_KEY=...` |
| **OpenAI API** *(Optional Alternative)* | `OPENAI_API_KEY` | Paid (pay-as-you-go) | Optional alternative if you set `LLM_PROVIDER=openai` in `.env` (per the original project guide). | https://platform.openai.com/api-keys |
| **Offline Grounded Fallback** | `LLM_PROVIDER=fallback` | Built-in / Free | Backup engine inside `ai_engine/summarization/llm_client.py` if no API key is set or internet fails during live demo. | Already included in project code |

---

## 3. Infrastructure Services (Auto-Downloaded by Docker)

You do **NOT** need to manually install PostgreSQL or Redis installers from websites — `docker-compose.yml` pulls them automatically:

| Container Image | Port | Purpose | Source |
| :--- | :--- | :--- | :--- |
| **`postgres:16-alpine`** | `5432` | Relational database storing all 14 tables (`users`, `products`, `reviews`, `sentiment_results`, `feedback_groups`, etc.). | Docker Hub (automatic via `docker compose up -d postgres`) |
| **`redis:7-alpine`** | `6379` | Message broker & result backend for Celery async AI jobs. | Docker Hub (automatic via `docker compose up -d redis`) |

---

## 4. Python Libraries (`backend/requirements.txt` + PyTorch)

Installed inside the `ai_feedback` Python 3.11 Conda environment (`pip install -r backend/requirements.txt`):

### A. Deep Learning & AI/NLP Stack (From PyPI / PyTorch Index)
| Package | Purpose | Source / Install Command |
| :--- | :--- | :--- |
| **`torch` (PyTorch CUDA 12.4 or CPU)** | Runs neural network inference & DistilBERT fine-tuning on RTX 3050 GPU (or CPU). | GPU: `pip install torch==2.6.0+cu124 --index-url https://download.pytorch.org/whl/cu124`<br>CPU: `pip install torch --index-url https://download.pytorch.org/whl/cpu` |
| **`transformers`** | Loads Hugging Face DistilBERT tokenizer, classifier, and `Trainer` API. | PyPI (`pip`) |
| **`sentence-transformers`** | Generates dense semantic vector embeddings (`all-MiniLM-L6-v2`). | PyPI (`pip`) |
| **`datasets` & `accelerate`** | Dataset handling and accelerated PyTorch training loop for DistilBERT. | PyPI (`pip`) |
| **`scikit-learn`** | Train/val/test stratified split, Accuracy, Precision, Recall, F1 Score, Confusion Matrix. | PyPI (`pip`) |
| **`hdbscan`** | Density-based clustering for grouping semantically similar reviews. | PyPI (`pip`) |
| **`google-genai`** | Official Google Gemini API Python SDK. | PyPI (`pip`) |
| **`openai`** | Optional OpenAI API Python SDK. | PyPI (`pip`) |

### B. Backend, Database, Queue & Export Stack
| Package | Purpose | Source |
| :--- | :--- | :--- |
| **`fastapi` & `uvicorn[standard]`** | High-speed REST API framework and ASGI web server. | PyPI (`pip`) |
| **`sqlalchemy` & `psycopg2-binary`** | ORM models and PostgreSQL database driver. | PyPI (`pip`) |
| **`celery` & `redis`** | Background task queue for processing thousands of reviews asynchronously. | PyPI (`pip`) |
| **`passlib[bcrypt]`, `bcrypt==4.0.1`, `python-jose[cryptography]`** | Password hashing and JWT authentication tokens. | PyPI (`pip`) |
| **`pydantic`, `pydantic-settings`, `email-validator`, `python-multipart`, `python-dotenv`** | Schema validation, `.env` loading, and multipart file upload handling. | PyPI (`pip`) |
| **`pandas`, `numpy`, `openpyxl`, `xlrd`** | Parsing `.csv`, `.xlsx`, and `.xls` feedback uploads. | PyPI (`pip`) |
| **`reportlab`** | Generating downloadable PDF executive intelligence reports. | PyPI (`pip`) |

---

## 5. Frontend JavaScript Packages (`frontend/package.json`)

Auto-installed via `npm install` inside `frontend/` from the npm registry (`npmjs.com`):

| Package | Purpose |
| :--- | :--- |
| **`react` & `react-dom` (v18)** | Core UI component library. |
| **`react-router-dom` (v6)** | Client-side routing across Company, Customer, Admin, and Auth pages. |
| **`axios`** | HTTP client with automatic JWT Bearer token attachment. |
| **`recharts`** | Interactive Pie Charts and Aspect Bar Charts in the Company Dashboard. |
| **`lucide-react`** | Clean SVG icon library for buttons, badges, and navigation. |
| **`tailwindcss`, `postcss`, `autoprefixer`** | Utility-first responsive CSS styling. |
| **`vite` & `@vitejs/plugin-react`** | Fast local dev server (`5173`) and optimized production bundler (`dist/`). |

---

## 6. Pretrained AI Models (Auto-Downloaded from Hugging Face Hub)

You do **not** need to download these manually in a browser — Python downloads and caches them automatically on first use (configured via `HF_HOME` in `.env`):

| Model Name | Size (Approx.) | Role in Project | Source URL |
| :--- | :--- | :--- | :--- |
| **`distilbert-base-uncased`** | ~268 MB | Base transformer model fine-tuned into our 3-class sentiment classifier (`ai_engine/saved_models/distilbert_sentiment/`). | https://huggingface.co/distilbert/distilbert-base-uncased |
| **`sentence-transformers/all-MiniLM-L6-v2`** | ~90 MB | Converts reviews into 384-dimensional embeddings for semantic duplicate grouping & cosine similarity. | https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2 |
| **`lxyuan/distilbert-base-multilingual-cased-sentiments-student`** *(optional fallback)* | ~500 MB | Pretrained 3-class sentiment model used automatically only if local fine-tuned weights are deleted. | https://huggingface.co/lxyuan/distilbert-base-multilingual-cased-sentiments-student |

---

## 7. Datasets (Included + Optional Public Datasets)

| Dataset | Location / Source | Purpose |
| :--- | :--- | :--- |
| **Sample Upload CSVs (`100`, `1,000`, `6,000` rows)** | Included at `ai_engine/datasets/sample_reviews_*.csv` (generated by `generate_datasets.py`) | Ready-to-upload test datasets with duplicates, negations, mixed reviews, and invalid rows. |
| **3-Class Sentiment Training CSV (`324` rows)** | Included at `ai_engine/datasets/labeled_sentiment_train.csv` | Trains & evaluates DistilBERT (`train_distilbert.py` / `evaluate_model.py`). |
| **Real-World Public Datasets** *(Optional)* | Kaggle / Hugging Face Datasets (e.g., Amazon Reviews, Flipkart Reviews, Sentiment140) | Pass via `--dataset your_reviews.csv` to fine-tune DistilBERT on larger real-world corpora. |

---

## 8. Hardware & Disk Space Summary

| Resource | Minimum (CPU Mode) | Recommended (This Laptop / GPU Mode) |
| :--- | :--- | :--- |
| **RAM** | 8 GB | 16 GB |
| **GPU** | None (CPU fallback automatic) | NVIDIA GPU with 4+ GB VRAM (verified on **RTX 3050 Laptop GPU 4 GB**) |
| **Free Disk Space** | ~4 GB (CPU PyTorch + models + Docker images) | ~8–10 GB (PyTorch CUDA `2.4 GB` wheel + `~4 GB` unpacked + Docker images + HF cache) |
| **OS** | Windows 10/11, macOS, or Linux | Windows 11 (verified) or Ubuntu 22.04/24.04 |
