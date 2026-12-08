# AI From Scratch Guide (0-to-100 Rebuild, Scripts, Tools & Datasets)

> **For Your Friend / Teammates:**  
> Even though `ReviewIQ_Project_For_Friend.zip` already includes the trained DistilBERT weights (`ai_engine/saved_models/distilbert_sentiment/`) and sample CSV datasets, this guide explains **how the entire AI system was built from 0** and gives you every **tool, download link, dataset link, and script** to delete the model/datasets and rebuild everything from scratch yourself!

---

## 1. What AI Components Were Built From 0?

Our AI Engine (`ai_engine/`) is a **4-Stage Hybrid NLP + ML + LLM Pipeline**:

| Stage | Module File | What It Does | Model / Algorithm |
| :--- | :--- | :--- | :--- |
| **1. Preprocessing & Negation Guard** | `ai_engine/preprocessing/cleaner.py` | Removes URLs/HTML, normalizes whitespace, splits compound sentences on `but` / `however` / `although`, and **preserves negation words (`not`, `never`, `no`)**. | Python Regex + Clause Splitter |
| **2. Sentiment & Aspect Classifier** | `ai_engine/sentiment/analyzer.py` | Predicts 3-class sentiment (`positive`, `neutral`, `negative`) + confidence, detects product aspects (`Battery`, `Camera`, `Display`, `Performance`, `Price`, `Design`, `Charging`, `Heating`, `Audio & Speakers`, `Storage & Specs`, `Software`), and flags **mixed reviews**. | **Fine-tuned DistilBERT** (`distilbert-base-uncased`) |
| **3. Embeddings & Semantic Grouping** | `ai_engine/embeddings/embedder.py` & `ai_engine/clustering/grouper.py` | Encodes reviews into 384-D meaning vectors and clusters similar complaints/praises **within separate `(sentiment, has_negation)` buckets** so opposite meanings never merge. | **SentenceTransformer (`all-MiniLM-L6-v2`)** + **Cosine Similarity** + **HDBSCAN** |
| **4. Grounded LLM Summarizer** | `ai_engine/summarization/llm_client.py` | Summarizes verified DB counts & clusters into human-readable summaries and company action items without inventing stats. | **Google Gemini (`gemini-2.5-flash`)** + OpenAI option + deterministic offline fallback |

---

## 2. Tools Needed & Where to Download Them

If you want to rebuild/retrain the AI locally from scratch (outside Docker):

1. **Miniconda (Python 3.11):**  
   Download from https://docs.conda.io/en/latest/miniconda.html
2. **PyTorch (Deep Learning Engine):**  
   - **NVIDIA GPU (CUDA 12.4):**  
     `pip install torch==2.6.0+cu124 --index-url https://download.pytorch.org/whl/cu124`
   - **CPU-Only Laptop (No NVIDIA GPU):**  
     `pip install torch --index-url https://download.pytorch.org/whl/cpu`
   - Official selector: https://pytorch.org/get-started/locally/
3. **AI/NLP Python Libraries (`backend/requirements.txt`):**  
   Installed via `pip install -r backend/requirements.txt`:
   - `transformers`, `datasets`, `accelerate` (Hugging Face model loading & DistilBERT `Trainer`)
   - `sentence-transformers` (384-D semantic embeddings)
   - `scikit-learn` (stratified train/val/test split, Accuracy, Precision, Recall, F1, Confusion Matrix)
   - `hdbscan` (density clustering)
   - `pandas`, `numpy` (data cleaning & CSV/Excel parsing)
   - `google-genai` (Gemini API SDK) and `openai` (optional OpenAI SDK)
4. **Pretrained Base Models (Auto-Downloaded by Python from Hugging Face Hub):**  
   - **DistilBERT Base:** https://huggingface.co/distilbert/distilbert-base-uncased (~268 MB)
   - **MiniLM Embedding Model:** https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2 (~90 MB)
5. **Free Google Gemini API Key (For Stage 4 LLM Summaries):**  
   - Get free key at https://aistudio.google.com/apikey -> put in `.env` as `GEMINI_API_KEY=...`

---

## 3. Step-by-Step: Rebuild the Entire AI From 0

### Step 1: Create Python 3.11 Environment & Install AI Packages
```powershell
conda create -n ai_feedback python=3.11 -y
conda activate ai_feedback

# Choose GPU or CPU PyTorch:
pip install torch==2.6.0+cu124 --index-url https://download.pytorch.org/whl/cu124
# OR for CPU-only laptop:
# pip install torch --index-url https://download.pytorch.org/whl/cpu

pip install -r backend/requirements.txt
```
*(Windows Hugging Face tip: if downloads stall, set `$env:HF_HUB_DISABLE_XET="1"` before running Python.)*

---

### Step 2: Regenerate Sample Review Datasets From 0
Delete old CSVs (if testing from scratch) and run:
```powershell
python ai_engine/datasets/generate_datasets.py
```
**What this script creates (`ai_engine/datasets/`):**
- `sample_reviews_100.csv` (100 rows)
- `sample_reviews_1000.csv` (1,000 rows)
- `sample_reviews_6000.csv` (6,000 rows)

Each file simulates realistic product reviews with exact duplicates, semantic duplicates, negations (`"not excellent"`), mixed reviews (`"Camera is excellent, but battery is poor"`), and ~2% invalid rows (`""`, `"N/A"`, `"--"`) to test the full validation pipeline.

---

### Step 3: Build Training Data & Fine-Tune DistilBERT From 0
If `ai_engine/datasets/labeled_sentiment_train.csv` and `ai_engine/saved_models/distilbert_sentiment/` are deleted, run:
```powershell
python ai_engine/training/train_distilbert.py --epochs 6 --batch_size 16 --lr 5e-5
```
**What `train_distilbert.py` does step-by-step:**
1. Creates/loads `ai_engine/datasets/labeled_sentiment_train.csv` (324 balanced `positive`, `negative`, `neutral` examples with negation & short single-aspect clauses).
2. Cleans text using `clean_review_text()` while preserving `not`, `never`, `no`.
3. Deduplicates and splits into **70% Train (226) / 15% Validation (49) / 15% Unseen Test (49)**.
4. Downloads `distilbert-base-uncased` from Hugging Face Hub and fine-tunes a 3-class sequence classifier (auto-uses GPU FP16 if CUDA is available, otherwise CPU).
5. Saves the trained weights (`model.safetensors`), tokenizer (`tokenizer.json`), and `test_split.csv` to:  
   `ai_engine/saved_models/distilbert_sentiment/`
6. Saves initial metrics to `ai_engine/evaluation/evaluation_report.json`.

---

### Step 4: Evaluate the Trained Model (Accuracy, Precision, Recall, F1)
```powershell
python ai_engine/evaluation/evaluate_model.py
```
**What `evaluate_model.py` generates:**
- Runs inference on the unseen `test_split.csv`.
- Writes `ai_engine/evaluation/evaluation_report.json` and `ai_engine/evaluation/evaluation_report.md` with:
  - Weighted **Accuracy**, **Precision**, **Recall**, **F1 Score**
  - Per-class breakdown (`Negative`, `Neutral`, `Positive`)
  - Confusion matrix

---

### Step 5: Verify the Full AI + Backend Pipeline From 0
```powershell
python backend/tests/test_end_to_end.py
```
This runs an isolated test database through registration, CSV upload, validation, exact deduplication, DistilBERT sentiment + aspect extraction, MiniLM embeddings + HDBSCAN clustering, polarity isolation check, CSV & PDF report generation, customer comparison, and admin moderation.

---

### Step 6: Seed PostgreSQL Database From 0 (Optional for Fresh DB)
With Docker Postgres & Redis running (`docker compose up -d postgres redis --wait`):
```powershell
python backend/seed_demo.py
```
Creates the initial Admin (`admin@feedbackai.com`), Demo Company (`company@demo.com`), Demo Customer (`customer@demo.com`), and 2 products (`Samsung Galaxy S25`, `HP Pavilion 15`).

---

## 4. Public Datasets for Real-World Retraining (Links & Format)

To train DistilBERT on **thousands of real-world reviews** instead of the built-in 324-row benchmark set, download any public review dataset below:

| Dataset | Platform / Official Link | Notes for 3-Class Training |
| :--- | :--- | :--- |
| **Amazon Product Reviews (Hugging Face)** | https://huggingface.co/datasets/McAuley-Lab/Amazon-Reviews-2023 | Real e-commerce reviews with 1–5 star ratings across Electronics, Smartphones, Laptops, etc. |
| **Amazon Polarity / Reviews (Kaggle)** | https://www.kaggle.com/datasets/bittlingmayer/amazonreviews | Large labeled review corpus (needs 3-class mapping if you include neutral 3-star reviews). |
| **Flipkart Product Reviews (Kaggle)** | https://www.kaggle.com/datasets/niraliivaghani/flipkart-product-customer-reviews-dataset | Great for Indian consumer electronics & smartphone phrasing (`Rate`, `Summary`, `Review`). |
| **Sentiment140 (Kaggle / Stanford)** | https://www.kaggle.com/datasets/kazanova/sentiment140 | Short social-media style sentiment text. |
| **IMDb Movie Reviews (Hugging Face)** | https://huggingface.co/datasets/stanfordnlp/imdb | Binary positive/negative benchmark dataset. |

### How to Train DistilBERT on Your Own Downloaded CSV
1. Format your CSV with two columns:
   - Text column named **`text`** (or **`Feedback`**)
   - Label column named **`sentiment`** (or **`label`**) containing strictly **`positive`**, **`negative`**, or **`neutral`**.
   *(Tip: If converting 1–5 star ratings: `1–2 stars -> negative`, `3 stars -> neutral`, `4–5 stars -> positive`.)*
2. Run the training script pointing to your CSV:
   ```powershell
   python ai_engine/training/train_distilbert.py --dataset path\to\your_reviews.csv --epochs 4 --batch_size 16
   python ai_engine/evaluation/evaluate_model.py
   ```
3. Restart the Celery worker — `SentimentAspectAnalyzer` automatically picks up the updated `ai_engine/saved_models/distilbert_sentiment/` weights!
