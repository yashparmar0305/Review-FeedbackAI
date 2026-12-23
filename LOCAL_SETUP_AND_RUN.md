# Local Computer Setup & Run Guide (A-to-Z)

This guide covers **two ways** to run the project locally:
- **Method A (Hybrid Mode — Best for This Laptop with RTX 3050 GPU):** PostgreSQL & Redis run in Docker; Backend, Celery Worker, and Frontend run natively so your **NVIDIA RTX 3050 GPU** is used directly.
- **Method B (100% Docker Mode — Best for Friend's Laptop):** One command starts PostgreSQL, Redis, Backend, Celery Worker, and Frontend with zero Python/Node installation required.

---

## Prerequisites Checklist

### For Method A (Your Laptop / Dev Machine)
- **Miniconda / Python 3.11** (already configured in Conda environment `ai_feedback` at `E:\Miniconda3\envs\ai_feedback`)
- **Node.js v20+** and **npm** (verified `v20.18.1`)
- **Docker Desktop** (verified `29.x`) — must be open and running
- *(Optional)* Free **Google Gemini API Key** from [Google AI Studio](https://aistudio.google.com/apikey)

### For Method B (Friend's Laptop / Fresh Machine)
- **Docker Desktop** (only prerequisite!)

---

## Step 1: Configure `.env` (One-Time)

1. Make sure `.env` exists in the project root (copy from `.env.example` if setting up on a fresh machine):
   ```powershell
   Copy-Item .env.example .env
   ```
2. *(Optional but recommended for Gemini LLM summaries)* Open `.env` and paste your free key:
   ```env
   LLM_PROVIDER=gemini
   GEMINI_API_KEY=AIza...your_key_here
   GEMINI_MODEL=gemini-2.5-flash
   ```
   > **Note:** Even if `GEMINI_API_KEY` is left empty, the system automatically uses its built-in **grounded deterministic fallback**, so demos never fail!
3. **Windows Disk-Space Tip:** In `.env`, `HF_HOME=E:/hf_cache`, `TORCH_HOME=E:/torch_cache`, and `HF_HUB_DISABLE_XET=1` keep Hugging Face caches off `C:` drive and prevent Hub download stalls. On a friend's laptop without an `E:` drive, remove or change `HF_HOME` to any drive with ~2 GB free space.

---

## Method A: Running Locally (Hybrid Mode with RTX 3050 GPU)

### Step 1: Start Docker Desktop + PostgreSQL & Redis
Open **Docker Desktop** and wait until the engine icon shows running, then run in PowerShell from the project root (`yash_pr/`):
```powershell
docker compose up -d postgres redis --wait
docker compose ps
```
You should see both `ai_feedback_postgres` (`5432`) and `ai_feedback_redis` (`6379`) as **`Up (healthy)`**.

### Step 2: (If Setting Up a Fresh Python Environment) Install Dependencies
*(Already completed on this laptop in `ai_feedback` with `torch-2.6.0+cu124`!)*  
On a fresh Windows machine with Conda:
```powershell
conda create -n ai_feedback python=3.11 -y
conda activate ai_feedback
pip install torch==2.6.0+cu124 --index-url https://download.pytorch.org/whl/cu124
pip install -r backend/requirements.txt
```
*(If the machine has no NVIDIA GPU, replace the torch line with `pip install torch --index-url https://download.pytorch.org/whl/cpu`.)*

### Step 3: Seed Demo Accounts & Sample Datasets (Optional First-Time Setup)
```powershell
conda activate ai_feedback
python ai_engine/datasets/generate_datasets.py
python backend/seed_demo.py
```
This creates:
- `ai_engine/datasets/sample_reviews_100.csv`, `sample_reviews_1000.csv`, `sample_reviews_6000.csv`
- Demo accounts & 2 sample products (`Samsung Galaxy S25`, `HP Pavilion 15`) in PostgreSQL.

### Step 4: Start the 3 Application Terminals

Open **3 separate PowerShell terminals** inside `c:\Users\Vivek\OneDrive\Desktop\yash_pr`:

**Terminal 1 — FastAPI Backend Server (Port 8000):**
```powershell
conda activate ai_feedback
cd backend
$env:PYTHONPATH="..;."
uvicorn app.main:app --reload --port 8000
```
- API Health Check: `http://localhost:8000/health`
- Interactive Swagger Docs: `http://localhost:8000/docs`

**Terminal 2 — Celery Background AI Worker:**
```powershell
conda activate ai_feedback
$env:PYTHONPATH=".;backend"
celery -A workers.celery_app:celery_app worker --loglevel=info --pool=solo
```
> **Important on Windows:** Always include `--pool=solo`; Celery's default prefork pool does not support Windows.

**Terminal 3 — React Frontend (Port 5173):**
```powershell
cd frontend
npm install   # only needed the first time
npm run dev
```
- Open in browser: **`http://localhost:5173`**

---

## Method B: Running Everything in Docker (Friend's Laptop / Zero Local Setup)

To share the project with a teammate or run on any fresh machine with only Docker Desktop installed:

1. Copy the entire `yash_pr` folder (excluding `frontend/node_modules`, `.venv`, and `__pycache__` if zipping).
2. Create `.env` from `.env.example` (remove `E:/hf_cache` if no `E:` drive exists; Docker uses named volume `hf_cache` automatically).
3. Run one command from the project root:
   ```powershell
   docker compose --profile full up --build
   ```
4. Once containers are running, optionally seed demo data in another terminal:
   ```powershell
   docker exec -it ai_feedback_backend python /app/backend/seed_demo.py
   ```
5. Open:
   - Frontend: `http://localhost:5173`
   - Backend API Docs: `http://localhost:8000/docs`

To stop all containers cleanly:
```powershell
docker compose --profile full down
```
*(Add `-v` only if you want to wipe database volumes.)*

---

## Live Demo Walkthrough (For College Presentation / Viva)

### Demo Credentials
| Role | Email | Password |
| :--- | :--- | :--- |
| **Company** | `company@demo.com` | `Demo@123` |
| **Customer** | `customer@demo.com` | `Demo@123` |
| **Admin** | `admin@feedbackai.com` | `Admin@123` |

### Step-by-Step Presentation Flow
1. **Company Panel (`company@demo.com`):**
   - Click **Company Panel** -> open **Samsung Galaxy S25** -> **Analytics & Upload**.
   - Upload `ai_engine/datasets/sample_reviews_1000.csv` (or `sample_reviews_6000.csv`).
   - Show the **Upload Validation Summary** (Valid rows vs Exact Duplicates vs Invalid rows excluded).
   - Click **Run AI Analysis** -> watch the live progress bar (`Queued` -> `Sentiment & Aspect` -> `Embeddings & Clusters` -> `Grounded LLM Summary` -> `Complete`).
   - Walk through the **Pie & Aspect Bar Charts**, the **8 tabs** (`All`, `Positive`, `Negative`, `Neutral`, `Duplicate`, `AI Grouped`, `Product Insights`, `Download Report`), and download both **CSV** and **PDF** reports.
2. **Customer Panel (`customer@demo.com`):**
   - Search `"Samsung"` or `"Pixel"` -> open **View AI Report**.
   - Show that the **AI-Generated Summary** is clearly separated from **Original Customer Reviews**.
   - Open **Compare** and search for two mobile phones to show their side-by-side comparison.
   - Submit a **Missing Product Request** (e.g., `"Pixel 10 Pro"`).
3. **Admin Panel (`admin@feedbackai.com`):**
   - Open **Admin Panel** -> show platform stats, User/Company suspension controls, Product visibility toggle, and approve the Customer's **Product Request**.

---

## Running DistilBERT Training, Evaluation & Automated Tests

```powershell
conda activate ai_feedback

# 1. Fine-tune DistilBERT (uses RTX 3050 GPU automatically if available)
python ai_engine/training/train_distilbert.py --epochs 6

# 2. Evaluate unseen test split -> writes evaluation_report.json & evaluation_report.md
python ai_engine/evaluation/evaluate_model.py

# 3. Run full automated API + AI pipeline test suite
python backend/tests/test_end_to_end.py
```

---

## Troubleshooting Common Local Errors

| Issue | Cause | Fix |
| :--- | :--- | :--- |
| `open //./pipe/dockerDesktopLinuxEngine: The system cannot find the file specified` | Docker Desktop is closed or still booting. | Open Docker Desktop, wait until engine status is green, then re-run `docker compose up -d postgres redis`. |
| `ModuleNotFoundError: No module named 'app'` or `'ai_engine'` | Missing `PYTHONPATH`. | Ensure `$env:PYTHONPATH="..;."` inside `backend/`, or `$env:PYTHONPATH=".;backend"` from root. |
| Celery worker errors on Windows (`billiard` / `fork`) | Windows does not support POSIX `fork`. | Always run Celery with `--pool=solo`. |
| Port `8000`, `5173`, `5432`, or `6379` already in use | Previous process still running. | Stop the old terminal/container (`docker compose down`) or change the host port mapping. |
| `No space left on device` during `pip install` or model download | `C:` drive full. | Set `$env:TEMP="E:\pip_tmp"`, `$env:HF_HOME="E:\hf_cache"`, and pass `--no-cache-dir` to `pip`. |
