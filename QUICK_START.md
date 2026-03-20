# QUICK_START.md - Ultimate Quick Reference

## 🚀 30-Second Start (After Setup)

### Terminal 1: Start Backend

```bash
cd backend
python -m uvicorn main:app --reload --port 8000
```

### Terminal 2: Start Frontend

```bash
cd frontend
streamlit run app.py
```

→ Open: **http://localhost:8501**

## 🎯 5-Minute Getting Started

### Prerequisites

- ✅ Python 3.8+
- ✅ Azure account with Document Intelligence + OpenAI
- ✅ .env file configured with Azure credentials

### Steps

1. **Create .env** (copy .env.example and add your Azure keys)
2. **Install**: `pip install -r requirements.txt`
3. **Run Backend**: `python -m uvicorn backend.main:app --reload`
4. **Run Frontend**: `streamlit run frontend/app.py`
5. **Upload Bill** → Extract → Query → Export

## 📋 File Structure Quick Reference

```
Project Root
├── backend/
│   ├── main.py                           ← FastAPI app, all routes
│   ├── config.py                         ← Azure credentials config
│   ├── models/bill_schema.py             ← Data models
│   ├── services/
│   │   ├── document_intelligence_service.py   ← Azure DI integration
│   │   └── ai_service.py                      ← GPT-4, GPT-4V
│   └── utils/file_utils.py               ← File operations
├── frontend/
│   └── app.py                            ← Streamlit UI
├── README.md                             ← Full documentation
├── SETUP_GUIDE.md                        ← Detailed setup
├── ARCHITECTURE.md                       ← Technical details
├── requirements.txt                      ← Python packages
├── .env.example                          ← Environment template
├── docker-compose.yml                    ← Docker setup
└── Dockerfile.*                          ← Container configs
```

## 🔑 Azure Credentials - Where to Find

**Azure Portal → Your Resource → Keys and Endpoint**

```
Document Intelligence:
├─ Endpoint URL: DOCUMENT_INTELLIGENCE_ENDPOINT
└─ Key: DOCUMENT_INTELLIGENCE_KEY

Azure OpenAI:
├─ Endpoint URL: AZURE_OPENAI_ENDPOINT
├─ Key: AZURE_OPENAI_KEY
├─ Deployment: AZURE_OPENAI_DEPLOYMENT (should be "gpt-4")
└─ API Version: AZURE_OPENAI_API_VERSION (2024-02-15-preview)
```

## 📱 UI Tabs Explained

| Tab           | What It Does                 | How to Use                                  |
| ------------- | ---------------------------- | ------------------------------------------- |
| 📷 Parse Bill | Extract data from bill image | Upload image → Click "Parse" → View results |
| 💬 Chat       | Chat with AI assistant       | Type message → Get response                 |
| 🔍 Query Bill | Ask questions about bill     | Type question → Get answer                  |
| 📊 Manage     | Session control              | Clear history / Export data                 |

## 🔗 API Quick Reference

```bash
# Health check
curl http://localhost:8000/health

# Parse bill (requires image file)
curl -X POST -F "file=@bill.jpg" \
  http://localhost:8000/parse-bill

# Query bill
curl -X POST \
  -H "Content-Type: application/json" \
  -d '{"query":"What is total?","bill_data":{...}}' \
  http://localhost:8000/query-bill

# Chat
curl -X POST \
  -H "Content-Type: application/json" \
  -d '[{"role":"user","content":"Hello"}]' \
  http://localhost:8000/chat

# API Docs (Browser)
http://localhost:8000/docs
```

## 🧪 Test Everything

```bash
# Run all API tests
python test_api.py
```

## ⚡ Command Cheat Sheet

```bash
# Setup
python -m venv venv                  # Create environment
source venv/bin/activate             # Activate (macOS/Linux)
venv\Scripts\activate.bat             # Activate (Windows)
pip install -r requirements.txt      # Install packages

# Development
python -m uvicorn backend.main:app --reload  # Backend
streamlit run frontend/app.py                # Frontend
python test_api.py                          # Test APIs

# Utilities
deactivate                           # Exit virtual env
pip freeze > requirements.txt        # Save packages
find . -name "*.pyc" -delete         # Clean cache
```

## 🐛 Common Issues & Fixes

| Issue                 | Fix                                             |
| --------------------- | ----------------------------------------------- |
| "Connection refused"  | Backend not running, or wrong port              |
| "ModuleNotFoundError" | Virtual env not activated or pip install failed |
| "Invalid API key"     | Check `.env` file has correct credentials       |
| "Model not available" | Check deployment name in Azure OpenAI           |
| "Rate limit exceeded" | Wait a few minutes before retrying              |
| "File too large"      | Max 10MB, try compressing image                 |

## 📊 Data Model: BillData

```python
{
  "merchant_name": "Whole Foods",                           # Required
  "merchant_address": "123 Main St, SF, CA",                # Optional
  "transaction_date": "2024-03-15",                         # YYYY-MM-DD
  "invoice_number": "INV-2024-001",                         # Optional
  "line_items": [                                           # Required
    {
      "item_name": "Organic Bananas",
      "quantity": 2.5,
      "unit_price": 0.79,
      "total_price": 1.98,
      "tax": 0.16
    }
  ],
  "subtotal": 100.00,                                       # Required
  "tax_amount": 8.50,                                       # Required
  "total_amount": 108.50,                                   # Required
  "payment_method": "Credit Card"                           # Optional
}
```

## 🎨 Customization

### Change AI Model

Edit `.env`:

```
AZURE_OPENAI_DEPLOYMENT=gpt-3.5-turbo
```

### Add Bill Fields

Edit `backend/models/bill_schema.py` - add fields to `BillData` class

### Customize UI

Edit `frontend/app.py` - Streamlit components

### Change Port

```bash
# Backend
python -m uvicorn backend.main:app --port 9000

# Frontend
streamlit run app.py --server.port 9001
```

## 📦 Docker Quick Start

```bash
# Build and start
docker-compose up --build

# Stop
docker-compose down

# Rebuild
docker-compose build
```

## 🌐 Accessing Application

| Component     | URL                         | Description          |
| ------------- | --------------------------- | -------------------- |
| Streamlit UI  | http://localhost:8501       | Main interface       |
| FastAPI Docs  | http://localhost:8000/docs  | Interactive API docs |
| FastAPI ReDoc | http://localhost:8000/redoc | Alternative API docs |

## 📚 Documentation Files

| File            | Purpose                         |
| --------------- | ------------------------------- |
| README.md       | Complete feature documentation  |
| SETUP_GUIDE.md  | Step-by-step setup instructions |
| ARCHITECTURE.md | Technical architecture details  |
| QUICK_START.md  | This file! Quick reference      |

## 🚀 Deployment Checklist

- [ ] Configure .env with production credentials
- [ ] Use Azure Key Vault for secrets (don't commit .env)
- [ ] Add authentication to FastAPI endpoints
- [ ] Enable HTTPS/TLS
- [ ] Add rate limiting
- [ ] Set up logging and monitoring
- [ ] Use database for session storage
- [ ] Add request validation
- [ ] Test error handling
- [ ] Document API changes

## 💡 Pro Tips

1. **Fastest Parsing**: Use Document Intelligence (not GPT-4 Vision)
2. **Most Accurate**: Use GPT-4 Vision for complex bills
3. **Save Credits**: Don't enable Vision unless needed
4. **Test Locally**: Use `start.sh` (macOS/Linux) or `start.bat` (Windows)
5. **Debug API**: Open http://localhost:8000/docs for interactive testing
6. **Monitor Usage**: Check Azure Portal for API call counts

## 🆘 Getting Help

1. Check README.md for detailed features
2. Read SETUP_GUIDE.md for setup issues
3. Review ARCHITECTURE.md for technical questions
4. Run `python test_api.py` to verify setup
5. Check Azure Portal for service status
6. Enable debug logging in FastAPI

## 📞 Support Resources

- **FastAPI Docs**: https://fastapi.tiangolo.com/
- **Streamlit Docs**: https://docs.streamlit.io/
- **Azure DI**: https://learn.microsoft.com/azure/applied-ai-services/form-recognizer/
- **Azure OpenAI**: https://learn.microsoft.com/azure/ai-services/openai/

## ✅ Quick Validation

All working if:

- ✅ Backend shows "Application startup complete"
- ✅ Frontend loads at http://localhost:8501
- ✅ Can upload an image without errors
- ✅ Bill data appears after parsing
- ✅ Can query and get answers
- ✅ API docs available at http://localhost:8000/docs

---

**🎉 You're all set! Start with the Streamlit UI at http://localhost:8501**
