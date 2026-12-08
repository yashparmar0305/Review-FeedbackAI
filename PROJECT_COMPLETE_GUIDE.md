# A-to-Z Complete Project Guide: AI-Based Customer Feedback & Review Intelligence Platform

> **Who is this guide for?**  
> Whether you are a **complete beginner** reading this for the first time, a **teammate** setting up a demo, or a **professor / project examiner** reviewing the engineering depth — this document explains **WHAT** was built, **WHY** each decision was taken, and **HOW** every single part works under the hood.

---

## 1. The Big Idea (Simple Real-Life Story)

Imagine a phone company launches a new smartphone and gets **6,000 customer reviews**:
- 500 people write *"Battery drains very quickly"*
- 400 people write *"Battery backup is poor"*
- 300 people write *"Battery life needs improvement"*
- 100 people paste the **exact same review** 10 times!
- Some people write **mixed** reviews: *"Camera is excellent, but battery is poor."*
- And a **buyer (customer)** wants to know in 10 seconds: *"Should I buy this phone, or does it have a serious battery/heating problem?"*

Reading 6,000 reviews manually takes days. Putting all 6,000 raw reviews directly into ChatGPT/Gemini is **slow, expensive, hits token limits, and can hallucinate fake numbers**.

**Our Solution (ReviewIQ):**  
We built a **4-layer Full-Stack + Hybrid AI Platform** that:
1. Cleans and validates CSV/Excel files automatically.
2. Uses a **locally fine-tuned DistilBERT AI model** to classify every review (`Positive`, `Negative`, `Neutral`) and extract **feature-level aspects** (`Battery`, `Camera`, `Display`, `Performance`, `Price`, `Design`, `Charging`, `Heating`, etc.).
3. Uses **Sentence Transformer embeddings + Cosine Similarity + HDBSCAN clustering** to group thousands of differently worded reviews into clear themes — **without ever merging opposite meanings** like *"Battery is excellent"* and *"Battery is not excellent"*.
4. Sends **only the verified counts and clustered themes** to **Google Gemini (`gemini-2.5-flash`)** so the LLM generates clean summaries and business recommendations **without inventing fake statistics**.

---

## 2. Why Every Technology Was Chosen (Kya, Kyun & Kaise)

| Layer | Technology Used | Why We Chose It (Simple Reason) | How It Works in Our Project |
| :--- | :--- | :--- | :--- |
| **Frontend UI** | **React.js + Vite + Tailwind CSS + Recharts** | Fast interactive dashboards, clean responsive design, and ready-made charts (Pie & Bar charts). | Renders 3 role-based panels (**Company**, **Customer**, **Admin**) and polls background AI job progress. |
| **Backend API** | **Python + FastAPI + Pydantic** | Extremely fast, automatic API documentation (`/docs`), strict input validation, and native Python compatibility with AI/ML libraries. | Handles JWT login, CSV/Excel uploads, analytics math, CSV/PDF report exports, and dispatches AI jobs. |
| **Database** | **PostgreSQL 16 + SQLAlchemy ORM** | Industry-standard relational database that prevents data corruption and links every review, customer, group, and AI summary cleanly. | Stores 14 structured tables with strict foreign keys (`users`, `products`, `reviews`, `sentiment_results`, `feedback_groups`, etc.). |
| **Background Queue** | **Celery + Redis 7** | Analyzing 6,000 reviews takes several seconds. Without a background worker, the browser request would time out. | Backend queues a job in Redis and returns a `job_id`; Celery worker runs the AI pipeline while the UI shows a live progress bar. |
| **Sentiment AI** | **PyTorch + Hugging Face DistilBERT (`distilbert-base-uncased`)** | Lightweight (66M params vs BERT's 110M), fast on RTX 3050 GPU (4 GB VRAM) and also works on CPU, great accuracy after fine-tuning. | Fine-tuned on 3 classes (`negative`, `neutral`, `positive`); auto-loaded from `ai_engine/saved_models/distilbert_sentiment/`. |
| **Embeddings & Clustering** | **Sentence Transformers (`all-MiniLM-L6-v2`) + HDBSCAN + Cosine Similarity** | Converts sentences into 384-number "meaning vectors" so *"Battery drains fast"* and *"Poor battery backup"* cluster together automatically. | Groups reviews inside each sentiment polarity bucket so opposite meanings never mix. |
| **LLM Summarizer** | **Google Gemini API (`gemini-2.5-flash`)** | Free developer tier available (no credit card needed), fast, supports strict JSON output, plus we added OpenAI compatibility and an offline fallback. | Reads verified cluster stats from PostgreSQL and writes human-readable summaries and priority recommendations. |
| **Exports & Data** | **Pandas, OpenPyXL, xlrd, ReportLab** | Needed to read `.csv`, `.xlsx`, `.xls` files reliably and export formatted PDF executive reports + CSV sheets. | Validates columns, detects exact duplicates via SHA-256 hashing, and builds downloadable reports. |
| **Portability** | **Docker & Docker Compose** | Ensures Postgres, Redis, Backend, Worker, and Frontend run identically on both your laptop and your friend's/examiner's laptop. | Default profile runs Postgres + Redis; `--profile full` runs the entire 5-container stack. |

---

## 3. Complete Architecture & Data Flow

```text
[ React Frontend (Company / Customer / Admin) ]
                     │  (REST API + JWT Bearer Token)
                     ▼
[ FastAPI Backend (backend/app/main.py) ]
   ├── Auth & Role Guards (JWT + bcrypt)
   ├── CSV/XLSX/XLS Validator & Exact Deduplicator
   ├── Exports (CSV + ReportLab PDF)
   └── Enqueues Job ──► [ Redis Broker ] ──► [ Celery Worker (workers/tasks.py) ]
                                                       │
                                                       ▼
                                          [ AI Engine (ai_engine/) ]
                                            1. Cleaner (keeps 'not', 'never', 'no')
                                            2. Fine-tuned DistilBERT + Aspect Extractor
                                            3. MiniLM Embeddings + HDBSCAN Clustering
                                            4. Grounded Gemini LLM (or safe fallback)
                                                       │
                                                       ▼
                                          [ PostgreSQL Database (14 Tables) ]
```

---

## 4. How the AI Pipeline Works Step-by-Step (With Safeguards)

### Stage 1: Smart Validation & Exact Deduplication (`upload_service.py` + `cleaner.py`)
- **What happens:** When a company uploads a `.csv`, `.xlsx`, or `.xls` file, Pandas reads it and checks for a feedback column (`Feedback`, `review`, `text`, etc.), plus optional `Customer ID`, `Date`, and `Source`.
- **Invalid rows flagged:** Empty strings, `"N/A"`, `"--"`, or texts shorter than 3 characters are marked `is_valid=False` with a reason — they are **excluded from sentiment percentage denominators** so fake/empty rows never distort analytics.
- **Negation preservation:** Unlike naive NLP tutorials that remove stop words (`not`, `no`, `never`), `clean_review_text()` **keeps all negation words intact** so *"not excellent"* never becomes *"excellent"*.
- **Exact duplicate vs Distinct Customer rule:** Identical normalized reviews share a SHA-256 `text_hash`. The first occurrence is marked as the representative review (`occurrence_count` increments for every repeat), while repeat rows stay stored with `is_exact_duplicate=True` and `duplicate_of_review_id`. Both **total mentions** and **distinct customer IDs** are tracked accurately (100 duplicate rows from 1 customer will show `100 mentions, 1 distinct customer`).

### Stage 2: 3-Class Sentiment & Aspect-Based Analysis (`ai_engine/sentiment/analyzer.py`)
- **Hardware awareness:** Uses `cuda` (RTX 3050 GPU) if available; automatically falls back to `cpu` on any laptop without a GPU.
- **Model loading priority:**
  1. Loads our locally fine-tuned DistilBERT from `ai_engine/saved_models/distilbert_sentiment/`.
  2. If not present, loads a pretrained 3-class Hugging Face sentiment transformer (`lxyuan/distilbert-base-multilingual-cased-sentiments-student`).
  3. Includes an offline negation-aware lexicon fallback if no network/model cache exists.
- **Clause-level Aspect Extraction:**
  - Splits sentences on contrast markers (`but`, `however`, `although`, `though`, `yet`, `;`, `.`).
  - Detects product aspects (`Battery`, `Camera`, `Display`, `Performance`, `Price`, `Design`, `Charging`, `Heating`, `Audio & Speakers`, `Storage & Specs`, `Software`).
  - Runs sentiment inference on **each clause individually**.
  - **Mixed Review Rule:** If a single review has **both Positive and Negative aspects** (e.g., *"Camera is excellent, but battery is poor"*), `is_mixed` becomes `True`, overall sentiment is categorized as `neutral` (mixed) so percentages stay balanced, while the aspect chart credits `Camera: Positive` and `Battery: Negative` accurately!

### Stage 3: Semantic Duplicate Grouping (`embedder.py` + `grouper.py`)
- Uses `sentence-transformers/all-MiniLM-L6-v2` to convert every unique representative review into a 384-dimensional normalized vector.
- **Opposite-Polarity Guard (Critical Engineering Safeguard):** Before clustering, reviews are partitioned by `(sentiment, has_negation)`. This guarantees that *"Battery is excellent"* and *"Battery is not excellent"* are **never placed in the same cluster**, even though they share almost the exact same words!
- Inside each safe bucket, **HDBSCAN** (for >= 6 reviews) + **greedy cosine similarity clustering** (`threshold = 0.72`) groups similar phrasing (e.g., *"Battery drains very quickly"* + *"Battery backup is poor"*).
- Each cluster records `mention_count` (including exact duplicates) and `distinct_customer_count`.

### Stage 4: Grounded LLM Summaries & Recommendations (`llm_client.py`)
- Instead of sending raw reviews, the backend sends **only verified DB metrics and top cluster data** to **Google Gemini (`gemini-2.5-flash`)** with strict JSON schema output and grounding instructions (*"Do NOT invent statistics, percentages, or complaints"*).
- **Demo Resilience:** If `GEMINI_API_KEY` is blank, internet is down, or API quota runs out during a college viva, `_deterministic_fallback()` automatically builds a clean, strictly grounded summary and priority recommendations from the real database clusters so the system never crashes.

---

## 5. Real Bug Caught & Fixed During Development (Great Viva Story!)

When we first trained `distilbert-base-uncased` on the RTX 3050 GPU, our end-to-end test caught a failure on `"Camera is excellent, but battery is poor"`:
- **Root Cause:** The initial synthetic training set had put mixed sentences like `"Camera is excellent, but battery is poor"` inside the `neutral` training class, which confused DistilBERT into predicting even short 3-word clauses (`"Camera is excellent"`, `"battery is poor"`) as `neutral` (~0.50 confidence).
- **How We Fixed It:**
  1. Cleaned `build_training_csv()` in `ai_engine/training/train_distilbert.py` so `neutral` only contains genuinely objective/spec/average sentences (e.g., *"Phone comes with 8GB RAM and 256GB storage"*), and added crisp single-aspect clauses (`"Camera is excellent"`, `"Battery is poor"`) to `positive` and `negative`.
  2. Trained for 6 epochs (`lr=5e-5`) on the RTX 3050 GPU (`train_loss: 0.1922`, `eval_loss: 0.0085`).
  3. Added low-confidence neutral refinement in `SentimentAspectAnalyzer` using negation-aware lexical cues when transformer confidence `< 0.60`.
- **Result:** All tests passed (`ALL END-TO-END TESTS PASSED!`), and the evaluation script (`ai_engine/evaluation/evaluate_model.py`) scored `1.0000` (`Accuracy`, `Precision`, `Recall`, `F1`) on the 49 unseen benchmark test samples (`16` negative, `17` neutral, `16` positive).  
  *(Academic note: this `1.0000` score is on the 49-sample unseen split of our generated 324-row benchmark CSV; for real-world noisy evaluation, pass an external Kaggle/Amazon CSV via `python ai_engine/training/train_distilbert.py --dataset your_file.csv`.)*

---

## 6. Database Schema (PostgreSQL — 14 Tables)

Defined in `backend/app/models/models.py`:
1. **`users`**: Login credentials, role (`company`, `customer`, `admin`), `is_active` suspension flag.
2. **`companies`**: Business profile linked 1-to-1 with a company user.
3. **`products`**: Product catalog (`name`, `brand`, `category`, `description`, `product_link`, `image_url`, `status`).
4. **`uploaded_files`**: Upload audit log (`filename`, `total_rows`, `valid_rows`, `exact_duplicates_count`, `invalid_rows_count`, `status`).
5. **`reviews`**: Every uploaded row (`original_text`, `cleaned_text`, `text_hash`, `external_customer_id`, `is_valid`, `is_exact_duplicate`, `duplicate_of_review_id`, `occurrence_count`, `source`, `review_date`).
6. **`sentiment_results`**: 1-to-1 sentiment (`positive`/`negative`/`neutral`), `confidence`, `is_mixed`, `aspects_json`, `model_version`.
7. **`feedback_groups`**: Semantic/topic clusters (`topic`, `sentiment`, `common_summary`, `mention_count`, `distinct_customer_count`).
8. **`group_reviews`**: Many-to-many link mapping reviews to clusters with `similarity_score`.
9. **`ai_summaries`**: Product-level grounded LLM summary + positive/negative/neutral highlights + `provider_used`.
10. **`product_insights`**: Aggregated metrics (`total_reviews`, `valid_reviews`, `unique_reviews`, `exact_duplicates`, `invalid_records`, `distinct_customers`, counts, `aspect_breakdown_json`, `top_issues_json`).
11. **`recommendations`**: Company improvement suggestions (`topic`, `priority`, `recommendation_text`, `evidence_mentions`).
12. **`saved_products`**: Customer favourite bookmarks.
13. **`product_requests`**: Missing product requests submitted by customers for admin approval.
14. **`analysis_jobs`**: Tracks Celery/background AI pipeline progress (`job_id`, `status`, `stage`, `progress`, `error_message`).

---

## 7. Complete Folder & File Map

```text
yash_pr/
├── docker-compose.yml               # Postgres + Redis (default) + full-stack Docker profile
├── .env / .env.example              # DB, Redis, JWT, Gemini/OpenAI keys, HF cache settings
├── README.md                        # Quick-start overview
├── PROJECT_COMPLETE_GUIDE.md        # This A-to-Z explanation guide
├── LOCAL_SETUP_AND_RUN.md           # Step-by-step local & friend laptop run guide
├── PRODUCTION_DEPLOYMENT_GUIDE.md   # Production hardening & cloud deployment guide
├── uploads/                         # Local uploaded CSV/Excel files & product images
├── backend/
│   ├── Dockerfile & requirements.txt
│   ├── seed_demo.py                 # Seeds demo company, customer, and 2 products
│   ├── tests/test_end_to_end.py      # Automated end-to-end API + AI verification suite
│   └── app/
│       ├── main.py                  # FastAPI app, CORS, static /uploads, default admin seed
│       ├── config.py & database.py  # Settings & SQLAlchemy session setup
│       ├── auth/security.py         # bcrypt hashing, JWT tokens, role guards
│       ├── models/models.py         # 14 SQLAlchemy ORM tables
│       ├── schemas/schemas.py       # Pydantic request/response contracts
│       ├── services/
│       │   ├── upload_service.py    # CSV/XLSX/XLS parser, validator, SHA-256 deduplicator
│       │   ├── analytics_service.py # Valid-denominator math, filters, group/review queries
│       │   └── export_service.py    # CSV stream & ReportLab PDF executive report generator
│       └── api/
│           ├── auth.py              # /auth/register, /auth/login, /auth/me
│           ├── products.py          # Company CRUD, upload, analyze, jobs, analytics, exports
│           ├── customer.py          # Search, public insights, compare, favourites, requests
│           └── admin.py             # Platform stats, user/product moderation, request queue
├── workers/
│   ├── Dockerfile & celery_app.py   # Celery + Redis configuration
│   └── tasks.py                     # Full 4-stage AI pipeline orchestrator + progress updates
├── ai_engine/
│   ├── preprocessing/cleaner.py     # Whitespace cleanup, negation check, clause splitter
│   ├── sentiment/analyzer.py        # Fine-tuned DistilBERT + aspect sentiment + mixed flag
│   ├── embeddings/embedder.py       # MiniLM vector encoder (CUDA/CPU auto)
│   ├── clustering/grouper.py        # Polarity-safe HDBSCAN + cosine clustering
│   ├── summarization/llm_client.py  # Gemini / OpenAI / deterministic grounded fallback
│   ├── datasets/
│   │   ├── generate_datasets.py     # Generates 100 / 1,000 / 6,000 review CSVs
│   │   └── sample_reviews_*.csv     # Ready-to-upload test datasets
│   ├── training/train_distilbert.py # DistilBERT fine-tuning script
│   ├── evaluation/evaluate_model.py # Accuracy, Precision, Recall, F1 + report generator
│   └── saved_models/distilbert_sentiment/ # Trained weights & tokenizer
└── frontend/
    ├── Dockerfile & nginx.conf
    ├── package.json & vite.config.js
    └── src/
        ├── App.jsx                  # Role-protected routes
        ├── services/api.js          # Axios client with automatic JWT header
        ├── hooks/useAuth.jsx        # Auth state context
        ├── components/              # Navbar & ProtectedRoute
        └── pages/
            ├── auth/                # LoginPage, RegisterPage
            ├── company/             # CompanyDashboard, ProductAnalyticsPage (8 tabs + charts)
            ├── customer/            # CustomerSearchPage, CustomerProductPage, CompareProductsPage
            └── admin/               # AdminDashboard
```

---

## 8. Common Teacher / Viva Questions & Answers

1. **Q: Why didn't you send all 6,000 reviews directly to Gemini/OpenAI?**  
   **A:** Sending 6,000 raw reviews directly to an LLM is expensive, slow, hits context/rate limits, and risks hallucinated counts. Instead, our **DistilBERT + MiniLM + HDBSCAN** pipeline does bulk classification and clustering locally, calculates exact deterministic percentages in Python/PostgreSQL, and passes only compact verified clusters to Gemini for summarization.
2. **Q: How do you handle duplicate spam vs real distinct buyers?**  
   **A:** We normalize and hash each valid review (`text_hash`). Duplicates are linked via `duplicate_of_review_id` and summed into `occurrence_count`, while `distinct_customer_count` tracks unique `external_customer_id`s.
3. **Q: What happens if a review says *"Camera is excellent, but battery is poor"*?**  
   **A:** Our clause splitter splits on `"but"`, runs DistilBERT on each clause independently (`Camera: Positive`, `Battery: Negative`), flags `is_mixed=True`, and records overall sentiment as `neutral` (mixed) so neither strength nor complaint is hidden.
4. **Q: How do you prevent *"Battery is excellent"* and *"Battery is not excellent"* from grouping together?**  
   **A:** Preprocessing preserves negation tokens (`not`, `never`, `no`), and `group_reviews_semantically()` partitions reviews by `(sentiment, has_negation)` **before** running HDBSCAN/cosine clustering.
5. **Q: How do you ensure the AI doesn't fabricate insights?**  
   **A:** The LLM prompt explicitly forbids inventing numbers, only receives pre-computed DB counts, and the Customer Panel visually separates the **AI-Generated Summary** box from the **Original Customer Reviews** list (with source and date traceability).
