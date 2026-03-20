@echo off
REM Quick start script for Bill Parsing Assistant (Windows)

echo 🚀 Starting Bill Parsing Assistant...
echo.

REM Check if virtual environment exists
if not exist "venv" (
    echo 📦 Creating virtual environment...
    python -m venv venv
)

REM Activate virtual environment
echo 🔄 Activating virtual environment...
call venv\Scripts\activate.bat

REM Check if .env exists
if not exist ".env" (
    echo ⚠️  .env file not found!
    echo 📋 Creating .env from .env.example...
    copy .env.example .env
    echo ⚠️  Please edit .env with your Azure credentials
    echo.
    echo 📍 Required credentials:
    echo    - DOCUMENT_INTELLIGENCE_ENDPOINT
    echo    - DOCUMENT_INTELLIGENCE_KEY
    echo    - AZURE_OPENAI_ENDPOINT
    echo    - AZURE_OPENAI_KEY
    echo    - AZURE_OPENAI_DEPLOYMENT
    exit /b 1
)

REM Install dependencies
echo 📚 Installing dependencies...
pip install -r requirements.txt

REM Start backend
echo.
echo 🔵 Starting FastAPI Backend on http://localhost:8000...
echo 📖 API Docs available at http://localhost:8000/docs
echo.

cd backend
start python -m uvicorn main:app --reload --port 8000

timeout /t 2

REM Start frontend
echo.
echo 🟢 Starting Streamlit Frontend...
echo 🌐 Opening http://localhost:8501
echo.

cd ..\frontend
streamlit run app.py --server.port 8501
