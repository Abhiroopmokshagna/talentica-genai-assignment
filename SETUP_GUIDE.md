# SETUP_GUIDE.md - Detailed Setup Instructions

## Prerequisites Checklist

Before starting, ensure you have:

- [ ] Python 3.8 or higher installed
- [ ] Azure Account with active subscription
- [ ] Document Intelligence resource created
- [ ] Azure OpenAI resource with GPT-4 deployment
- [ ] Internet connection
- [ ] Text editor (VS Code, Sublime, etc.)

## Step-by-Step Setup

### Part 1: Azure Services Configuration

#### Step 1.1: Create Document Intelligence Resource

1. Go to [Azure Portal](https://portal.azure.com)
2. Click **Create a resource**
3. Search for "Document Intelligence" (formerly Form Recognizer)
4. Click **Create**
5. Fill in the details:
   - **Resource Group**: Create new or use existing
   - **Region**: Choose closest to you (e.g., eastus, westus2)
   - **Name**: e.g., `bill-parser-di`
   - **Pricing tier**: Standard (S0) recommended
6. Click **Review + Create**, then **Create**
7. Wait for deployment to complete
8. Go to the resource and note:
   - **Endpoint**: Under "Overview" section
   - **API Key**: Under "Keys and Endpoint" section

#### Step 1.2: Create Azure OpenAI Resource

1. Go to [Azure Portal](https://portal.azure.com)
2. Click **Create a resource**
3. Search for "Azure OpenAI"
4. Click **Create**
5. Fill in the details:
   - **Resource Group**: Use same as Document Intelligence
   - **Region**: Must support GPT-4 (e.g., eastus, westeurope, uksouth)
   - **Name**: e.g., `bill-parser-openai`
   - **Pricing tier**: Standard (S0)
6. Click **Review + Create**, then **Create**
7. Wait for deployment to complete
8. Note the **Endpoint** and **API Key** (same location as above)

#### Step 1.3: Deploy GPT-4 Model

1. Go to [Azure OpenAI Studio](https://oai.azure.com)
2. Login with your Azure account
3. Go to **Deployments**
4. Click **Create new deployment**
5. Select **Model**: gpt-4 or gpt-4-turbo-preview
6. Enter **Deployment name**: `gpt-4`
7. Set **Capacity Units (TPM)**: 20 (can scale later)
8. Click **Create**
9. Wait for deployment (may take 5-10 minutes)

Note: If GPT-4 is not available in your region, you can use:

- gpt-4-32k
- gpt-3.5-turbo (less accurate but faster)

### Part 2: Local Setup

#### Step 2.1: Clone/Download Project

```bash
# Using Git (create new folder first)
mkdir bill-parsing-assistant
cd bill-parsing-assistant
git clone <repository-url> .

# Or download and extract ZIP file
```

#### Step 2.2: Create Virtual Environment

```bash
# macOS/Linux
python3 -m venv venv
source venv/bin/activate

# Windows (PowerShell)
python -m venv venv
.\venv\Scripts\Activate.ps1

# Windows (Command Prompt)
python -m venv venv
venv\Scripts\activate.bat
```

You should see `(venv)` at the start of your terminal line.

#### Step 2.3: Install Dependencies

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

This installs:

- FastAPI (backend framework)
- Uvicorn (ASGI server)
- Streamlit (frontend)
- Azure SDK packages
- OpenAI SDK
- And more...

#### Step 2.4: Configure Environment Variables

**Create `.env` file:**

```bash
# macOS/Linux
cp .env.example .env
nano .env  # or use your preferred editor

# Windows
copy .env.example .env
notepad .env  # or use VS Code
```

**Edit `.env` with your Azure credentials:**

```env
# Azure Document Intelligence Configuration
DOCUMENT_INTELLIGENCE_ENDPOINT=https://region.api.cognitive.microsoft.com/
DOCUMENT_INTELLIGENCE_KEY=your-api-key-here

# Azure OpenAI Configuration
AZURE_OPENAI_ENDPOINT=https://your-resource-name.openai.azure.com/
AZURE_OPENAI_KEY=your-api-key-here
AZURE_OPENAI_DEPLOYMENT=gpt-4
AZURE_OPENAI_API_VERSION=2024-02-15-preview

# Application Configuration
API_BASE_URL=http://localhost:8000
```

**Where to find these values in Azure Portal:**

1. **DOCUMENT_INTELLIGENCE_ENDPOINT**:

   - Go to Document Intelligence resource → Keys and Endpoint
   - Copy "Endpoint" value (looks like `https://region.api.cognitive.microsoft.com/`)

2. **DOCUMENT_INTELLIGENCE_KEY**:

   - Same location → Copy "KEY 1" or "KEY 2"

3. **AZURE_OPENAI_ENDPOINT**:

   - Go to Azure OpenAI resource → Keys and Endpoint
   - Copy "Endpoint" value

4. **AZURE_OPENAI_KEY**:

   - Same location → Copy "KEY 1" or "KEY 2"

5. **AZURE_OPENAI_DEPLOYMENT**:
   - Go to Azure OpenAI Studio → Deployments
   - Copy the deployment name (should be "gpt-4" if you created with that name)

### Part 3: Run the Application

#### Option A: Using Startup Script (Recommended)

**macOS/Linux:**

```bash
chmod +x start.sh
./start.sh
```

**Windows:**

```bash
start.bat
```

This automatically:

- Creates venv if needed
- Installs dependencies
- Starts FastAPI backend
- Starts Streamlit frontend

#### Option B: Manual Startup (Two Terminals)

**Terminal 1 - Start Backend:**

```bash
cd backend
python -m uvicorn main:app --reload --port 8000
```

Expected output:

```
INFO:     Uvicorn running on http://127.0.0.1:8000
INFO:     Application startup complete
```

**Terminal 2 - Start Frontend:**

```bash
cd frontend
streamlit run app.py --server.port 8501
```

Expected output:

```
  You can now view your Streamlit app in your browser.

  Local URL: http://localhost:8501
```

### Part 4: Verify Installation

#### Test Backend API

**Option 1: Using Browser**

- Open: http://localhost:8000/docs
- You should see interactive API documentation
- Click "Try it out" on any endpoint to test

**Option 2: Using Python Script**

```bash
python test_api.py
```

#### Test Frontend

1. Open browser: http://localhost:8501
2. You should see the Streamlit interface
3. Check all tabs load correctly
4. Try uploading a bill image (from your computer or internet)

### Part 5: Test with Sample Bill

#### Get Sample Bill Image

Option A: Download from internet:

1. Search for "receipt image" or "bill image" on Google Images
2. Download a clear receipt/bill image
3. Save to your computer

Option B: Use example from this repo:

```bash
# If included in the repo
ls sample_bills/
```

#### Upload and Parse

1. Go to **"📷 Parse Bill"** tab
2. **Upload Image**: Click "Browse files" → select bill image
3. **Extraction Method**: Select "Auto"
4. Click **"🚀 Parse Bill"**
5. Wait for processing (30-60 seconds depending on model)
6. View extracted data
7. Try exporting as JSON

#### Verify Data Extraction

The extracted data should include:

- ✅ Merchant name
- ✅ Transaction date
- ✅ Line items with prices
- ✅ Total amount
- ✅ Tax information

If data is missing or incorrect:

- Try a different bill image
- Try different extraction method
- Check Azure credentials are correct

### Part 6: Troubleshooting

#### Issue: "ModuleNotFoundError"

**Solution:**

```bash
# Ensure virtual environment is activated
source venv/bin/activate  # macOS/Linux
venv\Scripts\activate.bat  # Windows

# Reinstall dependencies
pip install -r requirements.txt
```

#### Issue: "Connection refused" or "Cannot connect to API"

**Solution:**

1. Verify Backend is running on port 8000
2. Check terminal 1 shows "Application startup complete"
3. Try: http://localhost:8000/docs
4. If still fails, check if port 8000 is used:

```bash
# macOS/Linux
lsof -i :8000

# Windows
netstat -ano | findstr :8000
```

#### Issue: "DOCUMENT_INTELLIGENCE_ENDPOINT not found"

**Solution:**

1. Verify `.env` file exists in project root
2. Check `.env` has correct format (no quotes around values)
3. Ensure no typos in variable names
4. Restart terminals after creating `.env`

#### Issue: "Invalid API key"

**Solution:**

1. Copy API key again from Azure Portal
2. Ensure no leading/trailing spaces
3. Verify correct resource (not wrong subscription)
4. try regenerating key: Azure Portal → Keys → Regenerate

#### Issue: "Model GPT-4 not available"

**Solution:**

1. Verify GPT-4 deployment exists in Azure OpenAI Studio
2. Check deployment name matches `AZURE_OPENAI_DEPLOYMENT`
3. If not available in region, try alternative model:
   - Change deployment to: `gpt-3.5-turbo`
   - Less accurate but faster and cheaper

#### Issue: Azure Service returned error "429"

**Solution:**

- Rate limit exceeded
- Wait a few minutes before retrying
- Consider using larger capacity in Azure

### Part 7: Next Steps

1. **Experiment with Different Bills**

   - Try various bill formats
   - Test accuracy and extraction quality

2. **Customize for Your Use Case**

   - Modify bill schema in `backend/models/bill_schema.py`
   - Add new query types
   - Adjust AI prompts

3. **Deploy to Production**

   - Use Docker containers
   - Deploy backend to Azure App Service
   - Deploy frontend to Azure Static Web Apps
   - Use Azure Key Vault for credentials

4. **Scale Up**
   - Use database instead of in-memory storage
   - Add authentication
   - Implement rate limiting
   - Add monitoring and logging

### Part 8: Useful Commands Reference

```bash
# Activate virtual environment
source venv/bin/activate  # macOS/Linux
venv\Scripts\activate.bat  # Windows

# Deactivate virtual environment
deactivate

# Install new package
pip install package-name

# Show installed packages
pip list

# Freeze dependencies
pip freeze > requirements.txt

# Test API endpoints
python test_api.py

# Run backend only
cd backend && python -m uvicorn main:app --reload

# Run frontend only
cd frontend && streamlit run app.py

# Clear Python cache
find . -type d -name __pycache__ -exec rm -r {} +
find . -type f -name "*.pyc" -delete
```

### Part 9: Security Best Practices

⚠️ **Never commit .env file to version control!**

```bash
# Add to .gitignore
echo ".env" >> .gitignore

# The repository should only have .env.example
git add .env.example
git commit -m "Add environment template"
```

### Part 10: Support Resources

**Need Help?**

- Check `.../README.md` for detailed documentation
- Review code comments in `backend/main.py`
- Check `test_api.py` for API usage examples
- Azure Docs: https://learn.microsoft.com/azure

**Report Issues:**

- Share error messages
- Provide steps to reproduce
- Include Python version and OS
- Include relevant logs from terminal

---

**Congratulations! 🎉**

Your AI-powered bill parsing assistant is now ready to use!

Start using it:

1. Keep backend running in one terminal
2. Access Streamlit in browser: http://localhost:8501
3. Upload bills and explore features
4. Export extracted data as JSON
