#!/bin/bash
# Startup script for NG12 Cancer Risk Assessor
# This script sets up all required environment variables and starts the application

set -e

cd "$(dirname "$0")"

echo "╔═══════════════════════════════════════════════════════════════╗"
echo "║     NG12 Cancer Risk Assessor - Starting Application         ║"
echo "╚═══════════════════════════════════════════════════════════════╝"
echo ""

# Activate virtual environment
if [ ! -d "venv" ]; then
    echo "❌ Virtual environment not found. Creating one..."
    python3 -m venv venv
    source venv/bin/activate
    pip install -r requirements.txt
else
    source venv/bin/activate
fi

echo "✅ Virtual environment activated"

# Load .env file
if [ -f ".env" ]; then
    export $(grep -v '^#' .env | xargs)
    echo "✅ Loaded configuration from .env"
    echo "   Project: ${GOOGLE_CLOUD_PROJECT}"
else
    echo "❌ .env file not found!"
    echo "   Copy .env.example to .env and configure it."
    exit 1
fi

# Check for service account JSON
if [ -z "$GOOGLE_APPLICATION_CREDENTIALS" ]; then
    # Try to find JSON file in current directory
    JSON_FILE=$(find . -maxdepth 1 -name "*.json" -not -name "patients.json" -not -name "package*.json" | head -1)

    if [ -n "$JSON_FILE" ]; then
        export GOOGLE_APPLICATION_CREDENTIALS="$(pwd)/$JSON_FILE"
        echo "✅ Found service account JSON: $JSON_FILE"
    else
        echo "⚠️  GOOGLE_APPLICATION_CREDENTIALS not set!"
        echo ""
        echo "Set it before running:"
        echo "  export GOOGLE_APPLICATION_CREDENTIALS=\$(pwd)/your-service-account-key.json"
        echo ""
        read -p "Do you want to continue anyway? (y/N): " -n 1 -r
        echo
        if [[ ! $REPLY =~ ^[Yy]$ ]]; then
            exit 1
        fi
    fi
else
    echo "✅ Using service account: $GOOGLE_APPLICATION_CREDENTIALS"
fi

# Run preflight check
echo ""
echo "Running preflight checks..."
echo "─────────────────────────────────────────────────────────────"
if python scripts/check_vertex_auth.py; then
    echo "─────────────────────────────────────────────────────────────"
    echo ""
else
    echo "─────────────────────────────────────────────────────────────"
    echo ""
    echo "⚠️  Preflight checks failed! Fix the issues above before continuing."
    echo ""
    read -p "Do you want to start the server anyway? (y/N): " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        exit 1
    fi
fi

# Check if vector database exists
if [ ! -d "chroma_db" ]; then
    echo "⚠️  Vector database not found!"
    echo "   Run: python scripts/ingest_ng12.py ./ng12-guidelines.pdf --reset"
    echo ""
    read -p "Do you want to continue anyway? (y/N): " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        exit 1
    fi
fi

# Start the server
echo "🚀 Starting FastAPI server..."
echo "   URL: http://localhost:8000"
echo "   API Docs: http://localhost:8000/docs"
echo ""
echo "Press Ctrl+C to stop the server"
echo ""

uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
