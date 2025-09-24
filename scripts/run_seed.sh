#!/bin/bash

# Script to run database seeding via Docker
# Usage: ./scripts/run_seed.sh [--clear]

set -e

echo "🐳 Running database seed via Docker..."

# Check if container is running
if ! docker-compose ps app | grep -q "Up"; then
    echo "⚠️  app container is not running. Starting services..."
    docker-compose up -d
    echo "⏳ Waiting for services to be ready..."
    sleep 10
fi

# Run the seed script
if [ "$1" = "--clear" ]; then
    echo "🗑️  Running seed with --clear flag"
    docker-compose exec app python scripts/seed_database.py --clear
else
    echo "🌱 Running seed without clearing existing data"
    docker-compose exec app python scripts/seed_database.py
fi

echo "✅ Seeding completed!"