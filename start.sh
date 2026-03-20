#!/bin/bash
# Quick start script for Bill Parsing Assistant

echo "🚀 Starting Bill Parsing Assistant..."
echo ""

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo "📦 Creating virtual environment..."
    python3 -m venv venv
fi

# Activate virtual environment
echo "🔄 Activating virtual environment..."
source venv/bin/activate

# Check if .env exists
if [ ! -f ".env" ]; then
    echo "⚠️  .env file not found!"
    echo "📋 Creating .env from .env.example..."
    cp .env.example .env
    echo "⚠️  Please edit .env with your Azure credentials"
    echo ""
    echo "📍 Required credentials:"
    echo "   - DOCUMENT_INTELLIGENCE_ENDPOINT"
    echo "   - DOCUMENT_INTELLIGENCE_KEY"
    echo "   - AZURE_OPENAI_ENDPOINT"
    echo "   - AZURE_OPENAI_KEY"
    echo "   - AZURE_OPENAI_DEPLOYMENT"
    exit 1
fi

# Install dependencies
echo "📚 Installing dependencies..."
pip install -r requirements.txt

# Start backend
echo ""
echo "🔵 Starting FastAPI Backend on http://localhost:8000..."
echo "📖 API Docs available at http://localhost:8000/docs"
echo ""

cd backend
python -m uvicorn main:app --reload --port 8000 &
BACKEND_PID=$!

sleep 2

# Start frontend
echo ""
echo "🟢 Starting Streamlit Frontend..."
echo "🌐 Opening http://localhost:8501"
echo ""

cd ../frontend
streamlit run app.py --server.port 8501

# Cleanup
kill $BACKEND_PID
