# How to Run This Project (Complete Step-by-Step Guide)

This guide explains **exact steps** to start, use, verify, and stop the **AI-Based Customer Feedback & Review Intelligence Platform**, plus **what happens behind the scenes** when each piece runs.

---

## 1. Understand the 5 Moving Parts (Why There Are Multiple Terminals)

Think of this platform like a restaurant:

| Service | Port | Analogy | What It Actually Does |
| :--- | :--- | :--- | :--- |
| **1. PostgreSQL (`docker`)** | `5432` | **Storehouse / Ledger** | Stores users, companies, products, uploaded CSV rows, sentiment scores, clusters, and summaries permanently. |
| **2. Redis (`docker`)** | `6379` | **Order Slip Counter** | Holds background AI jobs (`job_id`) in a fast queue when you click **"Run AI Analysis"**. |
| **3. FastAPI Backend (`uvicorn`)** | `8000` | **Waiter / Manager** | Receives requests from the browser (login, upload CSV, download PDF), checks permissions, and talks to Postgres/Redis. |
| **4. Celery Worker (`celery`)** | *(background)* | **AI Kitchen Chef** | Picks up AI jobs from Redis, runs **DistilBERT + MiniLM + HDBSCAN + Gemini**, and saves results into PostgreSQL. |
| **5. React Frontend (`vite`)** | `5173` | **Dining Area / Screen** | The web interface you open in Chrome/Edge (`http://localhost:5173`). |

> **Rule of Thumb:** All 5 services must be running for full live features (Login, CSV Upload, AI Analysis Progress Bar, Charts, PDF Export).

---

## 2. Quick Start (Everyday Run on This Computer)

### Step 1: Start Docker Desktop + Database & Queue
1. Make sure **Docker Desktop** is open and its engine icon is running.
2. Open PowerShell in `c:\Users\Vivek\OneDrive\Desktop\yash_pr` and run:
   ```powershell
   docker compose up -d postgres redis --wait
   ```
   Verify both show **`Up (healthy)`**:
   ```powershell
   docker compose ps
   ```

*(First-time only — already done on this machine:)*
```powershell
E:\Miniconda3\envs\ai_feedback\python.exe backend\seed_demo.py
```

---

### Step 2: Start FastAPI Backend (Terminal 1)
Open **Terminal 1** in `c:\Users\Vivek\OneDrive\Desktop\yash_pr`:
```powershell
conda activate ai_feedback
cd backend
$env:PYTHONPATH="..;."
uvicorn app.main:app --reload --port 8000
```
* **Verify it works:** Open `http://localhost:8000/health` in your browser — you should see `{"status":"ok",...}`.
* **API Documentation:** Open `http://localhost:8000/docs`.

---

### Step 3: Start Celery AI Worker (Terminal 2)
Open **Terminal 2** in `c:\Users\Vivek\OneDrive\Desktop\yash_pr`:
```powershell
conda activate ai_feedback
$env:PYTHONPATH=".;backend"
celery -A workers.celery_app:celery_app worker --loglevel=info --pool=solo
```
* **Verify it works:** You should see `[tasks] . workers.tasks.analyze_product_reviews_task` and `celery@... ready.`
* *(Why `--pool=solo`? Windows does not support Linux `fork`, so `--pool=solo` is mandatory on Windows.)*

---

### Step 4: Start React Frontend (Terminal 3)
Open **Terminal 3** in `c:\Users\Vivek\OneDrive\Desktop\yash_pr`:
```powershell
cd frontend
npm run dev
```
* **Open App:** Go to **`http://localhost:5173`** in your browser!

---

## 3. What to Click Inside the App (Complete Live Demo Flow)

### A. Company Flow (Upload Reviews + Run AI + Export Reports)
1. Go to `http://localhost:5173/login`
2. Sign in as Demo Company:
   - **Email:** `company@demo.com`
   - **Password:** `Demo@123`
3. Click **Company Panel** -> click **Analytics & Upload** on `Samsung Galaxy S25` (or click **Add Product** to create a new one).
4. Under **Upload Customer Feedback**, choose:
   - `ai_engine/datasets/sample_reviews_100.csv` (fast 100-row test), OR
   - `ai_engine/datasets/sample_reviews_1000.csv`, OR
   - `ai_engine/datasets/sample_reviews_6000.csv`
   and click **Upload File**.
5. Check the green **Validation Summary** (Total Rows, Valid Reviews, Exact Duplicates, Invalid Excluded).
6. Click **Run AI Analysis** -> watch the live progress bar move from `0%` to `100%`.
7. Explore:
   - **Pie Chart** (Positive / Negative / Neutral %) & **Aspect Bar Chart** (Battery, Camera, Display, Heating, etc.)
   - **8 Tabs:** `All`, `Positive`, `Negative`, `Neutral`, `Duplicate`, `AI Grouped`, `Product Insights`, `Download Report`
   - **Keyword & Topic Filters**
   - **Download CSV Report** & **Download PDF Executive Report**

### B. Customer Flow (Search + Read Report + Compare + Request Product)
1. Log out (or open an incognito window) and sign in as Demo Customer:
   - **Email:** `customer@demo.com`
   - **Password:** `Demo@123`
2. Search `"Samsung"` or `"HP"` on the **Explore Products** page.
3. Click **View AI Report** -> notice the **AI-Generated Summary** box is clearly separated from **Original Customer Reviews**.
4. Click **+ Compare** on 2 products -> click **Compare Selected (2)** to see side-by-side comparison.
5. Click **Missing Product? Request It** to submit a new product request.

### C. Admin Flow (Moderation & Approvals)
1. Sign in as Admin:
   - **Email:** `admin@feedbackai.com`
   - **Password:** `Admin@123`
2. Open **Admin Panel**:
   - View platform totals (`Users`, `Companies`, `Products`, `Reviews`, `Pending Requests`)
   - **Users & Companies tab:** Activate / Suspend accounts
   - **Products tab:** Hide / Activate products
   - **Customer Product Requests tab:** Click **Approve & Add** (creates the product in catalog) or **Reject**.

---

## 4. Alternative: One-Command Run on Friend's Laptop (100% Docker)

If your friend does NOT want to install Conda, Python, or Node.js:
```powershell
# In project root (with Docker Desktop running and .env created from .env.example)
docker compose --profile full up --build
```
Seed demo accounts once containers are up:
```powershell
docker exec -it ai_feedback_backend python /app/backend/seed_demo.py
```
Then open `http://localhost:5173`.

---

## 5. How to Stop the Project Cleanly

1. Press `Ctrl + C` in **Terminal 1** (Backend), **Terminal 2** (Celery), and **Terminal 3** (Frontend).
2. To stop PostgreSQL and Redis containers (while **keeping** your database data safe):
   ```powershell
   docker compose stop
   ```
   *(Next time, `docker compose start` or `docker compose up -d postgres redis --wait` brings all your saved data right back!)*
