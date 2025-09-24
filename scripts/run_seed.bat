@echo off
REM Script to run database seeding via Docker on Windows
REM Usage: scripts\run_seed.bat [--clear]

echo 🐳 Running database seed via Docker...

REM Check if container is running
docker-compose ps app | findstr "Up" >nul
if errorlevel 1 (
    echo ⚠️  app container is not running. Starting services...
    docker-compose up -d
    echo ⏳ Waiting for services to be ready...
    timeout /t 10 >nul
)

REM Run the seed script
if "%1"=="--clear" (
    echo 🗑️  Running seed with --clear flag
    docker-compose exec app python scripts/seed_database.py --clear
) else (
    echo 🌱 Running seed without clearing existing data
    docker-compose exec app python scripts/seed_database.py
)

echo ✅ Seeding completed!
pause