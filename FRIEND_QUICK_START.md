# Quick Start Guide (For Running on Your Laptop)

## Option 1: Easiest One-Click Setup (Only Docker Desktop Needed!)

1. Install and open **Docker Desktop** (https://www.docker.com/products/docker-desktop/).
2. *(Optional)* Get a free **Google Gemini API Key** from https://aistudio.google.com/apikey and paste it into `.env` (`GEMINI_API_KEY=...`).  
   *(If skipped, the built-in grounded fallback still works smoothly!)*
3. Double-click **`start_friend_docker.bat`** (or run `docker compose --profile full up --build` in terminal).
4. Once startup logs settle, open your browser to:
   - **Web App:** http://localhost:5173
   - **Backend Swagger Docs:** http://localhost:8000/docs

## Demo Login Credentials (Pre-Seeded Automatically)

| Role | Email | Password |
| :--- | :--- | :--- |
| **Company** | `company@demo.com` | `Demo@123` |
| **Customer** | `customer@demo.com` | `Demo@123` |
| **Admin** | `admin@feedbackai.com` | `Admin@123` |

## Ready-to-Test Sample CSV Files
Inside `ai_engine/datasets/`:
- `sample_reviews_100.csv` (100 rows — fast test)
- `sample_reviews_1000.csv` (1,000 rows)
- `sample_reviews_6000.csv` (6,000 rows)

For full documentation, read:
- `AI_FROM_SCRATCH_GUIDE.md` — How the AI was built from 0 + scripts, tools, model links & public datasets to rebuild/retrain everything yourself
- `PROJECT_COMPLETE_GUIDE.md` — Full A-to-Z architecture, database tables & viva Q&A
- `HOW_TO_RUN_PROJECT.md` — Local 3-terminal run & Docker mode guide
- `SOFTWARE_AND_REQUIREMENTS.md` — Every software, library & API requirement with download links
