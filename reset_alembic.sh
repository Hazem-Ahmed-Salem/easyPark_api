#!/usr/bin/env bash

set -e

echo "⚠️  Resetting Alembic migrations..."

# remove old migration versions
echo "Removing old migration files..."
rm -rf alembic/versions/*

# generate fresh migration from models
echo "Generating new migration..."
alembic revision --autogenerate -m "initial"

# apply migration
echo "Applying migration..."
alembic upgrade head

echo "✅ Alembic reset complete"