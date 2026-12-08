# AI-Based Customer Feedback & Review Intelligence Platform

An end-to-end AI, NLP, LLM, and Full-Stack Web Application that analyzes large volumes of customer reviews to deliver actionable product intelligence for **Companies**, unbiased review reports for **Customers**, and moderation tools for **Admins**.

## Live Deployment

- **Frontend:** [https://review-feedback-ai-five.vercel.app](https://review-feedback-ai-five.vercel.app)
- **Backend API (Render):** [https://reviewiq-api-loqd.onrender.com](https://reviewiq-api-loqd.onrender.com) — live; `/health` returns HTTP 200; health check: [/health](https://reviewiq-api-loqd.onrender.com/health)
- **AI engine:** Included in the Render backend service image and used by the API/worker.

---

## Key Features

- **Company Panel:** Register/Login, add products (with images/links), upload CSV/XLSX/XLS review files, automatic row validation & exact duplicate detection, async AI processing pipeline, Recharts sentiment & aspect analytics, 8-tab review explorer (`All`, `Positive`, `Negative`, `Neutral`, `Duplicate`, `AI Grouped`, `Product Insights`, `Download Report`), CSV & PDF report exports.
- **Customer Panel:** Search products by name, brand, category, or URL; inspect sentiment percentages, pros/cons, separated AI summaries & verified original reviews; save favourites; compare 2–3 products side-by-side; submit missing product requests.
- **Admin Panel:** Platform stats, user/company activation/suspension, product visibility moderation, and customer product-request approval queue.
- **Hybrid AI/ML Engine (`ai_engine/`):**
  - **Preprocessing:** Whitespace normalization while strictly preserving negation words (`not`, `never`, `no`).
  - **3-Class Sentiment & Aspect Analysis:** Transformer sentiment (`Positive`, `Negative`, `Neutral` + confidence) + clause-level Aspect Extraction (`Battery`, `Camera`, `Display`, `Performance`, `Price`, `Design`, `Charging`, `Heating`, etc.) with mixed-review detection.
  - **Embeddings & Semantic Clustering:** `SentenceTransformer (all-MiniLM-L6-v2)` + Cosine Similarity + `HDBSCAN`, with opposite-polarity protection so *"Battery is excellent"* and *"Battery is not excellent"* never merge.
  - **Grounded LLM Layer:** Google Gemini (`gemini-2.5-flash`) structured summaries & recommendations strictly grounded in verified DB metrics (with OpenAI option and deterministic offline fallback).
  - **Training & Evaluation Pipeline:** `distilbert-base-uncased` fine-tuning script + `Accuracy`, `Precision`, `Recall`, `F1 Score` per-class evaluator.

---

## Setup Guide (Option A: Hybrid Local Dev with GPU + Docker Infra)

### 1. Configure Environment Variables
Copy `.env.example` to `.env` and add your free Google Gemini API key from [Google AI Studio](https://aistudio.google.com/apikey):

```env
LLM_PROVIDER=gemini
GEMINI_API_KEY=your_gemini_api_key_here
```

*(If `GEMINI_API_KEY` is left empty, the system automatically uses the deterministic grounded fallback so the app still runs cleanly.)*

For live online phone/laptop search and available product reviews, create a SerpApi account and put its key in the local `.env` file. Do not commit that key:

```env
SERPAPI_API_KEY=your_serpapi_key_here
GOOGLE_SHOPPING_COUNTRY=in
GOOGLE_SHOPPING_LANGUAGE=en
```

The customer search page uses the selected two-letter country market and opens online product details, ratings, and review excerpts. Coverage depends on the product and market; this is a live search catalog, not a complete worldwide download. The free SerpApi plan has a monthly search limit.

### 2. Start PostgreSQL & Redis via Docker
Make sure Docker Desktop is running, then start PostgreSQL 16 and Redis 7:

```powershell
docker compose up -d postgres redis
```

### 3. Python 3.11 Environment & Backend / Worker (Supports RTX 3050 CUDA & CPU fallback)
```powershell
conda activate ai_feedback
# Run FastAPI backend (Terminal 1)
cd backend
$env:PYTHONPATH="..;."
uvicorn app.main:app --reload --port 8000

# Run Celery worker (Terminal 2)
celery -A workers.celery_app:celery_app worker --loglevel=info --pool=solo
```
*(Note: `--pool=solo` is recommended for Celery on Windows. PyTorch CUDA `2.6.0+cu124` is installed in `ai_feedback` for RTX 3050 GPU acceleration, and the AI engine automatically falls back to CPU on laptops without an NVIDIA GPU.)*

### 4. Frontend (Terminal 3)
```powershell
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173`.

---

## Portable Setup for Another Laptop (100% Docker Mode)

To run the entire stack (PostgreSQL + Redis + Backend + Celery Worker + React Nginx Frontend) on any laptop with only Docker installed:

```bash
cp .env.example .env
# Add GEMINI_API_KEY in .env (optional)
docker compose --profile full up --build
```

Open `http://localhost:5173` (Frontend) and `http://localhost:8000/docs` (FastAPI Swagger).

---

## Demo Data, Sample CSVs & DistilBERT Training

1. **Generate 100 / 1,000 / 6,000 Sample Review CSVs:**
   ```powershell
   python ai_engine/datasets/generate_datasets.py
   ```
2. **Seed Demo Company, Products, and Sample Analyzed Data:**
   ```powershell
   python backend/seed_demo.py
   ```
3. **Fine-Tune DistilBERT & Generate Evaluation Report:**
   ```powershell
   python ai_engine/training/train_distilbert.py --epochs 4
   python ai_engine/evaluation/evaluate_model.py
   ```
   Reports are saved to `ai_engine/evaluation/evaluation_report.json` and `evaluation_report.md`.

---

## Default Credentials (After First Boot / Seed)
- **Admin:** `admin@feedbackai.com` / `Admin@123`
- **Demo Company (if `seed_demo.py` is run):** `company@demo.com` / `Demo@123`
- **Demo Customer (if `seed_demo.py` is run):** `customer@demo.com` / `Demo@123`
