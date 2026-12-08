# Production Deployment Guide (A-to-Z)

This guide explains **everything required** to safely move the **AI-Based Customer Feedback & Review Intelligence Platform** from local college/dev setup to a real **Production Environment** (e.g., AWS EC2, Render, DigitalOcean, or a dedicated GPU/CPU cloud server).

---

## 1. Key Differences: Local Dev vs. Production

| Component | Local Development Setup | Production Requirement |
| :--- | :--- | :--- |
| **Secrets (`JWT_SECRET_KEY`, API keys)** | Simple dev string in `.env` | Cryptographically random 64+ char secret stored in platform secret manager (AWS Secrets Manager / Render Env Vars). |
| **Admin Password** | Seeded default `Admin@123` | **Immediately change** or disable default seeding via env flag after initial bootstrap. |
| **Backend Server** | `uvicorn --reload` (single process) | Multi-worker `gunicorn` with `uvicorn.workers.UvicornWorker` behind **Nginx / Caddy HTTPS reverse proxy** (no `--reload`). |
| **Database (`PostgreSQL`)** | Local Docker container volume | Managed PostgreSQL (AWS RDS / Supabase / Render Postgres) with SSL (`?sslmode=require`), automated daily backups, and **Alembic** schema migrations instead of relying only on `create_all`. |
| **Redis & Celery** | Single `--pool=solo` worker | Managed Redis (TLS/password-protected) + Linux Celery workers (`--concurrency=2` or `--concurrency=4` depending on RAM/VRAM) + **Flower** or systemd/Docker health restarts. |
| **File Storage (`uploads/`)** | Local disk `./uploads` | **AWS S3** or **Cloudinary** so uploaded CSVs and product images survive container restarts and work across multiple backend replicas. |
| **Frontend (`React`)** | Vite dev server (`npm run dev`) | Static production bundle (`npm run build` -> `dist/`) served by **Nginx**, **Cloudflare Pages**, **Vercel**, or **S3 + CloudFront** with `VITE_API_URL=https://api.yourdomain.com`. |
| **CORS** | `http://localhost:5173,3000` | Strict production domain only: `CORS_ORIGINS=https://app.yourdomain.com`. |
| **HTTPS / SSL** | Plain HTTP (`localhost`) | Mandatory TLS/HTTPS via Nginx + Let's Encrypt (`certbot`) or Cloud Load Balancer. |

---

## 2. Pre-Deployment Security & Code Hardening Checklist

1. **Generate a Strong JWT Secret:**
   ```bash
   python -c "import secrets; print(secrets.token_urlsafe(48))"
   ```
   Set that output as `JWT_SECRET_KEY` in production environment variables.
2. **Rotate Default Admin Password:**
   - Either log in immediately after deployment and update the admin password in the database, or extend `seed_default_admin()` to read `INITIAL_ADMIN_EMAIL` / `INITIAL_ADMIN_PASSWORD` from secure environment variables.
3. **Lock Down `CORS_ORIGINS`:**
   - Never use `*` in production. Set `CORS_ORIGINS=https://your-frontend-domain.com`.
4. **Protect `.env` & Secrets:**
   - Ensure `.env` is never committed to Git (`.gitignore` already excludes `.env`).
   - Never put `GEMINI_API_KEY` or `OPENAI_API_KEY` in `frontend/.env` (`VITE_*` variables are exposed publicly in the browser bundle!).
5. **Upload Limits & File Safety:**
   - Add an upload max-size limit in Nginx (`client_max_body_size 25M;`) and in FastAPI so huge malicious files cannot exhaust server RAM.
6. **Persistent Model Caching (`HF_HOME`):**
   - Pre-bake or mount `ai_engine/saved_models/distilbert_sentiment` and the `sentence-transformers/all-MiniLM-L6-v2` cache on persistent disk/Docker volume (`hf_cache`) so worker restarts do not re-download ~400 MB every boot.

---

## 3. Recommended Production Architecture (AWS EC2 / Cloud VM + Docker)

### Option 1: Single Cloud Server (e.g., AWS EC2 `t3.large` / `g4dn.xlarge` GPU) with Docker + Nginx HTTPS

```text
Internet (HTTPS :443)
   │
   ▼
[ Nginx Reverse Proxy + Let's Encrypt SSL ]
   ├── https://yourdomain.com      ──► [ frontend container (:80 static Nginx) ]
   └── https://api.yourdomain.com  ──► [ backend container (:8000 FastAPI) ]
                                            │
                                            ├──► [ Managed Postgres / RDS (:5432) ]
                                            ├──► [ Redis Container / ElastiCache (:6379) ]
                                            └──► [ Celery Worker Container (AI Engine) ]
```

#### Step-by-Step Server Deployment

1. **Provision Linux VM (Ubuntu 22.04 / 24.04 LTS):**
   - CPU-only minimum for ML models: **4 vCPU, 8 GB RAM, 30 GB SSD** (smaller 1–2 GB RAM VMs will run out of memory loading PyTorch + SentenceTransformers + DistilBERT!).
   - For fast GPU inference on thousands of reviews: **NVIDIA T4 / L4 GPU VM** (e.g., AWS `g4dn.xlarge`) with NVIDIA Container Toolkit installed.

2. **Install Docker & Docker Compose on Ubuntu:**
   ```bash
   sudo apt update && sudo apt install -y docker.io docker-compose-v2 nginx certbot python3-certbot-nginx
   sudo systemctl enable --now docker
   ```

3. **Clone Repo & Configure Production `.env`:**
   ```bash
   git clone <your-repo-url> /opt/reviewiq
   cd /opt/reviewiq
   cp .env.example .env
   nano .env
   ```
   Set production values in `.env`:
   ```env
   POSTGRES_USER=reviewiq_prod
   POSTGRES_PASSWORD=<strong-db-password>
   POSTGRES_DB=ai_feedback_prod
   DATABASE_URL=postgresql+psycopg2://reviewiq_prod:<strong-db-password>@postgres:5432/ai_feedback_prod

   REDIS_URL=redis://redis:6379/0
   CELERY_BROKER_URL=redis://redis:6379/0
   CELERY_RESULT_BACKEND=redis://redis:6379/1

   JWT_SECRET_KEY=<generated-64-char-random-secret>
   LLM_PROVIDER=gemini
   GEMINI_API_KEY=<your-production-gemini-key>
   GEMINI_MODEL=gemini-2.5-flash

   CORS_ORIGINS=https://yourdomain.com
   HF_HUB_DISABLE_XET=1
   ```

4. **Update Backend Production Command & Frontend `VITE_API_URL`:**
   - Build frontend with your public API URL:
     ```bash
     docker compose --profile full build --build-arg VITE_API_URL=https://api.yourdomain.com frontend
     ```
   - In `backend/Dockerfile`, for multi-worker concurrency in production, replace `CMD` with:
     ```dockerfile
     CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "2"]
     ```
     *(Keep `workers` to 2–4 depending on RAM so each worker does not duplicate large ML models unnecessarily — remember heavy ML models run in the **Celery worker**, not the web workers!)*

5. **Launch Production Stack:**
   ```bash
   docker compose --profile full up -d
   docker compose --profile full ps
   ```

6. **Configure Nginx Reverse Proxy + Free HTTPS (Let's Encrypt):**
   Create `/etc/nginx/sites-available/reviewiq`:
   ```nginx
   server {
       listen 80;
       server_name yourdomain.com;

       location / {
           proxy_pass http://127.0.0.1:5173;
           proxy_set_header Host $host;
           proxy_set_header X-Real-IP $remote_addr;
       }
   }

   server {
       listen 80;
       server_name api.yourdomain.com;
       client_max_body_size 25M;

       location / {
           proxy_pass http://127.0.0.1:8000;
           proxy_set_header Host $host;
           proxy_set_header X-Real-IP $remote_addr;
           proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
           proxy_set_header X-Forwarded-Proto $scheme;
       }
   }
   ```
   Enable site and issue SSL certificates:
   ```bash
   sudo ln -s /etc/nginx/sites-available/reviewiq /etc/nginx/sites-enabled/
   sudo nginx -t && sudo systemctl reload nginx
   sudo certbot --nginx -d yourdomain.com -d api.yourdomain.com
   ```

---

## 4. Option 2: Managed PaaS Deployment (Render / Railway / Cloud Run)

If you prefer zero server maintenance:
1. **PostgreSQL:** Create a Managed PostgreSQL instance (Render Postgres / Supabase / Neon).
2. **Redis:** Create a Managed Redis instance (Render Key Value / Upstash Redis).
3. **Backend Web Service:**
   - Build Command: `pip install -r backend/requirements.txt`
   - Start Command: `PYTHONPATH=/app:/app/backend uvicorn app.main:app --host 0.0.0.0 --port $PORT --workers 2`
   - Attach persistent disk at `/app/uploads` (or swap to **AWS S3 / Cloudinary** in `upload_service.py` and `products.py`).
4. **Celery Background Worker Service:**
   - Start Command: `PYTHONPATH=/app:/app/backend celery -A workers.celery_app:celery_app worker --loglevel=info --concurrency=2`
   - Needs at least **4–8 GB RAM** tier to hold DistilBERT + MiniLM + PyTorch in memory comfortably.
5. **Frontend Static Site (Vercel / Netlify / Render Static):**
   - Root directory: `frontend`
   - Build Command: `npm ci && npm run build`
   - Publish Directory: `dist`
   - Environment Variable: `VITE_API_URL=https://<your-backend-service-url>`

---

## 5. Production Upgrade Roadmap (Recommended Next Engineering Steps)

Before serving real paying businesses at scale, consider adding:
1. **Alembic Database Migrations:** Replace `Base.metadata.create_all(bind=engine)` with versioned Alembic migrations (`alembic upgrade head`) so schema changes never lose production data.
2. **Object Storage (`S3 / Cloudinary`):** Replace local `uploads/` file paths in `backend/app/services/upload_service.py` and `backend/app/api/products.py` with `boto3` S3 presigned URLs.
3. **API Rate Limiting & Observability:** Add `slowapi` rate limiting on `/auth/login` and `/products/{id}/analyze`, plus structured JSON logging + Sentry error tracking.
4. **Automated DB Backups & Health Probes:** Monitor `GET /health` and Celery worker heartbeats (`celery -A workers.celery_app:celery_app inspect ping`).
5. **Larger Real-World Fine-Tuning Dataset:** Re-train `ai_engine/training/train_distilbert.py` on 10,000+ real domain product reviews (e.g., Amazon/Flipkart product datasets) to maximize real-world accuracy across slang, sarcasm, and regional phrasing.
