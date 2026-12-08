@echo off
title ReviewIQ - AI Feedback Intelligence Launcher
echo ======================================================
echo  ReviewIQ - Starting Full Stack via Docker Compose
echo ======================================================

if not exist ".env" (
    echo Creating .env from .env.example...
    copy ".env.example" ".env" >nul
)

docker info >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Docker Desktop is not running!
    echo Please open Docker Desktop, wait for it to start, and run this script again.
    pause
    exit /b 1
)

echo Building and starting PostgreSQL, Redis, Backend, Celery Worker, and Frontend...
docker compose --profile full up --build
pause
