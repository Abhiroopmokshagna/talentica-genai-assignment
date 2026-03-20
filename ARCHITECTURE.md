# ARCHITECTURE.md - Technical Architecture Guide

## System Overview

The Bill Parsing Assistant is a three-tier application designed for high accuracy bill data extraction using Azure services.

```
┌─────────────────────────────────────────────────────────────┐
│                     USER INTERFACE                          │
│              Streamlit Web Interface (8501)                 │
│  ┌─────────────────────────────────────────────────────┐  │
│  │ • Bill Upload & Preview                             │  │
│  │ • Interactive Chat Interface                        │  │
│  │ • Query Results Display                             │  │
│  │ • Data Export & Download                            │  │
│  └─────────────────────────────────────────────────────┘  │
└──────────────────────┬──────────────────────────────────────┘
                       │ HTTP/REST
                       │
┌──────────────────────▼──────────────────────────────────────┐
│                   API LAYER                                 │
│              FastAPI Backend (8000)                         │
│  ┌─────────────────────────────────────────────────────┐  │
│  │ Routes:                                             │  │
│  │ • POST /parse-bill      → Extract bill data        │  │
│  │ • POST /query-bill      → Answer questions         │  │
│  │ • POST /export-bill     → Save as JSON             │  │
│  │ • POST /chat            → Conversation             │  │
│  │ • GET  /health          → Service status           │  │
│  └─────────────────────────────────────────────────────┘  │
└──────────────────────┬──────────────────────────────────────┘
                       │
        ┌──────────────┼──────────────┐
        │              │              │
        ▼              ▼              ▼
┌──────────────┐ ┌──────────────┐ ┌──────────────┐
│ Document     │ │ AI Service   │ │ File Utils   │
│ Intelligence │ │ (GPT-4 Vision│ │ (Storage)    │
│ Service      │ │  GPT-4 Chat) │ │              │
└──────┬───────┘ └──────┬───────┘ └──────┬───────┘
       │                │                │
       ▼                ▼                ▼
  ┌─────────────────────────────────────────┐
  │        Azure Services                   │
  │ ┌──────────────────────────────────────┤
  │ │ Document Intelligence API              │
  │ │   - Receipt analysis                   │
  │ │   - Field extraction                   │
  │ └──────────────────────────────────────┤
  │ ┌──────────────────────────────────────┤
  │ │ Azure OpenAI                           │
  │ │   - GPT-4 Chat                         │
  │ │   - GPT-4 Vision                       │
  │ │   - Conversation history               │
  │ └──────────────────────────────────────┤
  │ ┌──────────────────────────────────────┤
  │ │ Local Storage                          │
  │ │   - uploads/  (temp bill images)       │
  │ │   - exports/  (bill JSON files)        │
  │ └──────────────────────────────────────┤
  └─────────────────────────────────────────┘
```

## Component Architecture

### 1. Frontend Layer (Streamlit)

**File:** `frontend/app.py`

**Responsibilities:**

- User interface for bill upload
- Chat interface for conversations
- Query interface for bill questions
- Data management and display
- JSON export download

**Tabs:**

- 📷 Parse Bill
- 💬 Chat
- 🔍 Query Bill
- 📊 Manage Data

**Key Features:**

- File upload validation
- Image preview
- Real-time feedback
- Session management

### 2. API Layer (FastAPI)

**File:** `backend/main.py`

**Core Endpoints:**

```
Endpoint                Method    Purpose
────────────────────────────────────────────────────
/                       GET       Root info
/health                 GET       Service status
/parse-bill              POST      Parse bill image
/query-bill              POST      Answer bill questions
/export-bill             POST      Export as JSON
/chat                    POST      General chat
/chat-with-history/{id}  POST      Maintain chat history
/clear-session/{id}      DELETE    Clear conversation
```

**Error Handling:**

- Input validation
- File size checks
- Azure service error fallback
- Graceful error messages

### 3. Business Logic Services

#### Document Intelligence Service

**File:** `backend/services/document_intelligence_service.py`

**Purpose:** Extract structured bill data using Azure Document Intelligence

**Process:**

1. Reads bill image
2. Encodes to base64
3. Sends to Document Intelligence (prebuilt-receipt model)
4. Parses receipt result
5. Returns BillData object

**Model:** `prebuilt-receipt` (optimized for receipts/invoices)

**Fields Extracted:**

- Merchant information
- Items with prices
- Totals and tax
- Payment method
- Transaction details

#### AI Service

**File:** `backend/services/ai_service.py`

**Purpose:** High-accuracy extraction using GPT-4 Vision and chat capabilities

**Capabilities:**

1. **Bill Extraction (GPT-4 Vision)**

   - Fallback when Document Intelligence unavailable
   - Handles complex bill formats
   - Structured output parsing

2. **Bill Querying (GPT-4 Chat)**

   - Natural language questions
   - Context-aware answers
   - Based on extracted data

3. **Chit-Chat (GPT-4 Chat)**
   - General conversations
   - Session-based history
   - Multi-turn interactions

### 4. Data Models

**File:** `backend/models/bill_schema.py`

#### BillData (Primary Model)

```python
{
  "merchant_name": str,           # Required
  "merchant_address": str,        # Optional
  "merchant_phone": str,          # Optional
  "transaction_date": str,        # Optional (YYYY-MM-DD)
  "transaction_time": str,        # Optional (HH:MM:SS)
  "invoice_number": str,          # Optional
  "line_items": [                 # Required, minimum 1
    {
      "item_name": str,           # Item description
      "quantity": float,          # Quantity purchased
      "unit_price": float,        # Price per unit
      "total_price": float,       # Quantity × Unit price
      "tax": float                # Tax on item (optional)
    }
  ],
  "subtotal": float,              # Required
  "tax_amount": float,            # Total tax (default: 0.0)
  "total_amount": float,          # Required (subtotal + tax)
  "payment_method": str           # Optional (Cash, Card, etc.)
}
```

#### Supporting Models

- `LineItem`: Individual purchase item
- `ChatMessage`: Chat message with role
- `BillQueryRequest`: Query request format
- `ExportRequest`: Export request format

### 5. Utility Functions

**File:** `backend/utils/file_utils.py`

**Functions:**

- `save_uploaded_file()`: Save temp files
- `export_bill_to_json()`: Export data
- `load_bill_from_json()`: Load exported data
- `get_file_size()`: Validate file size
- `is_valid_image_type()`: Validate image format
- `cleanup_temp_file()`: Remove temp files

## Data Flow Diagrams

### Bill Parsing Flow

```
User Uploads Bill Image
       │
       ▼
Streamlit Upload Handler
       │
       ├─ Validate file type
       ├─ Validate file size
       └─ Save as temp file
       │
       ▼
FastAPI /parse-bill Endpoint
       │
       ├─ Try Document Intelligence
       │  │
       │  ├─ Encode image to base64
       │  ├─ Send to Azure DI API
       │  ├─ Parse receipt result
       │  └─ Create BillData object
       │
       └─ If failed, try GPT-4 Vision
          │
          ├─ Encode image to base64
          ├─ Create vision prompt
          ├─ Send to Azure OpenAI
          ├─ Parse JSON response
          └─ Create BillData object
       │
       ▼
Return BillData JSON to Frontend
       │
       ▼
Display in Streamlit UI
       │
       ├─ Show merchant info
       ├─ Display items table
       ├─ Show totals
       └─ Export/Query options
```

### Bill Query Flow

```
User Asks Question
       │
       ▼
Streamlit Query Input
       │
       ▼
FastAPI /query-bill Endpoint
       │
       ├─ Receive question
       ├─ Receive BillData JSON
       │
       ▼
AI Service - Query Processor
       │
       ├─ Create context from BillData
       ├─ Build prompt with question
       ├─ Send to Azure OpenAI (GPT-4)
       └─ Receive answer
       │
       ▼
Return Answer to Frontend
       │
       ▼
Display in Streamlit UI
```

### Chat Flow

```
User Types Message
       │
       ▼
Streamlit Chat Input
       │
       ▼
FastAPI /chat-with-history/{session_id}
       │
       ├─ Load session history
       ├─ Add user message
       │
       ▼
AI Service - Chat Processor
       │
       ├─ Build message array with history
       ├─ Send to Azure OpenAI (GPT-4)
       └─ Receive response
       │
       ▼
Add Response to Session History
       │
       ▼
Return Response to Frontend
       │
       ▼
Display in Streamlit UI
       │
       ▼
Store in Session State
```

## Service Integration

### Azure Document Intelligence

**Endpoint:** `{region}.api.cognitive.microsoft.com`

**Model:** `prebuilt-receipt`

**Features:**

- Receipt/Invoice analysis
- Field recognition
- Form structure understanding
- OCR capabilities

**Limitations:**

- Works best with standard receipt format
- May struggle with complex layouts
- Region-specific endpoints

### Azure OpenAI

**Endpoint:** `{resource}.openai.azure.com`

**Models:**

- `gpt-4`: Primary model for accuracy
- `gpt-4-32k`: Extended context if needed
- `gpt-3.5-turbo`: Faster, less accurate alternative

**Features:**

- Vision capabilities (gpt-4-vision)
- Chat completions
- Structured output
- Token usage tracking

## Configuration

**File:** `backend/config.py`

**Environment Variables:**

```python
# Document Intelligence
DOCUMENT_INTELLIGENCE_ENDPOINT      # Azure DI endpoint
DOCUMENT_INTELLIGENCE_KEY           # API key

# Azure OpenAI
AZURE_OPENAI_ENDPOINT              # OpenAI endpoint
AZURE_OPENAI_KEY                   # API key
AZURE_OPENAI_DEPLOYMENT            # Deployment name
AZURE_OPENAI_API_VERSION           # API version

# Application
UPLOADS_DIRECTORY                  # Temp file location
JSON_EXPORT_DIRECTORY              # Export location
MAX_FILE_SIZE                       # Max upload size
ALLOWED_IMAGE_TYPES                # Supported formats
```

## Extraction Accuracy Strategy

### Document Intelligence (Primary)

- **When:** Standard receipt/invoice format
- **Accuracy:** ~95-98%
- **Speed:** 2-5 seconds
- **Cost:** Lower

### GPT-4 Vision (Fallback)

- **When:** Complex or unusual formats
- **Accuracy:** ~98-99%
- **Speed:** 5-15 seconds
- **Cost:** Higher

### Strategy

1. Try Document Intelligence first (faster, cheaper)
2. If extraction incomplete or failed, use GPT-4 Vision
3. Both methods parse to same BillData model
4. User can manually select preferred method

## Error Handling

```python
Error Layer 1: Input Validation (Streamlit)
├─ File type validation
├─ File size validation
└─ Network connectivity

Error Layer 2: API Validation (FastAPI)
├─ Request body validation
├─ File format validation
└─ Pydantic model validation

Error Layer 3: Service Error (Azure)
├─ API rate limits
├─ Invalid credentials
├─ Service unavailable
└─ Timeout handling

Error Layer 4: Fallback Strategy
├─ Try alternative extraction method
├─ Graceful degradation
└─ User-friendly error messages
```

## Performance Considerations

### Scaling Optimizations

- **Async Processing**: Use async/await for I/O
- **Caching**: Cache AI responses for identical bills
- **Database**: Replace in-memory storage with database
- **Queue**: Use message queue for batch processing

### Bottlenecks

1. **Image Upload**: Network bandwidth

   - Solution: Client-side compression
   - Solution: Resumable uploads

2. **AI Processing**: Azure API latency

   - Solution: Batch requests
   - Solution: Cache common queries

3. **Storage**: Local file system
   - Solution: Cloud storage (Azure Blob)
   - Solution: Database for metadata

## Security Considerations

### Current State

- ⚠️ Credentials in .env (development only)
- ⚠️ No authentication on endpoints
- ⚠️ No rate limiting
- ⚠️ No HTTPS

### Production Improvements

- ✅ Azure Key Vault for secrets
- ✅ API authentication (OAuth2, API keys)
- ✅ Rate limiting and quotas
- ✅ HTTPS/TLS encryption
- ✅ CORS configuration
- ✅ Input sanitization
- ✅ Audit logging
- ✅ Data encryption at rest

## Testing Strategy

**Current:** `test_api.py` - Manual test examples

**Can Add:**

- Unit tests (pytest)
- Integration tests
- Load testing (locust)
- End-to-end tests (selenium)

## Deployment Options

### 1. Local Development

- Two terminals
- Hot reload enabled
- Debugging available

### 2. Docker Containers

- Isolated environments
- Reproducible setup
- Easy scaling

### 3. Cloud Deployment (Azure)

- Backend: Azure Container Instances or App Service
- Frontend: Azure Static Web Apps or Container Instances
- Storage: Azure Blob Storage
- Database: Azure Cosmos DB or SQL Database

### 4. Serverless

- Azure Functions for processing
- Azure Storage for files
- Reduced operational overhead

## Future Enhancements

1. **Multi-language Support**

   - Support bills in different languages
   - Automatic language detection

2. **Bulk Processing**

   - Batch upload multiple bills
   - Async processing queue
   - Email results

3. **Analytics Dashboard**

   - Bill trends analysis
   - Spending patterns
   - Category breakdown

4. **Database Integration**

   - Persistent storage
   - User accounts
   - Analytics queries

5. **Advanced Features**

   - Receipt comparison
   - Duplicate detection
   - Price discrepancy alerts
   - Budget tracking

6. **Mobile App**
   - Mobile-optimized UI
   - Camera capture integration
   - Push notifications

## Monitoring & Logging

**Current:** Console logging

**Recommended:**

- Application Insights integration
- Log Analytics queries
- Custom metrics
- Alert rules
- Performance monitoring

---

**Document Updated:** March 2024
