# Local Setup Guide

## Prerequisites

- Python 3.11 or higher
- [Conda](https://docs.conda.io/en/latest/miniconda.html) (recommended) or pip
- An Azure account with the following services provisioned:
  - **Azure Document Intelligence** (prebuilt invoice + receipt models)
  - **Azure OpenAI** with a **GPT-4o** deployment

---

## 1. Clone the Repository

```bash
git clone <repository-url>
cd talentica-assignment
```

---

## 2. Create and Activate a Virtual Environment

**Using Conda (recommended):**

```bash
conda create -n talentica-assignment python=3.13
conda activate talentica-assignment
```

**Using venv:**

```bash
python -m venv .venv
source .venv/bin/activate   # macOS/Linux
.venv\Scripts\activate      # Windows
```

---

## 3. Install Dependencies

```bash
pip install -r requirements.txt
```

---

## 4. Configure Environment Variables

Create a `.env` file inside the `backend/` directory:

```bash
cp backend/.env.example backend/.env   # if example exists, otherwise create it manually
```

Add the following values to `backend/.env`:

```env
# Azure Document Intelligence
DOCUMENT_INTELLIGENCE_ENDPOINT=https://<your-resource>.cognitiveservices.azure.com/
DOCUMENT_INTELLIGENCE_KEY=<your-key>

# Azure OpenAI
AZURE_OPENAI_ENDPOINT=https://<your-resource>.openai.azure.com/
AZURE_OPENAI_KEY=<your-key>
AZURE_OPENAI_DEPLOYMENT=gpt-4o
AZURE_OPENAI_API_VERSION=2024-02-15-preview
```

> You can find these values in the Azure Portal under each resource's **Keys and Endpoint** section.

---

## 5. Start the Backend

```bash
cd backend
uvicorn main:app --port 8000
```

The API will be available at `http://localhost:8000`.  
Interactive docs: `http://localhost:8000/docs`

---

## 6. Start the Frontend

Open a new terminal, activate the same environment, then:

```bash
cd frontend
streamlit run app.py
```

The UI will open at `http://localhost:8501`.
