# Bill Parsing Assistant - AI-Powered E-Commerce Analytics

An intelligent bill parsing assistant built with FastAPI and Streamlit that leverages Azure services (Document Intelligence and OpenAI) to extract, analyze, and manage bill data.

## Features

✨ **Key Capabilities:**

1. **Chit-Chat** 💬

   - Engage in natural conversations with an AI assistant
   - Maintain conversation history per session
   - Context-aware responses

2. **Bill Parsing** 📄

   - Upload bill images (JPEG, PNG, WEBP)
   - Extract structured data using:
     - Azure Document Intelligence (prebuilt receipt model)
     - GPT-4 Vision with structured output
   - Automatic fallback between methods
   - High accuracy extraction (targeting ~100%)

3. **Data Export** 💾

   - Save extracted bill information as JSON files
   - Custom filename support
   - Organized export directory

4. **Information Querying** 🔍

   - Ask questions about extracted bills
   - Natural language query processing
   - Context-aware answers based on bill data

5. **High Accuracy** 🎯
   - Leverages Generative AI for precise extraction
   - Multiple extraction methods for validation
   - Structured output validation

## Architecture

```
┌─────────────────────────────────────────┐
│      Streamlit Frontend (React-like)    │
│   - Bill Upload & Display               │
│   - Chat Interface                      │
│   - Query Management                    │
│   - Data Export Download                │
└──────────────┬──────────────────────────┘
               │
               └──► HTTP Requests (REST API)

┌─────────────────────────────────────────┐
│         FastAPI Backend                 │
│   - Bill Parsing Routes                 │
│   - Query Processing                    │
│   - Chat Management                     │
│   - Data Export                         │
└──────────────┬──────────────────────────┘
               │
        ┌──────┴──────┐
        │             │
        ▼             ▼
┌──────────────┐  ┌──────────────┐
│   Azure      │  │   Azure      │
│  Document   │  │  OpenAI      │
│Intelligence │  │ (GPT-4 Vision,│
│(Receipt     │  │  GPT-4)      │
│ Model)      │  │              │
└──────────────┘  └──────────────┘
```

## Technology Stack

### Backend

- **Framework:** FastAPI
- **Server:** Uvicorn
- **Data Validation:** Pydantic
- **Azure Services:**
  - Azure Document Intelligence (Form Recognizer)
  - Azure OpenAI (GPT-4, GPT-4 Vision)

### Frontend

- **Framework:** Streamlit
- **HTTP Client:** Requests
- **Data Display:** Pandas

### Language

- **Python 3.8+**

## Project Structure

```
.
├── backend/
│   ├── __init__.py
│   ├── main.py                    # FastAPI application
│   ├── config.py                  # Configuration settings
│   ├── models/
│   │   ├── __init__.py
│   │   └── bill_schema.py         # Data models
│   ├── services/
│   │   ├── __init__.py
│   │   ├── document_intelligence_service.py
│   │   └── ai_service.py
│   └── utils/
│       ├── __init__.py
│       └── file_utils.py
├── frontend/
│   └── app.py                     # Streamlit application
├── uploads/                       # Temporary bill images
├── exports/                       # Exported JSON files
├── requirements.txt
├── .env.example
└── README.md
```

## Setup Instructions

### Prerequisites

1. **Python 3.8+** - [Download](https://www.python.org/downloads/)
2. **Azure Account** with:
   - Document Intelligence resource
   - OpenAI resource (or Azure OpenAI)
3. **Git** (optional)

### Step 1: Clone or Download the Repository

```bash
# If using git
git clone <repository-url>
cd copilot-talentica-assignment

# Or download and extract the zip file
```

### Step 2: Create Virtual Environment

```bash
# Create virtual environment
python -m venv venv

# Activate virtual environment
# On macOS/Linux:
source venv/bin/activate

# On Windows:
venv\Scripts\activate
```

### Step 3: Install Dependencies

```bash
pip install -r requirements.txt
```

### Step 4: Configure Azure Services

#### A. Get Azure Credentials

1. **Document Intelligence:**

   - Go to Azure Portal → Document Intelligence resource
   - Copy the Endpoint URL
   - Copy the API Key (from Keys section)

2. **Azure OpenAI:**
   - Go to Azure Portal → OpenAI resource
   - Copy the Endpoint URL
   - Copy the API Key (from Keys section)
   - Note your deployment name (e.g., "gpt-4")

#### B. Create .env File

```bash
# Copy the example file
cp .env.example .env

# Edit .env with your credentials
nano .env  # or use your preferred editor
```

Update the `.env` file with your Azure credentials:

```env
# Azure Document Intelligence Configuration
DOCUMENT_INTELLIGENCE_ENDPOINT=https://region.api.cognitive.microsoft.com/
DOCUMENT_INTELLIGENCE_KEY=your-api-key-here

# Azure OpenAI Configuration
AZURE_OPENAI_ENDPOINT=https://your-resource.openai.azure.com/
AZURE_OPENAI_KEY=your-api-key-here
AZURE_OPENAI_DEPLOYMENT=gpt-4
AZURE_OPENAI_API_VERSION=2024-02-15-preview

# Application Configuration
API_BASE_URL=http://localhost:8000
```

### Step 5: Run the Application

#### Terminal 1: Start FastAPI Backend

```bash
cd backend
python -m uvicorn main:app --reload --port 8000
```

You should see:

```
INFO:     Uvicorn running on http://127.0.0.1:8000
INFO:     Application startup complete
```

API Documentation available at: `http://localhost:8000/docs`

#### Terminal 2: Start Streamlit Frontend

```bash
cd frontend
streamlit run app.py
```

The Streamlit app will open automatically (usually at `http://localhost:8501`)

## Usage Guide

### 1. Parse a Bill

1. Go to the **"📷 Parse Bill"** tab
2. Upload a bill image (JPG, PNG, or WEBP)
3. Choose extraction method:
   - **Auto:** Uses Document Intelligence first, GPT-4 Vision as fallback
   - **GPT-4 Vision:** Uses GPT-4 with vision capability
   - **Document Intelligence:** Uses Azure Document Intelligence only
4. Click **"🚀 Parse Bill"**
5. View extracted data in the summary
6. Export as JSON or copy the data

### 2. Chat with Assistant

1. Go to the **"💬 Chat"** tab
2. Type your message in the chat input
3. Get AI-powered responses
4. Conversation history is maintained within the session

### 3. Query Bill Information

1. Go to the **"🔍 Query Bill"** tab
2. Upload and parse a bill first (or use existing bill data)
3. Ask questions about the bill:
   - "What is the total tax?"
   - "What items were purchased?"
   - "What was the payment method?"
4. Get instant answers based on the extracted bill data

### 4. Export Bill Data

1. After parsing a bill, click **"💾 Export as JSON"**
2. The bill data is saved to the `exports/` directory
3. Files are named: `bill_YYYYMMDD_HHMMSS.json`

### 5. Manage Sessions

Go to the **"📊 Manage Data"** tab to:

- Clear chat history
- Clear bill data
- Start a new session
- View current session information

## API Endpoints

### Base URL

```
http://localhost:8000
```

### Endpoints

#### GET `/`

Root endpoint with available endpoints list

#### GET `/health`

Health check - returns status of services

#### POST `/parse-bill`

Parse a bill image and extract structured information

**Parameters:**

- `file` (File): Bill image in JPEG, PNG, or WEBP format
- `use_vision` (bool): Use GPT-4 Vision if true, Document Intelligence if false

**Response:**

```json
{
  "success": true,
  "data": {
    "merchant_name": "...",
    "invoice_number": "...",
    "transaction_date": "...",
    "line_items": [...],
    "total_amount": 0.0
  },
  "message": "Bill parsed successfully"
}
```

#### POST `/query-bill`

Answer questions about extracted bill data

**Request:**

```json
{
  "query": "What is the total tax?",
  "bill_data": {...}
}
```

**Response:**

```json
{
  "success": true,
  "query": "...",
  "answer": "..."
}
```

#### POST `/export-bill`

Export bill data to JSON file

**Request:**

```json
{
  "bill_data": {...},
  "filename": "my_bill"
}
```

**Response:**

```json
{
  "success": true,
  "file_path": "exports/bill_20240315_143022.json",
  "message": "Bill exported successfully"
}
```

#### POST `/chat`

General chat endpoint

**Request:**

```json
[
  { "role": "user", "content": "Hello!" },
  { "role": "assistant", "content": "Hi there!" }
]
```

**Response:**

```json
{
  "success": true,
  "response": "..."
}
```

#### POST `/chat-with-history/{session_id}`

Chat with conversation history

**Parameters:**

- `session_id` (string): Unique session identifier
- `message` (string): User message

#### DELETE `/clear-session/{session_id}`

Clear conversation history for a session

## Data Models

### BillData

```python
{
  "merchant_name": str,           # Store name
  "merchant_address": str,        # Store address
  "merchant_phone": str,          # Store phone
  "transaction_date": str,        # Date of purchase
  "transaction_time": str,        # Time of purchase
  "invoice_number": str,          # Receipt number
  "line_items": [                 # Items purchased
    {
      "item_name": str,
      "quantity": float,
      "unit_price": float,
      "total_price": float,
      "tax": float
    }
  ],
  "subtotal": float,              # Total before tax
  "tax_amount": float,            # Tax charged
  "total_amount": float,          # Total to be paid
  "payment_method": str           # Payment type
}
```

## Troubleshooting

### Issue: API Connection Error

**Solution:**

- Ensure FastAPI backend is running: `python -m uvicorn backend.main:app --reload`
- Check that port 8000 is not in use
- Verify `API_BASE_URL` in Streamlit is correct

### Issue: Azure Service Errors

**Solution:**

- Verify `.env` file has correct credentials
- Check Azure resource endpoints are correct (should end with `/`)
- Ensure API keys have appropriate permissions
- Verify resource region matches endpoint

### Issue: File Upload Fails

**Solution:**

- Check file size (max 10MB)
- Ensure file is a valid image format (JPEG, PNG, WEBP)
- Verify `uploads/` directory exists and is writable

### Issue: Extraction Quality is Poor

**Solution:**

- Try the other extraction method (GPT-4 Vision vs Document Intelligence)
- Ensure bill image is clear and readable
- Check image resolution is adequate (min 200x200 pixels)
- Verify Document Intelligence model is "prebuilt-receipt"

## Best Practices

### For Bill Parsing

1. ✅ Use clear, well-lit bill images
2. ✅ Ensure entire bill is visible in the frame
3. ✅ Try both extraction methods for validation
4. ✅ Verify extracted data matches source document

### For Data Extraction

1. ✅ Use Document Intelligence for consistent formatting
2. ✅ Use GPT-4 Vision for complex or unusual bill formats
3. ✅ Enable both for redundancy and validation

### For Production Deployment

1. ✅ Store sensitive credentials in secure vaults (Azure Key Vault)
2. ✅ Use environment variables from secure sources
3. ✅ Implement rate limiting
4. ✅ Add authentication to FastAPI endpoints
5. ✅ Use database for conversation history instead of in-memory storage
6. ✅ Add comprehensive logging and monitoring
7. ✅ Validate all file uploads
8. ✅ Implement proper error handling

## Performance Optimization

### For Faster Parsing

- Use Document Intelligence for standard receipts (faster)
- Cache extraction results for duplicate bills

### For Accuracy

- Use GPT-4 Vision for complex bills
- Validate extracted data against source

### For Scalability

- Use async database for conversation history
- Implement request queuing for batch processing
- Cache AI model responses when applicable

## Customization

### Add Custom Extraction Schema

Modify `backend/models/bill_schema.py` to include additional fields

### Change AI Model

Update `AZURE_OPENAI_DEPLOYMENT` in `.env` to use different ChatGPT versions

### Modify UI

Edit `frontend/app.py` to customize Streamlit interface

## Example Workflows

### Workflow 1: Single Bill Analysis

1. Upload bill image
2. Parse and extract data
3. Query specific information
4. Export to JSON

### Workflow 2: Batch Bill Analysis

1. Parse multiple bills (one by one)
2. Export each as JSON
3. Import to external system

### Workflow 3: Research & Validation

1. Parse bill with Method A
2. Parse same bill with Method B
3. Compare results for accuracy
4. Keep validated data

## Support & Documentation

### External Resources

- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [Streamlit Documentation](https://docs.streamlit.io/)
- [Azure Document Intelligence](https://learn.microsoft.com/en-us/azure/applied-ai-services/form-recognizer/)
- [Azure OpenAI](https://learn.microsoft.com/en-us/azure/ai-services/openai/)

### API Testing

- FastAPI Docs: `http://localhost:8000/docs` (Swagger UI)
- Alternative: `http://localhost:8000/redoc` (ReDoc)

## License

This project is provided as-is for educational and commercial use.

## Author

Built for e-commerce analytics with Azure services

---

**Last Updated:** March 2024
